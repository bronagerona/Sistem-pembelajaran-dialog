#!/usr/bin/env python3
"""Satukan seluruh sumber korpus ke satu berkas inti dengan validasi sebelum penghapusan."""
from __future__ import annotations

import argparse
from pathlib import Path

from scripts.belajar_dialog import THEME_TERMS, parse_conversations, parse_pairs
from scripts.korpus_inti import parse_core

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PAIR_SOURCE = "dialog_alami_joni_500.txt"
CONVERSATION_SOURCES = {
    "dialog_keluarga_alami_joni_batch6.txt": "Keluarga",
    "dialog_liburan_keluarga_alami_joni_batch7.txt": "Keluarga",
    "dialog_tetangga_gotong_royong_alami_joni_batch8.txt": "Tetangga",
    "dialog_suami_istri_alami_joni_batch9.txt": "Keluarga",
    "dialog_suami_istri_alami_joni_batch10.txt": "Keluarga",
    "dialog_suami_istri_alami_joni_batch11.txt": "Keluarga",
    "dialog_istri_tetangga_ngerumpi_alami_joni_batch12.txt": "Tetangga",
    "dialog_istri_tetangga_ngerumpi_alami_joni_batch13.txt": "Tetangga",
    "dialog_istri_tetangga_ngerumpi_alami_joni_batch14.txt": "Tetangga",
    "dialog_random_alami_joni_batch15.txt": "Umum",
    "dialog_antar_saudara_alami_joni_batch16.txt": "Saudara",
    "dialog_antar_saudara_alami_joni_batch17.txt": "Saudara",
    "dialog_antar_saudara_alami_joni_batch18.txt": "Saudara",
    "dialog_antar_saudara_alami_joni_batch19.txt": "Saudara",
    "dialog_lingkungan_kerja_alami_joni_batch20.txt": "Pekerjaan",
    "dialog_lingkungan_kerja_alami_joni_batch21.txt": "Pekerjaan",
    "dialog_murid_sekolah_alami_joni_batch22.txt": "Sekolah",
    "dialog_murid_sekolah_alami_joni_batch23.txt": "Sekolah",
    "dialog_mahasiswa_kampus_alami_joni_batch24.txt": "Kampus",
    "dialog_mahasiswa_kampus_alami_joni_batch25.txt": "Kampus",
    "dialog_mahasiswa_kampus_alami_joni_batch26.txt": "Kampus",
    "dialog_pasar_jual_beli_alami_joni_batch27.txt": "Perdagangan",
    "dialog_pasar_jual_beli_alami_joni_batch28.txt": "Perdagangan",
    "dialog_pasar_jual_beli_alami_joni_batch29.txt": "Perdagangan",
    "dialog_sekolah_alami_joni_batch30.txt": "Sekolah",
    "dialog_saudara_alami_joni_batch30.txt": "Saudara",
    "dialog_keluarga_alami_joni_batch30.txt": "Keluarga",
    "dialog_pekerjaan_alami_joni_batch30.txt": "Pekerjaan",
    "dialog_perdagangan_alami_joni_batch30.txt": "Perdagangan",
    "dialog_umum_alami_joni_batch30.txt": "Umum",
}
CORE_PATH = DATA / "korpus_inti_joni.txt"
DERIVED_AGGREGATE = DATA / "semua_dialog.txt"


def render_core(pairs: list[dict], conversations: list[dict]) -> str:
    lines = [
        "# KORPUS INTI JONI",
        "# FORMAT: 1",
        "# Metadata mempertahankan jenis, tema, sumber, judul, dan urutan giliran.",
        "",
    ]
    for index, pair in enumerate(pairs, start=1):
        lines.extend([
            "# RECORD",
            f"# ID: P{index:06d}",
            "# JENIS: PASANGAN",
            "# TEMA: Umum",
            f"# SUMBER: {PAIR_SOURCE}",
            f"# JUDUL: Pasangan Instruction Response {index:06d}",
            "",
            f"Instruction: {pair['instruction']}",
            f"Response: {pair['response']}",
            "",
        ])
    for index, item in enumerate(conversations, start=1):
        lines.extend([
            "# RECORD",
            f"# ID: D{index:06d}",
            "# JENIS: PERCAKAPAN",
            f"# TEMA: {item['theme']}",
            f"# SUMBER: {item['source_file']}",
            f"# JUDUL: {item['title']}",
            "",
        ])
        lines.extend(f"{turn['speaker']}: {turn['text']}" for turn in item["turns"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def normalized_pair(item: dict) -> tuple[str, str]:
    return item["instruction"], item["response"]


def normalized_conversation(item: dict) -> tuple:
    return (
        item["title"], item["theme"], item["source_file"],
        tuple((turn["speaker"], turn["text"]) for turn in item["turns"]),
    )


def migrate(delete_sources: bool = False) -> tuple[int, int, int]:
    if CORE_PATH.exists():
        raise FileExistsError(f"{CORE_PATH} sudah ada; migrasi tidak akan menimpanya.")

    pair_path = DATA / PAIR_SOURCE
    if not pair_path.is_file():
        raise FileNotFoundError(f"Sumber pasangan tidak ditemukan: {pair_path}")
    pairs = parse_pairs(pair_path)

    conversations = []
    for filename, theme in CONVERSATION_SOURCES.items():
        path = DATA / filename
        if not path.is_file():
            raise FileNotFoundError(f"Sumber percakapan tidak ditemukan: {path}")
        if theme not in THEME_TERMS:
            raise ValueError(f"Tema tidak dikenal: {theme}")
        conversations.extend(parse_conversations(path, theme))

    expected_txt = {PAIR_SOURCE, *CONVERSATION_SOURCES, DERIVED_AGGREGATE.name}
    actual_txt = {path.name for path in DATA.glob("*.txt") if path.name != CORE_PATH.name}
    if actual_txt != expected_txt:
        raise ValueError(
            f"Daftar sumber tidak cocok. Tidak terdaftar={sorted(actual_txt - expected_txt)}, "
            f"hilang={sorted(expected_txt - actual_txt)}"
        )

    temporary = CORE_PATH.with_suffix(".txt.tmp")
    temporary.write_text(render_core(pairs, conversations), encoding="utf-8")
    parsed_pairs, parsed_conversations = parse_core(temporary)

    if [normalized_pair(item) for item in parsed_pairs] != [normalized_pair(x) for x in pairs]:
        temporary.unlink(missing_ok=True)
        raise ValueError("Validasi pasangan gagal: isi atau urutannya berubah.")
    if [normalized_conversation(item) for item in parsed_conversations] != [
        normalized_conversation(x) for x in conversations
    ]:
        temporary.unlink(missing_ok=True)
        raise ValueError("Validasi percakapan gagal: metadata, isi, atau urutan giliran berubah.")

    temporary.replace(CORE_PATH)
    if delete_sources:
        # Sumber hanya dihapus setelah korpus inti berhasil dibaca ulang dan dibandingkan.
        for filename in sorted(expected_txt):
            (DATA / filename).unlink()
    return len(pairs), len(conversations), sum(len(x["turns"]) for x in conversations)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--delete-sources", action="store_true",
        help="Hapus sumber lama hanya setelah validasi korpus inti berhasil.",
    )
    args = parser.parse_args()
    pair_count, conversation_count, turn_count = migrate(args.delete_sources)
    print(
        f"Migrasi berhasil: {pair_count} pasangan, {conversation_count} percakapan, "
        f"{turn_count} giliran."
    )
    print(f"Korpus inti: {CORE_PATH}")
    print("Sumber lama dipensiunkan." if args.delete_sources else "Sumber lama dipertahankan.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
