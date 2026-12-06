"""Belajar asosiasi kata dari konteks percakapan Joni.

Model kecil ini mempelajari kemunculan bersama pada tingkat ujaran dan dialog.
Ia tidak menyatakan bahwa dua kata adalah sinonim; ia hanya mengusulkan kata
yang memiliki pola konteks serupa.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from itertools import combinations

from src.theme_search import _STOPWORDS

_WORDS = re.compile(r"[\\w]+", re.UNICODE)
_EXTRA_STOPWORDS = {
    "gue", "gua", "lo", "lu", "nih", "sih", "dong", "kok", "deh",
    "aku", "saya", "kamu", "anda", "kami", "kita", "mereka", "dia",
    "iya", "ya", "oke", "baik", "oh", "nah", "jadi", "begitu",
}
_STOP = _STOPWORDS | _EXTRA_STOPWORDS


class SemanticRelations:
    """Membangun vektor konteks kata dari korpus dialog."""

    def __init__(self, conversations):
        self.document_count = 0
        self.document_frequency = Counter()
        self.cooccurrence = defaultdict(Counter)
        self.vectors = {}
        self._fit(conversations)

    @staticmethod
    def _tokens(text):
        # Bentuk kata asli dipertahankan. Stemming ringan proyek sebelumnya
        # dapat mengubah kata Indonesia menjadi fragmen seperti "eliti".
        return {
            word for word in _WORDS.findall(text.casefold())
            if len(word) >= 3 and word not in _STOP
        }

    @classmethod
    def _contexts(cls, conversation):
        turns = conversation.get("turns", [])
        utterances = [
            cls._tokens(turn.get("text", ""))
            for turn in turns
            if turn.get("text", "").strip()
        ]
        utterances = [tokens for tokens in utterances if tokens]
        contexts = list(utterances)

        # Gabungkan dua ujaran berurutan agar kata dalam respons tetap
        # memiliki konteks percakapan, tanpa melebur seluruh dialog menjadi
        # satu kantong kata yang terlalu luas.
        for left, right in zip(utterances, utterances[1:]):
            combined = left | right
            if combined:
                contexts.append(combined)

        title_tokens = cls._tokens(conversation.get("title", ""))
        if title_tokens:
            contexts.append(title_tokens)
        return contexts

    def _fit(self, conversations):
        contexts = [
            context
            for conversation in conversations
            for context in self._contexts(conversation)
        ]
        self.document_count = len(contexts)

        for tokens in contexts:
            self.document_frequency.update(tokens)
            for left, right in combinations(sorted(tokens), 2):
                self.cooccurrence[left][right] += 1
                self.cooccurrence[right][left] += 1

        for word, neighbors in self.cooccurrence.items():
            vector = {}
            for neighbor, count in neighbors.items():
                frequency = self.document_frequency[neighbor]
                idf = math.log(
                    (self.document_count + 1) / (frequency + 0.5)
                )
                weight = count * idf
                if weight > 0:
                    vector[neighbor] = weight
            if vector:
                self.vectors[word] = vector

    def similar_terms(self, term, limit=8, min_similarity=0.05):
        """Usulkan kata dengan tetangga konteks yang mirip."""
        tokens = self._tokens(term)
        if not tokens:
            return []
        word = next(iter(tokens))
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
