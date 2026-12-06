"""Asosiasi kata berdasarkan konteks lokal dalam percakapan Joni.

Modul ini mempelajari kata-kata yang muncul pada lingkungan ujaran serupa.
Hasilnya adalah petunjuk asosiasi, bukan klaim sinonim atau pemahaman makna.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from src.theme_search import _STOPWORDS

_WORDS = re.compile(r"[\w]+", re.UNICODE)
_EXTRA_STOPWORDS = {
    "gue", "gua", "lo", "lu", "nih", "sih", "dong", "kok", "deh",
    "aku", "saya", "kamu", "anda", "kami", "kita", "mereka", "dia",
    "iya", "ya", "oke", "baik", "oh", "nah", "jadi", "begitu",
}
_STOP = _STOPWORDS | _EXTRA_STOPWORDS


class SemanticRelations:
    """Membangun vektor kata dari jendela konteks lokal dan giliran tetangga."""

    WINDOW = 4
    NEIGHBOR_WEIGHT = 0.35

    def __init__(self, conversations):
        self.document_count = 0
        self.word_context_counts = defaultdict(Counter)
        self.word_frequency = Counter()
        self.context_frequency = Counter()
        self.vectors = {}
        self._fit(conversations)

    @staticmethod
    def _tokens(text):
        return [
            word for word in _WORDS.findall(text.casefold())
            if len(word) >= 3 and word not in _STOP
        ]

    @classmethod
    def _fit_contexts(cls, conversation):
        turns = conversation.get("turns", [])
        utterances = [cls._tokens(turn.get("text", "")) for turn in turns]
        contexts = []
        for turn_index, tokens in enumerate(utterances):
            for position, word in enumerate(tokens):
                features = Counter()
                start = max(0, position - cls.WINDOW)
                end = min(len(tokens), position + cls.WINDOW + 1)
                for neighbor_pos in range(start, end):
                    if neighbor_pos == position:
                        continue
                    neighbor = tokens[neighbor_pos]
                    distance = abs(neighbor_pos - position)
                    features[neighbor] += 1.0 / distance

                # Giliran sebelum/sesudah memberi konteks dialog, tetapi
                # bobotnya lebih kecil daripada kata yang dekat dalam ujaran.
                for adjacent_index in (turn_index - 1, turn_index + 1):
                    if 0 <= adjacent_index < len(utterances):
                        for neighbor in set(utterances[adjacent_index]):
                            features[neighbor] += cls.NEIGHBOR_WEIGHT

                if features:
                    contexts.append((word, features))
        return contexts

    def _fit(self, conversations):
        observations = [
            observation
            for conversation in conversations
            for observation in self._fit_contexts(conversation)
        ]
        self.document_count = len(observations)
        total_mass = 0.0

        for word, features in observations:
            self.word_frequency[word] += 1
            for context, weight in features.items():
                self.word_context_counts[word][context] += weight
                self.context_frequency[context] += weight
                total_mass += weight

        if not total_mass:
            return

        # PPMI menonjolkan konteks yang lebih khas bagi sebuah kata daripada
        # sekadar kata yang sering muncul di hampir semua percakapan.
        for word, contexts in self.word_context_counts.items():
            word_mass = sum(contexts.values())
            vector = {}
            for context, count in contexts.items():
                context_mass = self.context_frequency[context]
                if not word_mass or not context_mass:
                    continue
                pmi = math.log(
                    (count * total_mass) / (word_mass * context_mass)
                )
                if pmi > 0:
                    vector[context] = pmi
            if vector:
                self.vectors[word] = vector

    def similar_terms(self, term, limit=8, min_similarity=0.05):
        """Kembalikan kata dengan distribusi konteks lokal paling mirip."""
        tokens = self._tokens(term)
        if not tokens:
            return []
        word = tokens[0]
        source = self.vectors.get(word)
        if not source:
            return []

        source_norm = math.sqrt(sum(value * value for value in source.values()))
        results = []
        for candidate, vector in self.vectors.items():
            if candidate == word:
                continue
            shared = source.keys() & vector.keys()
            if not shared:
                continue
            candidate_norm = math.sqrt(sum(value * value for value in vector.values()))
            if not candidate_norm:
                continue
            dot = sum(source[key] * vector[key] for key in shared)
            similarity = dot / (source_norm * candidate_norm)
            if similarity >= min_similarity:
                results.append({
                    "term": candidate,
                    "similarity": round(similarity, 6),
                    "shared_contexts": sorted(shared),
                    "shared_context_count": len(shared),
                })
        results.sort(
            key=lambda item: (
                item["similarity"],
                item["shared_context_count"],
                item["term"],
            ),
            reverse=True,
        )
        return results[:max(1, int(limit))]
