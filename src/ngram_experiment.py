"""Eksperimen kecil n-gram untuk mengukur kelanjutan teks dari korpus Joni.

Modul ini bukan mesin dialog dan tidak memilih jawaban dari korpus.
Ia hanya menguji apakah dua kata terakhir sebuah pesan cukup untuk
memperkirakan kata-kata berikutnya berdasarkan pola korpus.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

from scripts.korpus_inti import parse_core

TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
END = "<akhir>"


class NgramExperiment:
    """Model kelanjutan kata berbasis bigram konteks dua kata."""

    def __init__(self, order: int = 3) -> None:
        if order != 3:
            raise ValueError("Eksperimen awal hanya mendukung trigram (order=3).")
        self.order = order
        self.transitions: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
        self.token_count = 0

    @staticmethod
    def tokenize(text: str) -> list[str]:
        return [token.casefold() for token in TOKEN_RE.findall(text)]

    def fit(self, utterances: Iterable[str]) -> "NgramExperiment":
        self.transitions.clear()
        self.token_count = 0
        for utterance in utterances:
            tokens = self.tokenize(utterance)
            if len(tokens) < 3:
                continue
            self.token_count += len(tokens)
            padded = ["<awal>", "<awal>", *tokens, END]
            for index in range(2, len(padded)):
                context = (padded[index - 2], padded[index - 1])
                self.transitions[context][padded[index]] += 1
        return self

    @classmethod
    def from_core(cls, path: str | Path) -> "NgramExperiment":
        pairs, conversations = parse_core(Path(path))
        utterances: list[str] = []
        for pair in pairs:
            utterances.extend((pair["instruction"], pair["response"]))
        for conversation in conversations:
            utterances.extend(turn["text"] for turn in conversation["turns"])
        return cls().fit(utterances)

    def generate_continuation(self, prompt: str, max_tokens: int = 12) -> str:
        """Lanjutkan ekor teks hanya bila pola trigram ditemukan di korpus."""
        if max_tokens < 1:
            raise ValueError("max_tokens harus lebih besar dari nol.")
        tokens = self.tokenize(prompt)
        if len(tokens) < 2:
            return ""
        context = (tokens[-2], tokens[-1])
        generated: list[str] = []
        for _ in range(max_tokens):
            choices = self.transitions.get(context)
            if not choices:
                break
            next_token = sorted(choices.items(), key=lambda item: (-item[1], item[0]))[0][0]
            if next_token == END:
                break
            generated.append(next_token)
            context = (context[1], next_token)
        return " ".join(generated)

    def context_coverage(self, prompts: Iterable[str]) -> dict[str, int]:
        total = matched = 0
        for prompt in prompts:
            tokens = self.tokenize(prompt)
            if len(tokens) < 2:
                continue
            total += 1
            if (tokens[-2], tokens[-1]) in self.transitions:
                matched += 1
        return {"tested": total, "matched": matched, "unmatched": total - matched}
