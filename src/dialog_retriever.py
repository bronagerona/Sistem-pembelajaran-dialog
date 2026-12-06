"""Pencarian relevan atas pasangan dan percakapan dari memori dialog Joni."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from collections import Counter

from src.neural_mini import NeuralMini

_TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
_STOPWORDS = {
    "aku", "saya", "kamu", "kau", "anda", "dia", "kami", "kita", "mereka",
    "yang", "dan", "atau", "di", "ke", "dari", "pada", "untuk", "dengan",
    "ini", "itu", "ada", "adalah", "jadi", "karena", "agar", "supaya",
    "apa", "apakah", "bagaimana", "kenapa", "mengapa", "siapa", "kapan",
    "dimana", "mana", "berapa", "tolong", "dong", "deh", "sih", "ya",
    "sudah", "telah", "akan", "sedang", "jangan", "tanpa",
    "lagi", "mau", "ingin", "bisa", "dapat", "harus", "perlu", "lebih",
    "sangat", "cukup", "paling", "saja", "juga", "pun", "nih", "kok",
    "saat", "ketika", "waktu", "sejak", "setelah", "sebelum", "kalau", "jika",
    "meski", "walau", "tetapi", "tapi", "namun", "serta", "antar",
}
_PREFIXES = (
    ("meny", "s"), ("peny", "s"), ("meng", ""), ("peng", ""),
    ("men", ""), ("pen", ""), ("mem", ""), ("pem", ""),
    ("ber", ""), ("ter", ""), ("per", ""), ("di", ""), ("me", ""),
)


def _stem(token: str) -> str:
    """Stemming ringan dan konservatif untuk variasi imbuhan bahasa Indonesia."""
    # Kata yang kebetulan diawali imbuhan tidak boleh dipotong.
    exceptions = {
        "sekolah", "selalu", "semua", "seperti", "sedikit", "sebab",
        "terima", "terus", "terjadi", "terasa", "terlihat", "terkenal",
        "berita", "berat", "berani", "pernah", "pengalaman", "pengetahuan",
    }
    if token in exceptions:
        return token
    if token == "pekerjaan":
        return "kerja"
    word = token
    for suffix in ("kah", "lah", "tah", "pun"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            word = word[:-len(suffix)]
            break
    for suffix in ("nya", "ku", "mu"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            word = word[:-len(suffix)]
            break

    prefix_removed = False
    for prefix, replacement in _PREFIXES:
        if word.startswith(prefix) and len(word) - len(prefix) >= 4:
            word = replacement + word[len(prefix):]
            prefix_removed = True
            break

    if word.endswith("kan") and len(word) >= 7:
        word = word[:-3]
    elif word.endswith("an") and len(word) >= 6:
        word = word[:-2]
    elif not prefix_removed and word.endswith("i") and len(word) >= 6:
        word = word[:-1]
    return word


def _tokens(text: str) -> list[str]:
    result = []
    for token in _TOKEN_RE.findall(text.casefold()):
        if token in _STOPWORDS or len(token) < 2:
            continue
        stemmed = _stem(token)
        if stemmed and stemmed not in _STOPWORDS and len(stemmed) > 1:
            result.append(stemmed)
    return result


class DialogRetriever:
    """Pencarian BM25 ringan; hasilnya konteks, bukan jawaban otomatis."""

    def __init__(self, memory_path="data/pengetahuan_dialog.json"):
        data = json.loads(Path(memory_path).read_text(encoding="utf-8"))
        if data.get("format") != "joni-neural-memory" or data.get("version") != 1:
            raise ValueError("Format memori Neural Mini Joni tidak dikenal.")
        knowledge = data.get("knowledge", {})
        self.idf = knowledge["idf"]
        self.examples = knowledge["examples"]
        self.neural_mini = NeuralMini(data.get("model"))
        self.conversations = knowledge.get("conversations", [])
        self._example_docs = [
            (item, _tokens(item.get("instruction", "")))
            for item in self.examples
        ]
        self._idf = self._build_idf([tokens for _, tokens in self._example_docs])
        self._avg_example_length = self._average_length(
            [tokens for _, tokens in self._example_docs]
        )
        self._conversation_docs = []
        for item in self.conversations:
            turns = item.get("turns", [])
            content = " ".join(
                [item.get("title", "")] +
                [f"{turn.get('speaker', '')} {turn.get('text', '')}" for turn in turns]
            )
            self._conversation_docs.append((item, _tokens(content)))
        self._conversation_idf = self._build_idf(
            [tokens for _, tokens in self._conversation_docs]
        )
        self._avg_conversation_length = self._average_length(
            [tokens for _, tokens in self._conversation_docs]
        )

    @staticmethod
    def _average_length(documents: list[list[str]]) -> float:
        return (
            sum(len(document) for document in documents) / len(documents)
            if documents else 1.0
        )

    @staticmethod
    def _build_idf(documents: list[list[str]]) -> dict:
        total = len(documents)
        frequency = Counter(
            token for document in documents for token in set(document)
        )
        return {
            token: math.log(1 + (total - count + 0.5) / (count + 0.5))
            for token, count in frequency.items()
        }

    @staticmethod
    def _score(
        query_tokens: list[str], doc_tokens: list[str], idf: dict,
        total_docs: int, average_length: float,
    ) -> float:
        if not query_tokens or not doc_tokens:
            return 0.0
        query_terms = set(query_tokens)
        frequencies = Counter(doc_tokens)
        matched = query_terms.intersection(frequencies)
        # Hindari konteks yang hanya kebetulan berbagi satu kata.
        # Untuk pertanyaan multi-kata, minimal dua istilah isi harus cocok.
        if len(matched) < min(2, len(query_terms)):
            return 0.0

        total_docs = max(1, total_docs)
        avg_length = max(1.0, average_length)
        k1 = 1.5
        b = 0.75
        score = 0.0
        for term in matched:
            term_idf = idf.get(
                term, math.log(1 + (total_docs + 0.5) / 0.5)
            )
            tf = frequencies[term]
            denominator = tf + k1 * (1 - b + b * len(doc_tokens) / avg_length)
            score += term_idf * (tf * (k1 + 1)) / denominator

        # Skor dibatasi dan dikalikan cakupan agar satu kata umum tidak menang.
        normalized = score / (score + 4.0)
        coverage = len(matched) / len(query_terms)
        return min(1.0, normalized * (0.55 + 0.45 * coverage))

    def search(self, query: str, limit: int = 3) -> list[dict]:
        query_tokens = _tokens(query)
        if not query_tokens:
            return []
        scored = []
        for item, doc_tokens in self._example_docs:
            score = self._score(
                query_tokens, doc_tokens, self._idf,
                len(self._example_docs), self._avg_example_length,
            )
            if score <= 0:
                continue
            scored.append({
                "score": round(score, 6),
                "instruction": item["instruction"],
                "response": item["response"],
            })
        scored.sort(key=lambda row: row["score"], reverse=True)
        return scored[:max(1, int(limit))]

    def search_conversations(self, query: str, limit: int = 3) -> list[dict]:
        """Cari percakapan relevan dan kembalikan seluruh giliran secara utuh."""
        query_tokens = _tokens(query)
        if not query_tokens:
            return []
        scored = []
        for conversation, doc_tokens in self._conversation_docs:
            score = self._score(
                query_tokens, doc_tokens, self._conversation_idf,
                len(self._conversation_docs), self._avg_conversation_length,
            )
            if score <= 0:
                continue
            scored.append({
                "score": round(score, 6),
                "id": conversation.get("id"),
                "title": conversation.get("title"),
                "turns": conversation.get("turns", []),
            })
        scored.sort(key=lambda row: row["score"], reverse=True)
        return scored[:max(1, int(limit))]

    def search_semantic(self, query: str, corpus: str = "examples", limit: int = 3) -> list[dict]:
        """Cari berdasarkan embedding Neural Mini tanpa mengubah peringkat BM25."""
        if not self.neural_mini.embeddings:
            return []
        if corpus == "examples":
            documents = [
                {"instruction": item["instruction"], "response": item["response"]}
                for item in self.examples
            ]
            texts = [item["instruction"] for item in documents]
        elif corpus == "conversations":
            documents = [
                {"id": item.get("id"), "title": item.get("title"), "turns": item.get("turns", [])}
                for item in self.conversations
            ]
            texts = [
                [item.get("title", "")] + [
                    f"{turn.get('speaker', '')} {turn.get('text', '')}"
                    for turn in item.get("turns", [])
                ] + [
                    f"{item['turns'][index].get('text', '')} {item['turns'][index + 1].get('text', '')}"
                    for index in range(len(item.get("turns", [])) - 1)
                ]
                for item in documents
            ]
        else:
            raise ValueError("corpus harus bernilai 'examples' atau 'conversations'.")

        scored = []
        for item, document_text in zip(documents, texts):
            if isinstance(document_text, list):
                score = max(
                    (self.neural_mini.similarity(query, segment) for segment in document_text),
                    default=0.0,
                )
            else:
                score = self.neural_mini.similarity(query, document_text)
            if score > 0:
                scored.append({"score": round(score, 6), **item})
        scored.sort(key=lambda row: row["score"], reverse=True)
        return scored[:max(1, int(limit))]

    def context_for(self, query: str, minimum_score: float = 0.12) -> dict:
        """Siapkan contoh dan transkrip relevan untuk membantu generator bahasa."""
        examples = [
            item for item in self.search(query, limit=2)
            if item["score"] >= minimum_score
        ]
        conversations = [
            item for item in self.search_conversations(query, limit=1)
            if item["score"] >= minimum_score
        ]
        semantic_examples = [
            item for item in self.search_semantic(query, "examples", limit=2)
            if item["score"] >= minimum_score
        ]
        semantic_conversations = [
            item for item in self.search_semantic(query, "conversations", limit=1)
            if item["score"] >= minimum_score
        ]
        return {
            "examples": examples,
            "conversations": conversations,
            "semantic_examples": semantic_examples,
            "semantic_conversations": semantic_conversations,
        }
