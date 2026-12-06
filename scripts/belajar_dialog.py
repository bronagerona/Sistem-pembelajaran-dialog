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

TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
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


def parse_conversations(path: Path, theme: str = "Umum") -> list[dict]:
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
                    "theme": theme,
                    "theme_terms": THEME_TERMS[theme],
                    "source_file": path.name,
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
    for item in full_conversations:
        theme = item.get("theme", "Umum")
        if theme not in THEME_TERMS:
            raise ValueError(f"Tema percakapan tidak dikenal: {theme}")
        item.setdefault("theme", theme)
        item.setdefault("theme_terms", THEME_TERMS[theme])
    return {
        "format": "joni-dialog-memory",
        "version": 1,
        "method": "bm25-retrieval-plus-multi-turn-storage",
        "description": (
            "Pasangan lama diindeks untuk pencarian BM25. Percakapan multi-giliran "
            "disimpan utuh dengan urutan pembicara dan digunakan sebagai konteks, "
            "bukan bank jawaban atau template respons."
        ),
        "stats": {
            "source_pairs": len(pairs),
            "unique_dialogs": len(unique),
            "vocabulary_size": len(idf),
            "source_conversations": len(full_conversations),
            "theme_counts": dict(sorted(Counter(
                item.get("theme", "Umum") for item in full_conversations
            ).items())),
            "conversation_turns": sum(
                len(item["turns"]) for item in full_conversations
            ),
        },
        "idf": idf,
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
    parser.add_argument(
        "--conversation-theme", action="append", default=[],
        help="Tema untuk setiap --conversation-input, sesuai urutan.",
    )
    parser.add_argument("--output", default="data/pengetahuan_dialog.json")
    args = parser.parse_args()

    source = Path(args.input)
    pairs = parse_pairs(source)
    conversations = []
    if args.conversation_theme and len(args.conversation_theme) != len(args.conversation_input):
        parser.error("Jumlah --conversation-theme harus sama dengan --conversation-input.")
    themes = args.conversation_theme or ["Umum"] * len(args.conversation_input)
    for conversation_path, theme in zip(args.conversation_input, themes):
        if theme not in THEME_TERMS:
            parser.error(f"Tema tidak dikenal: {theme}")
        conversations.extend(parse_conversations(Path(conversation_path), theme))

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
