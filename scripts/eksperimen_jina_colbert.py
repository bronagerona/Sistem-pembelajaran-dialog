"""Eksperimen retrieval Jina-ColBERT-v2 pada memori dialog Joni.

Opsional dan terisolasi: tidak dipakai oleh runtime Joni atau workflow belajar.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

MODEL_ID = "jinaai/jina-colbert-v2"

QUERIES = [
    ("sehari-hari-1", "Anakku besok ada tes, tapi dari tadi kelihatan murung."),
    ("sehari-hari-2", "Adik sekarang kalau diajak ngomong selalu menjawab ketus."),
    ("sehari-hari-3", "Orang sebelah suka memutar suara keras ketika orang sudah mau tidur."),
    ("sehari-hari-4", "Di kantor aku sering kebagian pekerjaan yang bukan tugasku."),
    ("tersirat-1", "Sejak kejadian kemarin, mereka belum saling menyapa."),
    ("tersirat-2", "Setiap pulang kerja, anak-anak sudah tidur."),
    ("tersirat-3", "Aku sampai harus menutup jendela karena suara dari sebelah."),
    ("tersirat-4", "Harga yang ditawarkan masih belum cocok dengan uangku."),
    ("luar-domain-1", "Mengapa planet Saturnus memiliki cincin?"),
    ("luar-domain-2", "Bagaimana proses fotosintesis berlangsung?"),
    ("luar-domain-3", "Siapa penemu teori relativitas?"),
    ("luar-domain-4", "Bagaimana cara kerja mesin pembakaran?"),
]


def conversation_text(conversation: dict) -> str:
    """Representasikan seluruh dialog tanpa mengubah urutan giliran."""
    parts = [conversation.get("title", "")]
    for turn in conversation.get("turns", []):
        speaker = turn.get("speaker", "")
        text = turn.get("text", "")
        if text:
            parts.append(f"{speaker}: {text}" if speaker else text)
    return "\n".join(part for part in parts if part)


def load_memory(path: Path) -> list[dict]:
    memory = json.loads(path.read_text(encoding="utf-8"))
    if memory.get("format") != "joni-dialog-memory":
        raise ValueError("Format memori dialog Joni tidak dikenal.")
    conversations = memory.get("conversations")
    if not isinstance(conversations, list) or not conversations:
        raise ValueError("Memori tidak berisi daftar percakapan.")
    return conversations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", type=Path, default=Path("data/pengetahuan_dialog.json"))
    parser.add_argument("--model", default=MODEL_ID)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--query", action="append", help="Kueri tambahan; dapat diulang.")
    args = parser.parse_args()

    if args.batch_size < 1 or args.limit < 1:
        parser.error("--batch-size dan --limit harus lebih besar dari nol.")

    conversations = load_memory(args.memory)
    documents = [conversation_text(item) for item in conversations]
    if any(not document.strip() for document in documents):
        raise ValueError("Ada percakapan kosong; indeks eksperimen dibatalkan.")

    try:
        from sentence_transformers import MultiVectorEncoder
    except ImportError as exc:
        raise SystemExit(
            'Dependensi belum terpasang. Jalankan: pip install -r '
            'experiments/colbert/requirements.txt'
        ) from exc

    print(f"Model: {args.model}")
    print(f"Perangkat: {args.device}")
    print(f"Jumlah percakapan utuh: {len(conversations)}")
    started = time.perf_counter()
    model = MultiVectorEncoder(
        args.model,
        trust_remote_code=True,
        device=args.device,
    )
    print(f"Waktu muat model: {time.perf_counter() - started:.2f} detik")

    started = time.perf_counter()
    document_vectors = model.encode_document(
        documents,
        batch_size=args.batch_size,
        show_progress_bar=True,
    )
    print(f"Waktu pengindeksan awal: {time.perf_counter() - started:.2f} detik")

    queries = list(QUERIES)
    queries.extend((f"tambahan-{i + 1}", query) for i, query in enumerate(args.query or []))

    for name, query in queries:
        started = time.perf_counter()
        query_vectors = model.encode_query([query])
        scores = model.similarity(query_vectors, document_vectors)[0].tolist()
        ranked = sorted(enumerate(scores), key=lambda pair: pair[1], reverse=True)
        elapsed = time.perf_counter() - started

        print("\n" + "=" * 88)
        print(f"[{name}] {query}")
        print(f"Waktu kueri: {elapsed:.3f} detik")
        for rank, (index, score) in enumerate(ranked[: args.limit], start=1):
            conversation = conversations[index]
            print(
                f"  {rank}. skor={score:.4f} | tema={conversation.get('theme', '?')} "
                f"| id={conversation.get('id', '?')} | {conversation.get('title', '(tanpa judul)')}"
            )
            for turn in conversation.get("turns", []):
                print(f"     {turn.get('speaker', '?')}: {turn.get('text', '')}")


if __name__ == "__main__":
    main()
