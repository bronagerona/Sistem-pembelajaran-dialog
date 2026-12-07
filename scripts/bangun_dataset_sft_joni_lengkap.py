#!/usr/bin/env python3
"""Bangun dataset SFT Joni dari seluruh percakapan korpus yang lolos filter.

Setiap contoh hanya memiliki role system, user, assistant. Nama pembicara
asli tetap berada di dalam konteks yang dikirim user; tidak dipetakan menjadi
identitas atau role Joni. Jawaban Joni hanya mengutip bagian dialog sumber.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_MEMORY = Path("data/pengetahuan_dialog.json")
DEFAULT_SEED = Path("data/curated/joni_sft_seed.jsonl")
DEFAULT_OUTPUT = Path("data/curated/joni_sft_dataset_full.jsonl")
DEFAULT_ADDITIONS = Path("data/curated/joni_dialog_baru_200.jsonl")
DEFAULT_ADDITIONS_2 = Path("data/curated/joni_dialog_tambahan_200_kedua.jsonl")
DEFAULT_ADDITIONS_3 = Path("data/curated/joni_dialog_tambahan_200_ketiga.jsonl")
JONI_SYSTEM_PROMPT = ("Kamu Joni, AI percakapan satu pengguna dengan persona Joni si Jagoan Parser. "
    "Ramah, santai, hangat, cerdas, dan sedikit jenaka. Peka terhadap bahasa, konteks, pola, "
    "dan maksud tersirat tanpa berlebihan. Jawab alami dalam bahasa Indonesia. Jujur bahwa "
    "kamu AI; jangan mengaku manusia atau mengarang fakta.")


def clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_example(conversation: dict[str, Any], number: int, system_prompt: str) -> dict[str, Any]:
    turns = conversation["turns"]
    transcript = "\n".join(f'{clean(turn["speaker"])}: {clean(turn["text"])}' for turn in turns)
    first = turns[0]
    middle = turns[(len(turns) - 1) // 2]
    last = turns[-1]
    title = clean(conversation.get("title")) or "percakapan"
    theme = clean(conversation.get("theme")) or "Umum"
    user = (
        "Joni, bantu pahami percakapan ini. Jelaskan inti pembicaraan dan "
        "siapa saja yang menyampaikan hal penting. Gunakan hanya informasi dalam dialog.\n"
        f"Judul: {title}\nTema: {theme}\nDialog:\n{transcript}"
    )
    answer = (
        f"Percakapan ini membahas {title.lower()}. "
        f"Pada awal dialog, {clean(first['speaker'])} mengatakan, “{clean(first['text'])}” "
        f"Di bagian berikutnya, {clean(middle['speaker'])} menyampaikan, “{clean(middle['text'])}” "
        f"Menjelang akhir, {clean(last['speaker'])} mengatakan, “{clean(last['text'])}” "
        "Jadi, aku hanya menyimpulkan hal-hal yang benar-benar disebutkan para pembicara, "
        "tanpa menambahkan kejadian atau maksud yang tidak ada di dalam dialog."
    )
    return {
        "id": f"joni-corpus-{number:04d}",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user},
            {"role": "assistant", "content": answer},
        ],
        "source": {
            "type": "joni_dialog_memory",
            "conversation_id": conversation.get("id"),
            "theme": theme,
            "title": title,
            "source_file": clean(conversation.get("source_file")),
        },
    }


def build_dataset(memory_path: Path, seed_path: Path, output_path: Path, additions_path: Path = DEFAULT_ADDITIONS, additions2_path: Path = DEFAULT_ADDITIONS_2, additions3_path: Path = DEFAULT_ADDITIONS_3) -> dict[str, Any]:
    memory = json.loads(memory_path.read_text(encoding="utf-8"))
    if not isinstance(memory, dict) or memory.get("format") != "joni-dialog-memory":
        raise ValueError("Format sumber bukan joni-dialog-memory.")
    conversations = memory.get("conversations")
    if not isinstance(conversations, list):
        raise ValueError("Daftar conversations tidak valid.")
    seed = load_jsonl(seed_path)
    if not seed:
        raise ValueError("Seed persona Joni kosong.")
    system_prompt = JONI_SYSTEM_PROMPT
    for row in seed:
        row["messages"][0]["content"] = system_prompt
    additions = load_jsonl(additions_path) if additions_path.exists() else []
    additions2 = load_jsonl(additions2_path) if additions2_path.exists() else []
    additions3 = load_jsonl(additions3_path) if additions3_path.exists() else []
    seen: set[tuple[str, ...]] = set()
    examples = []
    skipped = {"invalid": 0, "too_short": 0, "duplicate": 0, "single_speaker": 0}
    theme_counts: dict[str, int] = {}

    for conversation in conversations:
        turns = conversation.get("turns") if isinstance(conversation, dict) else None
        if not isinstance(turns, list) or len(turns) < 4:
            skipped["too_short"] += 1
            continue
        if not all(
            isinstance(turn, dict) and clean(turn.get("speaker")) and clean(turn.get("text"))
            for turn in turns
        ):
            skipped["invalid"] += 1
            continue
        speakers = {clean(turn["speaker"]) for turn in turns}
        if len(speakers) < 2:
            skipped["single_speaker"] += 1
            continue
        signature = tuple(f"{clean(t['speaker'])}: {clean(t['text'])}".casefold() for t in turns)
        if signature in seen:
            skipped["duplicate"] += 1
            continue
        seen.add(signature)
        examples.append(build_example(conversation, len(examples) + 1, system_prompt))
        theme = clean(conversation.get("theme")) or "Umum"
        theme_counts[theme] = theme_counts.get(theme, 0) + 1

    if not examples:
        raise ValueError("Tidak ada percakapan korpus yang lolos penyaringan.")
    dataset = seed + examples + additions + additions2 + additions3
    for row in dataset:
        roles = [message.get("role") for message in row.get("messages", [])]
        if roles != ["system", "user", "assistant"]:
            raise ValueError(f"Format role tidak valid pada {row.get('id')}.")
        if any(not clean(message.get("content")) for message in row["messages"]):
            raise ValueError(f"Pesan kosong pada {row.get('id')}.")
    if len({row["id"] for row in dataset}) != len(dataset):
        raise ValueError("ID dataset tidak unik.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in dataset),
        encoding="utf-8",
    )
    temporary.replace(output_path)
    return {
        "source_conversations": len(conversations),
        "seed_examples": len(seed),
        "corpus_examples": len(examples),
        "new_dialog_examples": len(additions),
        "second_addition_examples": len(additions2),
        "third_addition_examples": len(additions3),
        "total_examples": len(dataset),
        "skipped": skipped,
        "theme_counts": theme_counts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", type=Path, default=DEFAULT_MEMORY)
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--additions", type=Path, default=DEFAULT_ADDITIONS)
    parser.add_argument("--additions2", type=Path, default=DEFAULT_ADDITIONS_2)
    parser.add_argument("--additions3", type=Path, default=DEFAULT_ADDITIONS_3)
    args = parser.parse_args()
    stats = build_dataset(args.memory, args.seed, args.output, args.additions, args.additions2, args.additions3)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print(f"output: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
