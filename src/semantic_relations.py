"""Belajar asosiasi kata dari kemunculan bersama dalam percakapan.

Eksperimen ini hanya membangun hubungan kata dari korpus Joni. Belum dipakai
untuk mengubah hasil ThemeSearch; hasil asosiasi harus dievaluasi lebih dulu.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from itertools import combinations

from src.theme_search import _STOPWORDS, _root_tokens


class SemanticRelations:
    """Mempelajari kata-kata yang muncul dalam konteks percakapan serupa."""

    def __init__(self, conversations):
        self.document_count = 0
        self.document_frequency = Counter()
        self.cooccurrence = defaultdict(Counter)
        self.vectors = {}
        self._fit(conversations)

    @staticmethod
    def _tokens(conversation):
        content = " ".join(
            [conversation.get("title", "")] +
            [turn.get("text", "") for turn in conversation.get("turns", [])]
        )
        return {
            token for token in _root_tokens(content)
            if len(token) >= 3 and token not in _STOPWORDS
        }

    def _fit(self, conversations):
        documents = [self._tokens(item) for item in conversations]
        self.document_count = len(documents)
        for tokens in documents:
            self.document_frequency.update(tokens)
            for left, right in combinations(sorted(tokens), 2):
                self.cooccurrence[left][right] += 1
                self.cooccurrence[right][left] += 1

        # Bobot positive PMI mengurangi pengaruh kata yang sering muncul
        # bersama hampir semua kata hanya karena sangat umum.
        for word, contexts in self.cooccurrence.items():
            vector = {}
            word_df = self.document_frequency[word]
            for context, count in contexts.items():
                context_df = self.document_frequency[context]
                # IDF halus tetap memberi bobot pada konteks yang muncul
                # di semua dokumen kecil, tanpa menganggapnya sangat khas.
                idf = math.log(
                    (self.document_count + 1)
                    / (context_df + 0.5)
                )
                weight = count * idf
                if weight > 0:
                    vector[context] = weight
            if vector:
                self.vectors[word] = vector

    def similar_terms(self, term, limit=8, min_similarity=0.05):
        """Kembalikan kata dengan pola konteks paling mirip dengan term."""
        word = next(iter(_root_tokens(term)), "")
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
                })
        results.sort(key=lambda item: item["similarity"], reverse=True)
        return results[:max(1, int(limit))]
