"""Neural Mini eksperimental: embedding kata dari skip-gram negative sampling.

Implementasi Python standar, kecil, dan dilatih hanya saat indeks korpus dibangun.
Komponen ini menghasilkan skor kemiripan konteks; bukan generator jawaban.
"""
from __future__ import annotations

import math
import random
import re
from collections import Counter

_TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
_STOPWORDS = {
    "aku", "saya", "kamu", "kau", "anda", "dia", "kami", "kita", "mereka",
    "yang", "dan", "atau", "di", "ke", "dari", "pada", "untuk", "dengan",
    "ini", "itu", "ada", "adalah", "jadi", "karena", "agar", "supaya",
    "apa", "apakah", "bagaimana", "kenapa", "mengapa", "siapa", "kapan",
    "dimana", "mana", "berapa", "tolong", "dong", "deh", "sih", "ya",
    "sudah", "telah", "akan", "sedang", "jangan", "tanpa", "lagi", "mau",
    "ingin", "bisa", "dapat", "harus", "perlu", "lebih", "sangat", "cukup",
    "paling", "saja", "juga", "pun", "nih", "kok", "saat", "ketika",
    "waktu", "sejak", "setelah", "sebelum", "kalau", "jika", "meski",
    "walau", "tetapi", "tapi", "namun", "serta", "antar",
}


def tokenize(text: str) -> list[str]:
    """Tokenisasi sederhana yang konsisten saat pelatihan dan pencarian."""
    return [
        token for token in _TOKEN_RE.findall(text.casefold())
        if len(token) > 1 and token not in _STOPWORDS
    ]


def train_neural_mini(
    texts: list[str],
    *,
    dimension: int = 24,
    window: int = 3,
    epochs: int = 3,
    negatives: int = 2,
    max_vocab: int = 5000,
    max_pairs: int = 50000,
    seed: int = 17,
) -> dict:
    """Latih embedding skip-gram mini dengan negative sampling secara deterministik."""
    sequences = [tokenize(text) for text in texts]
    counts = Counter(token for sequence in sequences for token in sequence)
    vocabulary = [
        token for token, count in sorted(
            counts.items(), key=lambda item: (-item[1], item[0])
        ) if count >= 1
    ][:max_vocab]
    if len(vocabulary) < 2:
        return {
            "format": "joni-neural-mini", "version": 1,
            "dimension": dimension, "embeddings": {},
            "word_counts": {word: counts[word] for word in vocabulary},
            "stats": {"vocabulary_size": len(vocabulary), "training_pairs": 0},
        }

    word_to_id = {word: index for index, word in enumerate(vocabulary)}
    pairs = []
    for sequence in sequences:
        ids = [word_to_id[token] for token in sequence if token in word_to_id]
        for center, word_id in enumerate(ids):
            start = max(0, center - window)
            end = min(len(ids), center + window + 1)
            for context in range(start, end):
                if context != center:
                    pairs.append((word_id, ids[context]))
    rng = random.Random(seed)
    rng.shuffle(pairs)
    pairs = pairs[:max_pairs]

    size = len(vocabulary)
    scale = 0.5 / max(1, dimension)
    input_vectors = [
        [rng.uniform(-scale, scale) for _ in range(dimension)]
        for _ in range(size)
    ]
    output_vectors = [[0.0] * dimension for _ in range(size)]
    # Ambil sampel negatif dari seluruh kosakata, bukan hanya kata teratas.
    negative_pool = rng.choices(
        range(size), weights=[counts[word] ** 0.75 for word in vocabulary],
        k=max(1000, min(100000, max_pairs)),
    )

    def update(center_id: int, target_id: int, label: float, rate: float) -> None:
        source = input_vectors[center_id]
        target = output_vectors[target_id]
        dot = sum(a * b for a, b in zip(source, target))
        if dot >= 0:
            probability = 1.0 / (1.0 + math.exp(-min(dot, 15.0)))
        else:
            exp_dot = math.exp(max(dot, -15.0))
            probability = exp_dot / (1.0 + exp_dot)
        gradient = (label - probability) * rate
        old_source = source[:]
        for index in range(dimension):
            source[index] += gradient * target[index]
            target[index] += gradient * old_source[index]

    for epoch in range(max(1, epochs)):
        rate = 0.025 * (1.0 - 0.5 * epoch / max(1, epochs))
        for center_id, context_id in pairs:
            update(center_id, context_id, 1.0, rate)
            for _ in range(max(1, negatives)):
                negative_id = rng.choice(negative_pool)
                if negative_id != context_id and negative_id != center_id:
                    update(center_id, negative_id, 0.0, rate)

    embeddings = {
        word: [round(value, 7) for value in input_vectors[index]]
        for index, word in enumerate(vocabulary)
    }
    return {
        "format": "joni-neural-mini",
        "version": 1,
        "dimension": dimension,
        "embeddings": embeddings,
        "word_counts": {word: counts[word] for word in vocabulary},
        "stats": {
            "vocabulary_size": len(vocabulary),
            "training_pairs": len(pairs),
            "epochs": max(1, epochs),
            "dimension": dimension,
        },
    }


class NeuralMini:
    """Pemeringkat kemiripan berbasis embedding; tidak menghasilkan teks jawaban."""

    def __init__(self, model: dict | None):
        model = model or {}
        self.embeddings = (
            model.get("embeddings", {})
            if model.get("format") == "joni-neural-mini" and model.get("version") == 1
            else {}
        )
        self.dimension = int(model.get("dimension", 0) or 0)
        self.word_counts = model.get("word_counts", {})

    def vector(self, text: str) -> list[float]:
        tokens = [token for token in tokenize(text) if token in self.embeddings]
        if not tokens or not self.dimension:
            return []
        weights = [
            1.0 / math.sqrt(max(1, self.word_counts.get(token, 1)))
            for token in tokens
        ]
        total_weight = sum(weights)
        result = [
            sum(self.embeddings[token][index] * weight for token, weight in zip(tokens, weights))
            / total_weight
            for index in range(self.dimension)
        ]
        norm = math.sqrt(sum(value * value for value in result))
        return [value / norm for value in result] if norm else []

    def similarity(self, first: str, second: str) -> float:
        left = self.vector(first)
        right = self.vector(second)
        if not left or not right:
            return 0.0
        return max(0.0, sum(a * b for a, b in zip(left, right)))
