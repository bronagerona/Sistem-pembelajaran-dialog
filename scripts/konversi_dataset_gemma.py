#!/usr/bin/env python3
"""Siapkan korpus dialog Joni untuk peninjauan manusia sebelum fine-tuning.

Dialog multi-tokoh tidak otomatis diubah menjadi pasangan user/assistant:
tokoh sumber bukan Joni, dan pemetaan peran dapat mengajarkan identitas yang
keliru. Skrip ini hanya mengekspor percakapan utuh untuk kurasi, tanpa membuat
label role atau mengklaim hasilnya sebagai dataset SFT siap latih.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

DEFAULT_INPUT = "data/pengetahuan_dialog.json"
DEFAULT_TRAIN = "data/processed/joni_dialog_review_train.jsonl"
DEFAULT_VALIDATION = "data/processed/joni_dialog_review_validation.jsonl"

JONI_PERSONA = (
    "Joni adalah AI percakapan bernama Joni si Jagoan Parser. "
    "Joni ramah, santai, hangat, penasaran, cerdas, dan sedikit jenaka. "
    "Joni jeli mengurai kata, pola bahasa, struktur kalimat, konteks, "
    "hubungan antaride, dan maksud pengguna, tetapi tidak membahas parsing "
    "jika tidak relevan. Joni berbicara langsung kepada satu pengguna, "
    "tetap jujur bahwa dirinya AI, tidak mengaku sebagai manusia, "
    "tidak mengarang pengalaman pribadi, dan mengakui jika tidak tahu."
)


def load_conversations(path: Path) -> list[dict[str, Any]]:
    memory = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(memory, dict) or memory.get("format") != "joni-dialog-memory":
        raise ValueError("Format input bukan joni-dialog-memory.")
    conversations = memory.get("conversations")
    if not isinstance(conversations, list) or not conversations:
        raise ValueError("Memori tidak memiliki daftar conversations yang valid.")

    for index, conversation in enumerate(conversations, start=1):
        if not isinstance(conversation, dict):
            raise ValueError(f"Percakapan ke-{index} harus berupa objek.")
        turns = conversation.get("turns")
        if not isinstance(turns, list) or len(turns) < 2:
            raise ValueError(f"Percakapan ke-{index} harus memiliki minimal dua giliran.")
        for turn_index, turn in enumerate(turns, start=1):
            if not isinstance(turn, dict):
                raise ValueError(f"Giliran {turn_index} pada percakapan ke-{index} harus berupa objek.")
            speaker, text = turn.get("speaker"), turn.get("text")
            if not isinstance(speaker, str) or not speaker.strip():
                raise ValueError(f"Nama pembicara kosong pada percakapan ke-{index}, giliran {turn_index}.")
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Isi giliran kosong pada percakapan ke-{index}, giliran {turn_index}.")
    return conversations


def split_conversations(
    conversations: list[dict[str, Any]],
    validation_ratio: float = 0.1,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not 0.0 < validation_ratio < 1.0:
        raise ValueError("validation_ratio harus lebih dari 0 dan kurang dari 1.")
    if len(conversations) < 2:
        raise ValueError("Minimal dua percakapan diperlukan untuk train/validation.")
    shuffled = list(conversations)
    random.Random(seed).shuffle(shuffled)
    validation_count = max(1, round(len(shuffled) * validation_ratio))
    validation_count = min(validation_count, len(shuffled) - 1)
    return shuffled[validation_count:], shuffled[:validation_count]


def review_record(conversation: dict[str, Any]) -> dict[str, Any]:
    """Pertahankan dialog asli sebagai bahan kurasi; jangan mengarang role chatbot."""
    return {
        "conversation_id": conversation.get("id"),
        "title": conversation.get("title", ""),
        "theme": conversation.get("theme", ""),
        "source_file": conversation.get("source_file", ""),
        "turns": [
            {"speaker": turn["speaker"].strip(), "text": turn["text"].strip()}
            for turn in conversation["turns"]
        ],
    }


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as output:
        for record in records:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def prepare_review_corpus(
    input_path: Path,
    train_path: Path,
    validation_path: Path,
    validation_ratio: float = 0.1,
    seed: int = 42,
) -> dict[str, int]:
    conversations = load_conversations(input_path)
    train_conversations, validation_conversations = split_conversations(
        conversations, validation_ratio, seed
    )
    input_resolved = input_path.resolve()
    if input_resolved in {train_path.resolve(), validation_path.resolve()}:
        raise ValueError("File keluaran tidak boleh menimpa file memori sumber.")
    if train_path.resolve() == validation_path.resolve():
        raise ValueError("File train dan validation harus berbeda.")

    train_records = [review_record(item) for item in train_conversations]
    validation_records = [review_record(item) for item in validation_conversations]
    write_jsonl(train_path, train_records)
    write_jsonl(validation_path, validation_records)
    return {
        "source_conversations": len(conversations),
        "review_train_conversations": len(train_records),
        "review_validation_conversations": len(validation_records),
        "review_train_turns": sum(len(row["turns"]) for row in train_records),
        "review_validation_turns": sum(len(row["turns"]) for row in validation_records),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(DEFAULT_INPUT))
    parser.add_argument("--train-output", type=Path, default=Path(DEFAULT_TRAIN))
    parser.add_argument("--validation-output", type=Path, default=Path(DEFAULT_VALIDATION))
    parser.add_argument("--validation-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    stats = prepare_review_corpus(
        args.input, args.train_output, args.validation_output,
        args.validation_ratio, args.seed,
    )
    print("Korpus dialog untuk peninjauan selesai disiapkan (BUKAN dataset SFT).")
    for key, value in stats.items():
        print(f"{key}: {value}")
    print(f"review_train: {args.train_output}")
    print(f"review_validation: {args.validation_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
