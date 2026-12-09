"""Format dan pembacaan korpus inti Joni."""
from __future__ import annotations

import re
from pathlib import Path

THEME_TERMS = {
    "Keluarga": "keluarga rumah orang tua anak ayah ibu suami istri pasangan pengasuhan rumah tangga",
    "Saudara": "saudara kakak adik abang hubungan antar saudara saudari",
    "Tetangga": "tetangga warga lingkungan rukun tetangga obrolan sosial gotong royong",
    "Pekerjaan": "pekerjaan kantor rekan kerja atasan bawahan rapat tugas karier tempat kerja",
    "Sekolah": "sekolah murid siswa guru kelas pelajaran belajar ujian teman sekolah",
    "Kampus": "kampus mahasiswa dosen kuliah universitas skripsi organisasi akademik",
    "Perdagangan": "perdagangan pasar jual beli penjual pembeli dagangan harga tawar menawar",
    "Umum": "percakapan umum kegiatan sehari hari beragam topik kehidupan",
}
PAIR_RE = re.compile(r"^Instruction:\s*(.*?)\s*\nResponse:\s*(.*)$", re.DOTALL)
TURN_RE = re.compile(r"^([^:\n]{1,60}):\s*(.+)$")


def parse_core(path: Path) -> tuple[list[dict], list[dict]]:
    """Baca pasangan dan percakapan dengan metadata dari satu berkas korpus inti."""
    text = path.read_text(encoding="utf-8-sig")
    if not text.startswith("# KORPUS INTI JONI\n"):
        raise ValueError(f"Header korpus inti tidak valid: {path}")

    chunks = re.split(r"(?m)^# RECORD\s*$", text)
    pairs: list[dict] = []
    conversations: list[dict] = []
    seen_ids: set[str] = set()
    malformed: list[str] = []

    for number, chunk in enumerate(chunks[1:], start=1):
        chunk = chunk.lstrip("\n")
        header, separator, body = chunk.partition("\n\n")
        if not separator:
            malformed.append(f"record {number}: pemisah metadata dan isi tidak ada")
            continue
        metadata = {}
        for line in header.splitlines():
            if not line.startswith("# "):
                malformed.append(f"record {number}: metadata tidak valid: {line[:60]}")
                continue
            key, sep, value = line[2:].partition(":")
            if not sep:
                malformed.append(f"record {number}: metadata tidak valid: {line[:60]}")
                continue
            metadata[key.strip()] = value.strip()

        record_id = metadata.get("ID", "")
        kind = metadata.get("JENIS", "")
        theme = metadata.get("TEMA", "")
        source = metadata.get("SUMBER", "")
        title = metadata.get("JUDUL", "")
        if not record_id or record_id in seen_ids:
            malformed.append(f"record {number}: ID kosong atau duplikat")
            continue
        seen_ids.add(record_id)
        if theme not in THEME_TERMS or not source:
            malformed.append(f"record {number}: tema atau sumber tidak valid")
            continue

        content = body.strip()
        if kind == "PASANGAN":
            match = PAIR_RE.fullmatch(content)
            if not match:
                malformed.append(f"record {number}: pasangan Instruction/Response tidak valid")
                continue
            instruction, response = (part.strip() for part in match.groups())
            if not instruction or not response:
                malformed.append(f"record {number}: instruksi atau respons kosong")
                continue
            pairs.append({
                "instruction": instruction,
                "response": response,
                "theme": theme,
                "source_file": source,
                "record_id": record_id,
            })
        elif kind == "PERCAKAPAN":
            turns = []
            bad_lines = []
            for line in content.splitlines():
                match = TURN_RE.fullmatch(line.strip())
                if not match:
                    bad_lines.append(line[:60])
                    continue
                speaker, utterance = (part.strip() for part in match.groups())
                if not speaker or not utterance:
                    bad_lines.append(line[:60])
                else:
                    turns.append({"speaker": speaker, "text": utterance})
            if bad_lines or len(turns) < 2:
                malformed.append(f"record {number}: giliran tidak valid {bad_lines[:2]}")
                continue
            conversations.append({
                "id": len(conversations) + 1,
                "record_id": record_id,
                "title": title or f"Percakapan {len(conversations) + 1:03d}",
                "theme": theme,
                "theme_terms": THEME_TERMS[theme],
                "source_file": source,
                "turns": turns,
            })
        else:
            malformed.append(f"record {number}: jenis tidak dikenal: {kind}")

    if malformed:
        raise ValueError("Korpus inti gagal divalidasi: " + "; ".join(malformed[:10]))
    if not pairs and not conversations:
        raise ValueError("Korpus inti kosong.")
    return pairs, conversations
