#!/usr/bin/env python3
"""Bangun memori dialog Joni dari pasangan dan percakapan multi-giliran.

Pasangan Instruction/Response tetap disimpan pada indeks lama. Percakapan
multi-giliran disimpan utuh beserta urutan pembicara; tidak diubah menjadi
bank jawaban atau template respons.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

from src.neural_mini import train_neural_mini

TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
PAIR_RE = re.compile(
    r"^Instruction:\s*(.*?)\s*\nResponse:\s*(.*)$", re.DOTALL
)
TURN_RE = re.compile(r"^([^:\n]{1,60}):\s*(.+)$")
TITLE_RE = re.compile(r"^#\s*\d+\s*[—-]\s*(.+)$")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.casefold())


def parse_pairs(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8-sig")
    pairs = []
    malformed = []
    for number, block in enumerate(re.split(r"\n\s*\n", text), start=1):
        block = block.strip()
        if not block or block.startswith("#"):
            continue
        match = PAIR_RE.fullmatch(block)
        if not match:
            malformed.append(number)
            continue
        instruction, response = (part.strip() for part in match.groups())
        if instruction and response:
            pairs.append({"instruction": instruction, "response": response})
        else:
            malformed.append(number)
    if malformed:
        raise ValueError(f"Blok pasangan tidak valid (urutan blok): {malformed[:10]}")
    if not pairs:
        raise ValueError(f"Tidak ada pasangan Instruction/Response di {path}.")
    return pairs


def parse_conversations(path: Path) -> list[dict]:
    """Baca blok percakapan berisi baris 'Nama Pembicara: ucapan'."""
    text = path.read_text(encoding="utf-8-sig")
    conversations = []
    malformed = []
    for number, block in enumerate(re.split(r"\n\s*\n", text), start=1):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        title = None
        turns = []
        for line in lines:
            if line.startswith("#"):
                title_match = TITLE_RE.match(line)
                if title_match:
                    title = title_match.group(1).strip()
                continue
            match = TURN_RE.fullmatch(line)
            if not match:
                malformed.append((number, line[:80]))
                continue
            speaker, utterance = (part.strip() for part in match.groups())
            if not speaker or not utterance:
                malformed.append((number, line[:80]))
                continue
            turns.append({"speaker": speaker, "text": utterance})
        if turns:
            if len(turns) < 2:
                malformed.append((number, "percakapan kurang dari dua giliran"))
            else:
                conversations.append({
                    "id": len(conversations) + 1,
                    "title": title or f"Percakapan {len(conversations) + 1:03d}",
                    "turns": turns,
                })
    if malformed:
        raise ValueError(
            f"Baris percakapan tidak valid (blok, cuplikan): {malformed[:10]}"
        )
    if not conversations:
        raise ValueError(f"Tidak ada percakapan multi-giliran di {path}.")
    return conversations


def build_index(
    pairs: list[dict[str, str]], conversations: list[dict] | None = None
) -> dict:
    unique = []
    seen = set()
    for pair in pairs:
        key = " ".join(tokenize(pair["instruction"]))
        if key and key not in seen:
            unique.append(pair)
            seen.add(key)

    docs = [tokenize(item["instruction"]) for item in unique]
    df = Counter(token for doc in docs for token in set(doc))
    total = len(docs)
    idf = {
        token: round(math.log(1 + (total - count + 0.5) / (count + 0.5)), 8)
        for token, count in sorted(df.items())
    }
    examples = []
    for index, (pair, tokens) in enumerate(zip(unique, docs), start=1):
        tf = Counter(tokens)
        examples.append({
            "id": index,
            "instruction": pair["instruction"],
            "response": pair["response"],
            "tokens": dict(sorted(tf.items())),
        })

    full_conversations = conversations or []
    neural_training_texts = [
        f"{item['instruction']} {item['response']}" for item in unique
    ]
    neural_training_texts.extend(
        " ".join([item.get("title", "")] + [turn["text"] for turn in item["turns"]])
        for item in full_conversations
    )
    neural_mini = train_neural_mini(neural_training_texts)
    return {
        "format": "joni-dialog-memory",
        "version": 1,
        "method": "bm25-plus-neural-mini-semantic-retrieval-and-multi-turn-storage",
        "description": (
            "BM25 mencari kecocokan kata; Neural Mini menyediakan skor kemiripan "
            "embedding yang dilatih ringan dari korpus. Percakapan multi-giliran "
            "disimpan utuh sebagai konteks, bukan bank jawaban atau template."
        ),
        "stats": {
            "source_pairs": len(pairs),
            "unique_dialogs": len(unique),
            "vocabulary_size": len(idf),
            "source_conversations": len(full_conversations),
            "conversation_turns": sum(
                len(item["turns"]) for item in full_conversations
            ),
        },
        "idf": idf,
        "neural_mini": neural_mini,
        "examples": examples,
        "conversations": full_conversations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="data/dialog_alami_joni_216.txt")
    parser.add_argument(
        "--conversation-input",
        action="append",
        default=[],
        help="File percakapan multi-giliran; opsi ini boleh diulang.",
    )
    parser.add_argument("--output", default="data/pengetahuan_dialog.json")
    args = parser.parse_args()

    source = Path(args.input)
    pairs = parse_pairs(source)
    conversations = []
    for conversation_path in args.conversation_input:
        conversations.extend(parse_conversations(Path(conversation_path)))

    memory = build_index(pairs, conversations)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(
        json.dumps(memory, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(target)
    stats = memory["stats"]
    print(
        "Belajar dialog selesai: "
        f"{stats['source_pairs']} pasangan dibaca, "
        f"{stats['unique_dialogs']} pasangan unik, "
        f"{stats['source_conversations']} percakapan utuh, "
        f"{stats['conversation_turns']} giliran, "
        f"{stats['vocabulary_size']} kata indeks."
    )
    print(f"Memori tersimpan: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
