"""Pencarian percakapan berbasis tema dan konsep; tidak memakai BM25.

Alur:
1. Kenali tema dari istilah dan konsep pada pertanyaan.
2. Bentuk konsep terkait melalui kamus relasi yang eksplisit.
3. Cari hanya pada percakapan dengan tema yang cocok.
4. Urutkan berdasarkan cakupan konsep dan kecocokan isi.
Hasil tetap berupa konteks percakapan utuh, bukan jawaban siap pakai.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_WORDS = re.compile(r"[\w]+", re.UNICODE)

# Tiap tema punya nama, istilah pengenal, dan kelompok konsep yang saling terkait.
# Kelompok konsep menghubungkan variasi ungkapan, bukan menyediakan jawaban.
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
            {"bertengkar", "cekcok", "berselisih", "konflik", "bertengkaran"},
            {"rukun", "akur", "berdamai", "memaafkan"},
            {"iri", "cemburu", "pilih kasih"},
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
        "aliases": {"kerja", "pekerjaan", "kantor", "karier", "profesi", "rekan", "atasan", "bawahan"},
        "concepts": [
            {"kerja", "pekerjaan", "profesi", "karier"}, {"kantor", "tempat kerja"},
            {"atasan", "bos", "pimpinan", "manajer"}, {"rekan", "kolega", "teman kerja"},
            {"rapat", "meeting", "pertemuan"}, {"gaji", "upah", "penghasilan"},
            {"tugas", "tanggung jawab", "deadline", "target"},
        ],
    },
    "Sekolah": {
        "aliases": {"sekolah", "murid", "siswa", "guru", "kelas", "pelajaran", "ujian"},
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
        "aliases": {"umum", "sehari", "hari", "aktivitas", "kegiatan"},
        "concepts": [
            {"makan", "sarapan", "makan siang", "makan malam"},
            {"perjalanan", "liburan", "jalan jalan", "wisata"},
            {"cuaca", "hujan", "panas", "musim"},
            {"hobi", "olahraga", "musik", "film"},
        ],
    },
}


def _normalize(text: str) -> set[str]:
    """Normalisasi ringan; simpan bentuk asli dan variasi imbuhan umum."""
    result = set()
    prefixes = ("meny", "meng", "men", "mem", "peny", "peng", "pen", "pem", "ber", "ter", "per", "di", "me", "pe")
    suffixes = ("nya", "lah", "kah", "kan", "an", "ku", "mu")
    for word in _WORDS.findall(text.casefold()):
        if len(word) < 2:
            continue
        result.add(word)
        base = word
        for suffix in suffixes:
            if base.endswith(suffix) and len(base) - len(suffix) >= 3:
                base = base[:-len(suffix)]
                break
        for prefix in prefixes:
            if base.startswith(prefix) and len(base) - len(prefix) >= 3:
                base = base[len(prefix):]
                break
        if len(base) > 1:
            result.add(base)
    return result


def _concepts_for(tokens: set[str], theme_data: dict) -> set[int]:
    found = set()
    for index, group in enumerate(theme_data["concepts"]):
        group_tokens = set()
        for phrase in group:
            group_tokens.update(_normalize(phrase))
        if tokens.intersection(group_tokens):
            found.add(index)
    return found


class ThemeSearch:
    """Mesin pencarian tematik mandiri tanpa BM25 atau model eksternal."""

    def __init__(self, memory_path: str | Path = "data/pengetahuan_dialog.json"):
        memory = json.loads(Path(memory_path).read_text(encoding="utf-8"))
        if memory.get("format") != "joni-dialog-memory":
            raise ValueError("Format memori dialog Joni tidak dikenal.")
        self.conversations = memory.get("conversations", [])

    def detect_themes(self, query: str) -> list[dict]:
        tokens = _normalize(query)
        detected = []
        for name, data in THEMES.items():
            alias_tokens = set()
            for alias in data["aliases"]:
                alias_tokens.update(_normalize(alias))
            concepts = _concepts_for(tokens, data)
            alias_hits = tokens.intersection(alias_tokens)
            # Tema perlu punya bukti pengenal; konsep menambah keyakinan.
            score = len(alias_hits) + 1.5 * len(concepts)
            if score:
                detected.append({
                    "theme": name,
                    "score": round(score, 3),
                    "matched_terms": sorted(alias_hits),
                    "matched_concepts": sorted(concepts),
                })
        detected.sort(key=lambda item: item["score"], reverse=True)
        return detected

    def search(self, query: str, limit: int = 5) -> list[dict]:
        tokens = _normalize(query)
        if not tokens:
            return []
        detected = self.detect_themes(query)
        if not detected:
            return []
        best_theme_score = detected[0]["score"]
        # Izinkan lebih dari satu tema bila skornya berdekatan.
        active_themes = {
            item["theme"] for item in detected
            if item["score"] >= max(1.0, best_theme_score * 0.65)
        }
        ranked = []
        for conversation in self.conversations:
            theme = conversation.get("theme", "Umum")
            if theme not in active_themes:
                continue
            content = " ".join(
                [conversation.get("title", "")] +
                [turn.get("text", "") for turn in conversation.get("turns", [])]
            )
            content_tokens = _normalize(content)
            content_hits = tokens.intersection(content_tokens)
            data = THEMES[theme]
            query_concepts = _concepts_for(tokens, data)
            content_concepts = _concepts_for(content_tokens, data)
            shared_concepts = query_concepts.intersection(content_concepts)
            if not content_hits and not shared_concepts:
                continue
            concept_coverage = (
                len(shared_concepts) / len(query_concepts)
                if query_concepts else 0.0
            )
            word_coverage = len(content_hits) / len(tokens)
            theme_score = next(
                item["score"] for item in detected if item["theme"] == theme
            )
            score = (
                0.50 * concept_coverage
                + 0.30 * word_coverage
                + 0.20 * (theme_score / best_theme_score)
            )
            ranked.append({
                "score": round(score, 6),
                "theme": theme,
                "id": conversation.get("id"),
                "title": conversation.get("title"),
                "turns": conversation.get("turns", []),
                "matched_terms": sorted(content_hits),
                "matched_concepts": sorted(shared_concepts),
            })
        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked[:max(1, int(limit))]
