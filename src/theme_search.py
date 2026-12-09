"""Pencarian dialog berbasis tema dan masalah; mandiri tanpa BM25/model eksternal."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

_WORDS = re.compile(r"[\w]+", re.UNICODE)
_PREFIXES = ("meny", "meng", "men", "mem", "peny", "peng", "pen", "pem", "ber", "ter", "per", "di", "me", "pe")
_SUFFIXES = ("nya", "lah", "kah", "kan", "an", "ku", "mu")
_STOPWORDS = {
    "apa", "apakah", "bagaimana", "kenapa", "mengapa", "cara", "yang", "dan",
    "di", "ke", "dari", "untuk", "dengan", "aku", "saya", "kami", "kita",
    "itu", "ini", "agar", "supaya", "bisa", "sering", "sedang", "akan",
    "kalau", "ketika", "saat", "dalam", "oleh", "pada", "atau", "lebih",
    "tidak", "bukan", "mereka", "dia", "nya", "ada", "ingin", "mau",
}

THEMES = {
    "Keluarga": {
        "aliases": {"keluarga", "rumah", "orangtua", "orang", "ayah", "ibu", "suami", "istri", "anak", "pasangan", "rumah tangga"},
        "concepts": [
            {"ayah", "bapak", "papa"}, {"ibu", "mama", "bunda"},
            {"anak", "putra", "putri", "buah hati"}, {"suami", "istri", "pasangan"},
            {"orangtua", "orang tua", "keluarga"}, {"rumah", "rumah tangga"},
            {"mengasuh", "pengasuhan", "mendidik", "membesarkan"},
            {"bertengkar", "konflik", "bertengkaran", "cekcok", "damai"},
        ],
    },
    "Saudara": {
        "aliases": {"saudara", "kakak", "adik", "abang", "kak", "dek", "saudari"},
        "concepts": [
            {"kakak", "abang", "mas"}, {"adik", "dek"},
            {"saudara", "saudari", "bersaudara", "kakak adik"},
            {"bertengkar", "cekcok", "berselisih", "konflik", "bertengkaran", "diam", "mendiamkan", "tidak bicara", "adu mulut"},
            {"rukun", "akur", "berdamai", "memaafkan"}, {"iri", "cemburu", "pilih kasih"},
        ],
    },
    "Tetangga": {
        "aliases": {"tetangga", "warga", "lingkungan", "rt", "rw", "komplek", "kompleks"},
        "concepts": [
            {"tetangga", "warga", "penduduk"}, {"lingkungan", "komplek", "kompleks", "perumahan"},
            {"berisik", "bising", "musik", "suara", "ribut"},
            {"gotong royong", "kerja bakti", "siskamling"},
            {"menegur", "menyapa", "berkunjung", "silaturahmi"},
            {"perselisihan", "cekcok", "konflik", "rukun"},
        ],
    },
    "Pekerjaan": {
        "aliases": {"pekerjaan", "kantor", "karier", "profesi", "rekan", "atasan", "bawahan"},
        "concepts": [
            {"kerja", "pekerjaan", "profesi", "karier"}, {"kantor", "tempat kerja"},
            {"atasan", "bos", "pimpinan", "manajer"}, {"rekan", "kolega", "teman kerja"},
            {"rapat", "meeting", "pertemuan"}, {"gaji", "upah", "penghasilan"},
            {"tugas", "tanggung jawab", "deadline", "target"},
        ],
    },
    "Sekolah": {
        "aliases": {"sekolah", "murid", "siswa", "guru", "kelas", "pelajaran", "ujian", "ulangan"},
        "concepts": [
            {"sekolah", "kelas", "ruang kelas"}, {"murid", "siswa", "pelajar"},
            {"guru", "pengajar", "wali kelas"}, {"pelajaran", "materi", "belajar"},
            {"ujian", "ulangan", "tes", "nilai"}, {"teman", "teman sekelas"},
        ],
    },
    "Kampus": {
        "aliases": {"kampus", "mahasiswa", "dosen", "kuliah", "universitas", "skripsi"},
        "concepts": [
            {"kampus", "universitas", "perguruan tinggi"}, {"mahasiswa", "mahasiswi"},
            {"dosen", "pengajar", "pembimbing"}, {"kuliah", "perkuliahan", "semester"},
            {"skripsi", "tesis", "penelitian"}, {"organisasi", "bem", "ukm"},
        ],
    },
    "Perdagangan": {
        "aliases": {"perdagangan", "pasar", "jual", "beli", "penjual", "pembeli", "dagangan", "harga"},
        "concepts": [
            {"pasar", "toko", "warung", "lapak"}, {"jual", "menjual", "jualan"},
            {"beli", "membeli", "belanja"}, {"penjual", "pedagang", "seller"},
            {"pembeli", "pelanggan", "konsumen"}, {"harga", "murah", "mahal", "diskon"},
            {"tawar", "menawar", "nego", "negosiasi"}, {"dagangan", "barang", "produk"},
        ],
    },
    "Umum": {
        "aliases": {"aktivitas", "kegiatan", "libur", "liburan", "berlibur", "bepergian", "perjalanan", "wisata", "cuaca", "hujan", "olahraga"},
        "concepts": [
            {"makan", "sarapan", "makan siang", "makan malam"},
            {"perjalanan", "liburan", "jalan jalan", "wisata"},
            {"cuaca", "hujan", "panas", "musim"},
            {"hobi", "olahraga", "musik", "film"},
        ],
    },
}

# Masalah/tujuan spesifik dipisahkan dari label tema. Setiap kelompok berisi
# beberapa ungkapan alternatif untuk masalah yang sama, bukan jawaban siap pakai.
ISSUE_GROUPS = {
    "Keluarga": [
        ("komunikasi_pasangan", ("membicarakan masalah rumah tangga", "komunikasi dengan pasangan", "sulit bicara dengan suami", "sulit bicara dengan istri")),
        ("waktu_anak_pekerjaan", ("membagi waktu kerja dan anak", "membagi waktu pekerjaan dan rumah", "mengatur urusan rumah saat jadwal padat", "mengurus anak sambil bekerja", "keseimbangan pekerjaan dan keluarga", "menyeimbangkan tuntutan kantor dan mengasuh anak", "waktu bersama", "kehilangan waktu bersama", "jarang punya waktu bersama anak", "pekerjaan menyita waktu keluarga", "pulang terlambat dari pekerjaan")),
        ("konflik_keluarga", ("bertengkar dengan keluarga", "konflik keluarga", "cekcok dengan pasangan")),
        ("rencana_perjalanan", ("rencana liburan keluarga", "menentukan tujuan liburan", "memilih tujuan liburan", "bepergian saat libur", "perjalanan keluarga saat liburan")),
        ("cuaca_olahraga", ("hujan mengganggu olahraga pagi", "hujan olahraga", "olahraga bersama hujan", "mengganti jadwal olahraga saat hujan")),
    ],
    "Saudara": [
        ("nasihat_adik", ("adik tersinggung dinasihati", "adik marah saat dinasihati", "menasihati adik")),
        ("perselisihan_kakak_adik", ("kakak adik berselisih", "kakak dan adik bertengkar", "saudara tidak akur", "masih marah soal tadi pagi", "pulang setelah bertengkar", "akur setelah cekcok", "diam setelah bertengkar", "tidak bicara usai perselisihan", "mendiamkan setelah cekcok")),
        ("pilih_kasih", ("orang tua pilih kasih", "merasa dibandingkan", "iri kepada saudara")),
    ],
    "Tetangga": [
        ("gangguan_kebisingan", ("tetangga berisik malam hari", "warga membuat kebisingan", "terganggu suara musik tetangga", "menegur tetangga berisik", "suara musik terlalu keras", "meminta mengecilkan suara musik", "musik dari rumah mengganggu", "musik terlalu keras malam")),
        ("kerja_bakti", ("kerja bakti", "gotong royong lingkungan", "membersihkan lingkungan bersama")),
        ("ronda_keamanan", ("jadwal ronda malam", "keamanan lingkungan", "siskamling warga")),
    ],
    "Pekerjaan": [
        ("tugas_mendadak", ("atasan memberi tugas mendadak", "tugas mendadak dari pimpinan", "pekerjaan tiba tiba menumpuk", "tugas menumpuk")),
        ("kerja_sama_kolega", ("sulit bekerja sama dengan kolega", "kesulitan bekerja sama dengan kolega", "konflik dengan rekan kerja", "keluhan rekan kerja", "salah paham soal tugas", "salah paham tugas")),
        ("beban_kerja", ("beban kerja berlebihan", "lembur terus menerus", "kelelahan karena pekerjaan")),
    ],
    "Sekolah": [
        ("kecemasan_ujian", ("murid takut menghadapi ulangan", "cemas menghadapi ujian", "takut saat tes", "khawatir nilai ujian", "takut ulangan", "cemas ujian")),
        ("kesulitan_memahami_pelajaran", ("anak sulit memahami pelajaran", "membantu murid memahami materi", "membantu anak memahami materi", "tidak paham pelajaran", "kesulitan belajar di kelas")),
        ("perundungan_sekolah", ("dibully teman sekolah", "perundungan di kelas", "diejek teman sekelas")),
    ],
    "Kampus": [
        ("topik_penelitian", ("bingung menentukan topik penelitian", "memilih topik skripsi", "mencari ide penelitian mahasiswa")),
        ("bimbingan_akademik", ("meminta arahan dosen pembimbing", "pembimbing akademik", "dosen pembimbing", "jadwal bimbingan skripsi", "kesulitan konsultasi dengan dosen")),
        ("organisasi_kampus", ("kegiatan organisasi mahasiswa", "aktif di bem", "ukm kampus")),
    ],
    "Perdagangan": [
        ("diskon_pembelian_banyak", ("potongan harga membeli banyak", "potongan membeli banyak", "diskon pembelian grosir", "harga khusus pembelian banyak")),
        ("tawar_menawar", ("pembeli menawar barang", "menawar barang", "menawar ikan", "menawar harga", "menawar harga di pasar", "pedagang dan pembeli negosiasi harga")),
        ("barang_hilang", ("barang tertinggal di toko", "kehilangan barang belanjaan")),
    ],
    "Umum": [
        ("rencana_perjalanan", ("merencanakan bepergian saat liburan", "rencana perjalanan keluarga", "persiapan pergi berlibur")),
        ("cuaca_olahraga", ("hujan mengganggu olahraga pagi", "olahraga tertunda karena hujan", "rencana olahraga saat hujan")),
        ("kegiatan_makan", ("menyiapkan makan malam", "mencari tempat sarapan")),
    ],
}


def _normalize(text: str) -> set[str]:
    result = set()
    for word in _WORDS.findall(text.casefold()):
        if len(word) < 2:
            continue
        result.add(word)
        base = word
        for suffix in _SUFFIXES:
            if base.endswith(suffix) and len(base) - len(suffix) >= 3:
                base = base[:-len(suffix)]
                break
        for prefix in _PREFIXES:
            if base.startswith(prefix) and len(base) - len(prefix) >= 3:
                base = base[len(prefix):]
                break
        if len(base) > 1:
            result.add(base)
    return result


def _root_tokens(text: str) -> set[str]:
    """Token isi tanpa menghitung bentuk berimbuhan dan akarnya dua kali."""
    result = set()
    for word in _WORDS.findall(text.casefold()):
        if len(word) < 2:
            continue
        base = word
        for suffix in _SUFFIXES:
            if base.endswith(suffix) and len(base) - len(suffix) >= 3:
                base = base[:-len(suffix)]
                break
        for prefix in _PREFIXES:
            if base.startswith(prefix) and len(base) - len(prefix) >= 3:
                base = base[len(prefix):]
                break
        if len(base) > 1:
            result.add(base)
    return result


def _phrase_tokens(phrase: str) -> set[str]:
    return _normalize(phrase) - _STOPWORDS


def _concepts_for(tokens: set[str], theme_data: dict) -> set[int]:
    """Cocokkan sinonim; frasa majemuk harus hadir dengan seluruh unsurnya."""
    found = set()
    for index, group in enumerate(theme_data["concepts"]):
        for phrase in group:
            phrase_tokens = _normalize(phrase)
            if phrase_tokens and phrase_tokens.issubset(tokens):
                found.add(index)
                break
    return found


def _issues_for(tokens: set[str], theme: str) -> set[str]:
    found = set()
    for issue_id, phrases in ISSUE_GROUPS.get(theme, []):
        for phrase in phrases:
            required = _phrase_tokens(phrase)
            # Frasa spesifik harus cocok utuh agar satu kata umum tidak
            # mengaktifkan masalah yang keliru.
            if required and required.issubset(tokens):
                found.add(issue_id)
                break
    return found


class ThemeSearch:
    """Mesin pencarian tematik mandiri; hasil berupa transkrip sebagai konteks."""

    def __init__(self, memory_path: str | Path = "data/pengetahuan_dialog.json"):
        memory = json.loads(Path(memory_path).read_text(encoding="utf-8"))
        if memory.get("format") != "joni-dialog-memory":
            raise ValueError("Format memori dialog Joni tidak dikenal.")
        self.conversations = memory.get("conversations", [])
        self.pair_contexts = memory.get("pair_contexts", [])
        self._document_frequency = Counter()
        for conversation in self.conversations:
            tokens = _normalize(self._content(conversation))
            self._document_frequency.update(tokens)

    @staticmethod
    def _content(conversation: dict) -> str:
        return " ".join(
            [conversation.get("title", "")] +
            [turn.get("text", "") for turn in conversation.get("turns", [])]
        )

    def detect_themes(self, query: str) -> list[dict]:
        tokens = _normalize(query)
        detected = []
        for name, data in THEMES.items():
            alias_tokens = set()
            for alias in data["aliases"]:
                alias_tokens.update(_normalize(alias))
            concepts = _concepts_for(tokens, data)
            alias_hits = tokens.intersection(alias_tokens)
            issues = _issues_for(tokens, name)
            score = len(alias_hits) + 1.5 * len(concepts) + 3.0 * len(issues)
            if score:
                detected.append({
                    "theme": name,
                    "score": round(score, 3),
                    "matched_terms": sorted(alias_hits),
                    "matched_concepts": sorted(concepts),
                    "matched_issues": sorted(issues),
                })
        detected.sort(key=lambda item: item["score"], reverse=True)
        return detected

    def search_pair_contexts(self, query: str, limit: int = 5) -> list[dict]:
        """Cari pasangan lama sebagai konteks pengetahuan, bukan jawaban siap pakai."""
        tokens = _normalize(query)
        if not tokens:
            return []
        detected = self.detect_themes(query)
        if not detected:
            return []
        best_score = detected[0]["score"]
        active_themes = {
            item["theme"] for item in detected
            if item["score"] >= max(1.5, best_score * 0.75)
        }
        query_terms = _root_tokens(query) - _STOPWORDS
        ranked = []
        for pair in self.pair_contexts:
            theme = pair.get("theme", "Umum")
            if theme not in active_themes:
                continue
            content = pair.get("instruction", "") + " " + pair.get("response", "")
            content_terms = _root_tokens(content)
            shared = query_terms.intersection(content_terms)
            if not shared:
                continue
            # Pasangan hanya dipaparkan sebagai bahan konteks yang perlu
            # ditafsirkan bersama percakapan; bukan respons otomatis.
            score = len(shared) / max(1, len(query_terms))
            ranked.append({
                "score": round(score, 6),
                "theme": theme,
                "record_id": pair.get("record_id"),
                "source_file": pair.get("source_file"),
                "instruction": pair.get("instruction", ""),
                "response_context": pair.get("response", ""),
                "use": "konteks_pengetahuan_bukan_jawaban",
            })
        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked[:max(1, int(limit))]

    def search(self, query: str, limit: int = 5) -> list[dict]:
        tokens = _normalize(query)
        if not tokens:
            return []
        detected = self.detect_themes(query)
        if not detected:
            return []
        best_theme_score = detected[0]["score"]
        # Batasi lintas tema: tema kedua hanya aktif bila punya bukti yang
        # cukup kuat, bukan sekadar berbagi satu kata generik.
        active_themes = {
            item["theme"] for item in detected
            if item["score"] >= max(1.5, best_theme_score * 0.75)
        }
        ranked = []
        informative_query = _root_tokens(query) - _STOPWORDS
        # Isu tertentu dapat muncul pada tema penyimpanan yang berbeda.
        # Aktifkan tema lain hanya jika query cocok dengan isu eksplisitnya.
        query_issues = {
            theme: _issues_for(tokens, theme) for theme in THEMES
        }
        active_themes.update(
            theme for theme, issues in query_issues.items() if issues
        )
        for conversation in self.conversations:
            theme = conversation.get("theme", "Umum")
            if theme not in active_themes or theme not in THEMES:
                continue
            content = self._content(conversation)
            content_tokens = _normalize(content)
            content_issues = _issues_for(content_tokens, theme)
            shared_issues = query_issues[theme].intersection(content_issues)
            # Jika query menyebut masalah spesifik, hasil tanpa bukti masalah yang sama tidak boleh lolos sebagai sekadar berkaitan.
            if query_issues[theme] and not shared_issues:
                continue
            query_concepts = _concepts_for(tokens, THEMES[theme])
            content_concepts = _concepts_for(content_tokens, THEMES[theme])
            shared_concepts = query_concepts.intersection(content_concepts)
            content_hits = informative_query.intersection(_root_tokens(content))
            if not content_hits and not shared_concepts and not shared_issues:
                continue
            # Bobot kata memakai frekuensi dokumen: istilah yang langka
            # memberi bukti lebih kuat daripada kata umum.
            weighted_total = sum(
                1.0 / (1.0 + self._document_frequency.get(term, 0))
                for term in informative_query
            )
            weighted_hits = sum(
                1.0 / (1.0 + self._document_frequency.get(term, 0))
                for term in content_hits
            )
            word_score = weighted_hits / weighted_total if weighted_total else 0.0
            issue_score = len(shared_issues) / len(query_issues[theme]) if query_issues[theme] else 0.0
            concept_score = len(shared_concepts) / len(query_concepts) if query_concepts else 0.0

            # Tiga tingkat bukti:
            # - langsung: pertanyaan dan dialog menunjuk kelompok masalah sama;
            # - berkaitan: konsep sama serta cukup banyak istilah isi yang cocok;
            # - selain itu ditolak, meskipun label temanya sama.
            if shared_issues:
                match_type = "langsung"
            elif shared_concepts and len(content_hits) >= 2 and word_score >= 0.10:
                # Konsep membantu menemukan parafrasa, tetapi tidak cukup
                # sendirian: tetap harus ada sedikitnya dua istilah isi
                # yang cocok agar hasil satu-tema tidak menjadi positif palsu.
                match_type = "berkaitan"
            else:
                continue

            detected_score = next(
                (item["score"] for item in detected if item["theme"] == theme),
                0.0,
            )
            theme_score = detected_score / best_theme_score
            if match_type == "langsung":
                score = (
                    0.60 * issue_score + 0.20 * word_score
                    + 0.15 * concept_score + 0.05 * theme_score
                )
            else:
                score = 0.50 * word_score + 0.35 * concept_score + 0.15 * theme_score
            ranked.append({
                "score": round(score, 6),
                "match_type": match_type,
                "theme": theme,
                "id": conversation.get("id"),
                "title": conversation.get("title"),
                "turns": conversation.get("turns", []),
                "matched_terms": sorted(content_hits),
                "matched_concepts": sorted(shared_concepts),
                "matched_issues": sorted(shared_issues),
            })
        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked[:max(1, int(limit))]
