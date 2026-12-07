"""Asosiasi kata berbasis bukti lokal dari percakapan Joni.

Modul ini membedakan dua jenis bukti:
1. kemunculan berdekatan dalam ujaran yang sama;
2. kemiripan distribusi konteks kata.

Keduanya adalah petunjuk asosiasi, bukan klaim sinonim atau pemahaman makna.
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
    "tapi", "karena", "sudah", "masih", "saja", "juga", "memang",
    "tetap", "sekali", "sangat", "terlalu", "seperti", "tentang",
}
_STOP = _STOPWORDS | _EXTRA_STOPWORDS


class SemanticRelations:
    """Membangun asosiasi dengan jejak bukti yang dapat diperiksa."""

    WINDOW = 3
    NEIGHBOR_WEIGHT = 0.10
    MAX_EVIDENCE_PER_PAIR = 3

    def __init__(self, conversations):
        self.document_count = 0
        self.utterance_count = 0
        self.word_context_counts = defaultdict(Counter)
        self.word_frequency = Counter()
        self.utterance_frequency = Counter()
        self.context_frequency = Counter()
        self.pair_utterance_counts = Counter()
        self.pair_conversation_counts = Counter()
        self.pair_evidence = defaultdict(list)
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
        """Kumpulkan konteks lokal; giliran tetangga hanya fitur berbobot kecil."""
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

                for adjacent_index, direction in (
                    (turn_index - 1, "prev:"),
                    (turn_index + 1, "next:"),
                ):
                    if 0 <= adjacent_index < len(utterances):
                        for neighbor in set(utterances[adjacent_index]):
                            # Arah giliran dipisah agar dua kata di sisi
                            # berbeda tidak tampak mirip hanya karena berbagi
                            # satu giliran yang berada di tengah.
                            features[direction + neighbor] += cls.NEIGHBOR_WEIGHT

                if features:
                    contexts.append((word, features))
        return contexts

    @staticmethod
    def _pair_key(left, right):
        return tuple(sorted((left, right)))

    def _record_direct_evidence(self, conversations):
        for conversation in conversations:
            title = conversation.get("title", "")
            seen_pairs_in_conversation = set()
            for turn_index, turn in enumerate(conversation.get("turns", [])):
                tokens = self._tokens(turn.get("text", ""))
                if not tokens:
                    continue
                self.utterance_count += 1
                unique_terms = set(tokens)
                self.utterance_frequency.update(unique_terms)

                pairs_in_utterance = set()
                for position, left in enumerate(tokens):
                    stop = min(len(tokens), position + self.WINDOW + 1)
                    for right in tokens[position + 1:stop]:
                        if left != right:
                            pairs_in_utterance.add(self._pair_key(left, right))

                for pair in pairs_in_utterance:
                    self.pair_utterance_counts[pair] += 1
                    seen_pairs_in_conversation.add(pair)
                    if len(self.pair_evidence[pair]) < self.MAX_EVIDENCE_PER_PAIR:
                        self.pair_evidence[pair].append({
                            "title": title,
                            "speaker": turn.get("speaker", ""),
                            "turn_index": turn_index,
                            "text": turn.get("text", "")[:280],
                        })

            for pair in seen_pairs_in_conversation:
                self.pair_conversation_counts[pair] += 1

    def _fit(self, conversations):
        conversations = list(conversations)
        self._record_direct_evidence(conversations)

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

        context_word_frequency = Counter()
        for contexts in self.word_context_counts.values():
            context_word_frequency.update(contexts.keys())

        vocabulary_size = max(1, len(self.word_context_counts))
        for word, contexts in self.word_context_counts.items():
            word_mass = sum(contexts.values())
            vector = {}
            for context, count in contexts.items():
                context_mass = self.context_frequency[context]
                if not word_mass or not context_mass:
                    continue
                pmi = math.log((count * total_mass) / (word_mass * context_mass))
                if pmi > 0:
                    vector[context] = pmi
                else:
                    # Pada korpus kecil, PPMI murni dapat menghapus seluruh
                    # fitur yang sebenarnya dibagi dua kata. Pertahankan
                    # jejak lemah berbobot IDF, agar konteks bersama tidak
                    # hilang total; kata konteks yang tersebar luas tetap
                    # mendapat bobot lebih kecil.
                    document_frequency = context_word_frequency[context]
                    inverse_frequency = math.log(
                        (vocabulary_size + 1) / (document_frequency + 1)
                    ) + 1.0
                    vector[context] = (
                        0.05 * math.log1p(count) * inverse_frequency
                    )
            if vector:
                self.vectors[word] = vector

    def _weighted_context_overlap(self, left, right):
        """Ukur proporsi bobot fitur konteks yang benar-benar bertumpang tindih."""
        source = self.vectors.get(left)
        candidate = self.vectors.get(right)
        if not source or not candidate:
            return 0.0
        union = source.keys() | candidate.keys()
        shared_mass = sum(
            min(source.get(context, 0.0), candidate.get(context, 0.0))
            for context in union
        )
        union_mass = sum(
            max(source.get(context, 0.0), candidate.get(context, 0.0))
            for context in union
        )
        return shared_mass / union_mass if union_mass else 0.0

    def _context_similarity(self, left, right):
        """Gabungkan arah kesamaan vektor dan proporsi bobot konteks bersama."""
        source = self.vectors.get(left)
        candidate = self.vectors.get(right)
        if not source or not candidate:
            return 0.0
        shared = source.keys() & candidate.keys()
        if not shared:
            return 0.0
        source_norm = math.sqrt(sum(value * value for value in source.values()))
        candidate_norm = math.sqrt(sum(value * value for value in candidate.values()))
        if not source_norm or not candidate_norm:
            return 0.0
        dot = sum(source[key] * candidate[key] for key in shared)
        cosine = dot / (source_norm * candidate_norm)
        overlap = self._weighted_context_overlap(left, right)
        # Cosine menangkap keselarasan bobot; overlap menangkap proporsi
        # konteks bersama agar fitur yang sama tidak tenggelam oleh fitur unik.
        return (cosine + overlap) / 2.0

    def _direct_association(self, left, right):
        pair = self._pair_key(left, right)
        support = self.pair_utterance_counts[pair]
        if not support or not self.utterance_count:
            return 0.0
        left_frequency = self.utterance_frequency[left]
        right_frequency = self.utterance_frequency[right]
        if not left_frequency or not right_frequency:
            return 0.0

        pair_probability = support / self.utterance_count
        pmi = math.log(
            (support * self.utterance_count)
            / (left_frequency * right_frequency)
        )
        npmi = (
            max(0.0, min(1.0, pmi / -math.log(pair_probability)))
            if pmi > 0 and pair_probability < 1 else 0.0
        )
        # Jaccard menangkap konsistensi pasangan walau kata-katanya umum.
        jaccard = support / (left_frequency + right_frequency - support)
        # Dukungan berulang diberi kepercayaan lebih tinggi daripada satu contoh.
        confidence = min(1.0, math.log1p(support) / math.log1p(4))
        return (0.65 * jaccard + 0.35 * npmi) * confidence

    def similar_terms(self, term, limit=8, min_similarity=0.05):
        """Kembalikan asosiasi dengan skor dan contoh bukti yang dapat diperiksa.

        direct_association: dua kata berdekatan dalam ujaran yang sama.
        context_similarity: distribusi konteks lokal kedua kata mirip.
        """
        tokens = self._tokens(term)
        if not tokens:
            return []
        word = tokens[0]
        if word not in self.word_frequency and word not in self.utterance_frequency:
            return []

        candidates = (
            (set(self.vectors) | {
                item for pair in self.pair_utterance_counts
                if word in pair for item in pair
            }) - {word}
        )
        results = []
        for candidate in candidates:
            direct = self._direct_association(word, candidate)
            context = self._context_similarity(word, candidate)
            score = 0.75 * direct + 0.25 * context if direct else context
            if score < min_similarity:
                continue

            pair = self._pair_key(word, candidate)
            shared_contexts = sorted(
                self.vectors.get(word, {}).keys()
                & self.vectors.get(candidate, {}).keys()
            )
            results.append({
                "term": candidate,
                "similarity": round(score, 6),
                "direct_association": round(direct, 6),
                "context_similarity": round(context, 6),
                "shared_contexts": shared_contexts,
                "shared_context_count": len(shared_contexts),
                "support_utterances": self.pair_utterance_counts[pair],
                "support_conversations": self.pair_conversation_counts[pair],
                "evidence": list(self.pair_evidence[pair]),
            })

        results.sort(
            key=lambda item: (
                item["similarity"],
                item["support_conversations"],
                item["support_utterances"],
                item["context_similarity"],
                item["term"],
            ),
            reverse=True,
        )
        return results[:max(1, int(limit))]
