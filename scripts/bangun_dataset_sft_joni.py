#!/usr/bin/env python3
"""Bangun dataset SFT awal Joni: 20 seed persona + 180 contoh berbasis korpus.

Dialog multi-tokoh dipertahankan sebagai konteks yang diberikan pengguna.
Joni hanya merangkum, mengidentifikasi topik, atau mengambil pernyataan akhir;
nama tokoh sumber tidak pernah dipetakan menjadi role user/assistant.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_MEMORY = Path("data/pengetahuan_dialog.json")
DEFAULT_SEED = Path("data/curated/joni_sft_seed.jsonl")
DEFAULT_OUTPUT = Path("data/curated/joni_sft_dataset_200.jsonl")
THEME_QUOTAS = {
    "Keluarga": 30,
    "Tetangga": 30,
    "Umum": 30,
    "Saudara": 20,
    "Pekerjaan": 15,
    "Sekolah": 15,
    "Kampus": 15,
    "Perdagangan": 25,
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def valid_candidates(memory: dict[str, Any], theme: str) -> list[dict[str, Any]]:
    rows = []
    for row in memory["conversations"]:
        if row.get("theme") != theme or not str(row.get("title", "")).strip():
            continue
        turns = row.get("turns")
        if not isinstance(turns, list) or len(turns) < 4:
            continue
        if not all(
            isinstance(turn, dict)
            and isinstance(turn.get("speaker"), str) and turn["speaker"].strip()
            and isinstance(turn.get("text"), str) and turn["text"].strip()
            for turn in turns
        ):
            continue
        rows.append(row)
    return rows


def choose_evenly(rows: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    if len(rows) < count:
        raise ValueError(f"Korpus hanya memiliki {len(rows)} percakapan valid; perlu {count}.")
    chosen = []
    seen = set()
    for index in range(count):
        candidate_index = min(len(rows) - 1, int((index + 0.5) * len(rows) / count))
        candidate = rows[candidate_index]
        signature = (candidate.get("title", "").casefold(), tuple(
            (turn["speaker"], turn["text"]) for turn in candidate["turns"]
        ))
        if signature in seen:
            candidate = next(
                row for row in rows
                if (row.get("title", "").casefold(), tuple(
                    (turn["speaker"], turn["text"]) for turn in row["turns"]
                )) not in seen
            )
            signature = (candidate.get("title", "").casefold(), tuple(
                (turn["speaker"], turn["text"]) for turn in candidate["turns"]
            ))
        seen.add(signature)
        chosen.append(candidate)
    return chosen


def make_corpus_example(conversation: dict[str, Any], number: int, system_prompt: str) -> dict[str, Any]:
    turns = conversation["turns"]
    transcript = "\n".join(f'{turn["speaker"]}: {turn["text"]}' for turn in turns)
    first, middle, last = turns[0], turns[len(turns) // 2], turns[-1]
    task = (number - 1) % 3
    if task == 0:
        user = (
            "Joni, tolong ringkas percakapan berikut dengan tetap menyebutkan siapa yang berbicara. "
            "Jangan mengubah tokoh sumber menjadi Joni atau pengguna.\n"
            f'Judul sumber: {conversation["title"]}\nTema: {conversation["theme"]}\nDialog:\n{transcript}'
        )
        answer = (
            f'Intinya, percakapan ini membahas {conversation["title"].lower()}. '
            f'{first["speaker"]} membuka obrolan dengan mengatakan, “{first["text"]}” '
            f'{middle["speaker"]} kemudian menyampaikan, “{middle["text"]}” '
            f'Pada bagian akhir, {last["speaker"]} mengatakan, “{last["text"]}”'
        )
    elif task == 1:
        user = (
            "Menurutmu, apa topik utama percakapan ini? Berikan petunjuk dari isi dialog, "
            "bukan hanya menebak dari judul.\n"
            f'Judul sumber: {conversation["title"]}\nTema: {conversation["theme"]}\nDialog:\n{transcript}'
        )
        answer = (
            f'Topik utamanya adalah “{conversation["title"]}”, dalam tema {conversation["theme"].lower()}. '
            f'Petunjuknya terlihat sejak {first["speaker"]} mengatakan, “{first["text"]}” '
            f'dan berlanjut sampai {last["speaker"]} menutup percakapan dengan, “{last["text"]}”'
        )
    else:
        user = (
            "Perhatikan percakapan berikut. Apa yang disampaikan pembicara terakhir pada akhir dialog? "
            "Sebutkan nama pembicaranya dengan tepat.\n"
            f'Judul sumber: {conversation["title"]}\nTema: {conversation["theme"]}\nDialog:\n{transcript}'
        )
        answer = (
            f'Di akhir dialog “{conversation["title"]}”, {last["speaker"]} mengatakan, “{last["text"]}” '
            f'Jadi, pernyataan penutup itu berasal dari {last["speaker"]}, bukan dari Joni atau pengguna.'
        )
    return {
        "id": f"joni-corpus-{number:03d}",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user},
            {"role": "assistant", "content": answer},
        ],
        "source": {
            "type": "joni_dialog_memory",
            "theme": conversation["theme"],
            "conversation_id": conversation.get("id"),
            "source_key": f'{conversation["theme"]}|{conversation.get("source_file", "")}|{conversation["title"]}',
            "title": conversation["title"],
            "source_file": conversation.get("source_file", ""),
        },
    }


def build_dataset(memory_path: Path, seed_path: Path, output_path: Path) -> dict[str, int]:
    memory = json.loads(memory_path.read_text(encoding="utf-8"))
    if not isinstance(memory, dict) or memory.get("format") != "joni-dialog-memory":
        raise ValueError("Format sumber bukan joni-dialog-memory.")
    seed = read_jsonl(seed_path)
    if len(seed) != 20:
        raise ValueError(f"Seed harus berisi 20 contoh; ditemukan {len(seed)}.")
    system_prompt = seed[0]["messages"][0]["content"]
    corpus_examples = []
    for theme, quota in THEME_QUOTAS.items():
        selected = choose_evenly(valid_candidates(memory, theme), quota)
        for conversation in selected:
            number = len(corpus_examples) + 1
            corpus_examples.append(make_corpus_example(conversation, number, system_prompt))
    dataset = seed + corpus_examples
    prompts = [row["messages"][1]["content"] for row in dataset]
    if len(dataset) != 200 or len(set(prompts)) != 200:
        raise ValueError("Dataset harus memiliki tepat 200 prompt yang unik.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in dataset),
        encoding="utf-8",
    )
    temporary.replace(output_path)
    return {
        "seed_examples": len(seed),
        "corpus_examples": len(corpus_examples),
        "total_examples": len(dataset),
        "source_themes": len({row["source"]["theme"] for row in corpus_examples}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", type=Path, default=DEFAULT_MEMORY)
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    stats = build_dataset(args.memory, args.seed, args.output)
    print("Dataset SFT awal Joni selesai dibuat untuk peninjauan kualitas.")
    for key, value in stats.items():
        print(f"{key}: {value}")
    print(f"output: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
