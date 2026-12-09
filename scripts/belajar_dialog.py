#!/usr/bin/env python3
"""Bangun memori pencarian tema Joni dari satu korpus inti."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from scripts.korpus_inti import THEME_TERMS, parse_core

TOKEN_RE = re.compile(r"[\\w]+", re.UNICODE)
PAIR_RE = re.compile(r"^Instruction:\s*(.*?)\s*\nResponse:\s*(.*)$", re.DOTALL)
TURN_RE = re.compile(r"^([^:\n]{1,60}):\s*(.+)$")
TITLE_RE = re.compile(r"^#\s*\d+\s*[—-]\s*(.+)$")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.casefold())


def parse_pairs(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8-sig")
    pairs, malformed = [], []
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


def parse_conversations(path: Path, theme: str = "Umum") -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    conversations, malformed = [], []
    for number, block in enumerate(re.split(r"\n\s*\n", text), start=1):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        title, turns = None, []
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
                    "theme": theme,
                    "theme_terms": THEME_TERMS[theme],
                    "source_file": path.name,
                    "turns": turns,
                })
    if malformed:
        raise ValueError(f"Baris percakapan tidak valid: {malformed[:10]}")
    if not conversations:
        raise ValueError(f"Tidak ada percakapan multi-giliran di {path}.")
    return conversations


def build_index(pairs: list[dict], conversations: list[dict] | None = None) -> dict:
    full_conversations = conversations or []
    for item in full_conversations:
        theme = item.get("theme", "Umum")
        if theme not in THEME_TERMS:
            raise ValueError(f"Tema percakapan tidak dikenal: {theme}")
        item.setdefault("theme", theme)
        item.setdefault("theme_terms", THEME_TERMS[theme])
    return {
        "format": "joni-dialog-memory",
        "version": 1,
        "method": "theme-search-conversation-memory",
        "description": (
            "Percakapan multi-giliran disimpan utuh dengan urutan pembicara "
            "untuk pencarian berdasarkan tema dan konteks."
        ),
        "stats": {
            "source_pairs": len(pairs),
            "source_conversations": len(full_conversations),
            "theme_counts": dict(sorted(Counter(
                item.get("theme", "Umum") for item in full_conversations
            ).items())),
            "conversation_turns": sum(len(item["turns"]) for item in full_conversations),
        },
        "conversations": full_conversations,
        # Pasangan disimpan sebagai konteks pengetahuan; mesin tidak
        # mengeluarkan kolom response sebagai jawaban siap pakai.
        "pair_contexts": [
            {
                "record_id": item.get("record_id"),
                "theme": item.get("theme", "Umum"),
                "source_file": item.get("source_file", ""),
                "instruction": item["instruction"],
                "response": item["response"],
                "use": "konteks_pengetahuan_bukan_jawaban",
            }
            for item in pairs
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-input", default="data/korpus_inti_joni.txt")
    parser.add_argument("--output", default="data/pengetahuan_dialog.json")
    args = parser.parse_args()

    pairs, conversations = parse_core(Path(args.core_input))
    memory = build_index(pairs, conversations)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(memory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
    stats = memory["stats"]
    print(
        f"Belajar dialog selesai: {stats['source_pairs']} pasangan dibaca, "
        f"{stats['source_conversations']} percakapan utuh, "
        f"{stats['conversation_turns']} giliran."
    )
    print(f"Memori tersimpan: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
