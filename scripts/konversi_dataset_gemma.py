#!/usr/bin/env python3
"""Ubah memori dialog Joni menjadi dataset percakapan untuk fine-tuning Gemma/TRL.

Setiap contoh meminta model melanjutkan transkrip dengan satu giliran berikutnya.
Pembagian train/validation dilakukan per percakapan agar giliran dari percakapan
yang sama tidak bocor ke kedua set.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any


DEFAULT_INPUT = "data/pengetahuan_dialog.json"
DEFAULT_TRAIN = "data/processed/joni_gemma_train.jsonl"
DEFAULT_VALIDATION = "data/processed/joni_gemma_validation.jsonl"

INSTRUCTION = (
    "Lanjutkan percakapan berikut dengan tepat satu giliran berikutnya. "
    "Pertahankan nama pembicara, konteks, dan gaya bahasa alami. "
    "Jangan mengulang giliran yang sudah ada."
)


def load_conversations(path: Path) -> list[dict[str, Any]]:
    """Muat dan validasi struktur dasar memori dialog Joni."""
    memory = json.loads(path.read_text(encoding="utf-8"))
    if memory.get("format") != "joni-dialog-memory":
        raise ValueError("Format input bukan joni-dialog-memory.")
    conversations = memory.get("conversations")
    if not isinstance(conversations, list) or not conversations:
        raise ValueError("Memori tidak memiliki daftar conversations yang valid.")

    for index, conversation in enumerate(conversations, start=1):
        turns = conversation.get("turns")
        if not isinstance(turns, list) or len(turns) < 2:
            raise ValueError(f"Percakapan ke-{index} harus memiliki minimal dua giliran.")
        for turn_index, turn in enumerate(turns, start=1):
            speaker = turn.get("speaker")
            text = turn.get("text")
            if not isinstance(speaker, str) or not speaker.strip():
                raise ValueError(
                    f"Nama pembicara kosong pada percakapan ke-{index}, giliran {turn_index}."
                )
            if not isinstance(text, str) or not text.strip():
                raise ValueError(
                    f"Isi giliran kosong pada percakapan ke-{index}, giliran {turn_index}."
                )
    return conversations


def split_conversations(
    conversations: list[dict[str, Any]],
    validation_ratio: float = 0.1,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Pisahkan percakapan utuh secara deterministik, bukan per giliran."""
    if not 0.0 < validation_ratio < 1.0:
        raise ValueError("validation_ratio harus lebih dari 0 dan kurang dari 1.")
    if len(conversations) < 2:
        raise ValueError("Minimal dua percakapan diperlukan untuk train/validation.")

    shuffled = list(conversations)
    random.Random(seed).shuffle(shuffled)
    validation_count = max(1, round(len(shuffled) * validation_ratio))
    validation_count = min(validation_count, len(shuffled) - 1)
    validation = shuffled[:validation_count]
    train = shuffled[validation_count:]
    return train, validation


def examples_for_conversation(conversation: dict[str, Any]) -> list[dict[str, Any]]:
    """Buat satu contoh kelanjutan untuk setiap giliran setelah giliran pertama."""
    turns = conversation["turns"]
    title = str(conversation.get("title") or "Percakapan")
    theme = str(conversation.get("theme") or "Umum")
    examples = []

    for target_index in range(1, len(turns)):
        history = turns[:target_index]
        transcript = "\n".join(
            f"{turn['speaker'].strip()}: {turn['text'].strip()}"
            for turn in history
        )
        target = turns[target_index]
        prompt = (
            f"{INSTRUCTION}\n"
            f"Tema: {theme}\n"
            f"Judul: {title}\n\n"
            f"Transkrip sejauh ini:\n{transcript}"
        )
        completion = f"{target['speaker'].strip()}: {target['text'].strip()}"
        examples.append({
            "messages": [
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": completion},
            ]
        })
    return examples


def examples_for_split(
    conversations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    examples: list[dict[str, Any]] = []
    for conversation in conversations:
        examples.extend(examples_for_conversation(conversation))
    return examples


def write_jsonl(path: Path, examples: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as output:
        for example in examples:
            output.write(json.dumps(example, ensure_ascii=False) + "\n")
    temporary.replace(path)


def convert_memory(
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
    train_examples = examples_for_split(train_conversations)
    validation_examples = examples_for_split(validation_conversations)
    if not train_examples or not validation_examples:
        raise ValueError("Hasil konversi harus memiliki data train dan validation.")

    input_resolved = input_path.resolve()
    if input_resolved in {train_path.resolve(), validation_path.resolve()}:
        raise ValueError("File keluaran tidak boleh menimpa file memori sumber.")
    if train_path.resolve() == validation_path.resolve():
        raise ValueError("File train dan validation harus berbeda.")

    write_jsonl(train_path, train_examples)
    write_jsonl(validation_path, validation_examples)
    return {
        "source_conversations": len(conversations),
        "train_conversations": len(train_conversations),
        "validation_conversations": len(validation_conversations),
        "train_examples": len(train_examples),
        "validation_examples": len(validation_examples),
        "total_examples": len(train_examples) + len(validation_examples),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(DEFAULT_INPUT))
    parser.add_argument("--train-output", type=Path, default=Path(DEFAULT_TRAIN))
    parser.add_argument(
        "--validation-output", type=Path, default=Path(DEFAULT_VALIDATION)
    )
    parser.add_argument("--validation-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    stats = convert_memory(
        args.input,
        args.train_output,
        args.validation_output,
        args.validation_ratio,
        args.seed,
    )
    print("Konversi dataset Joni selesai.")
    for key, value in stats.items():
        print(f"{key}: {value}")
    print(f"train: {args.train_output}")
    print(f"validation: {args.validation_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
