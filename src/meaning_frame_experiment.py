"""Eksperimen penguraian dangkal kalimat pernyataan bahasa Indonesia.

Parser ini hanya mengenali pola terbatas dengan subjek di awal kalimat.
Ia bukan parser umum, tidak menebak kelas kata, dan tidak menghasilkan jawaban.
"""
from __future__ import annotations

from dataclasses import dataclass
import re


ASPECTS = {"sudah", "sedang", "akan", "belum"}
NEGATIONS = {"tidak", "tak", "nggak", "enggak", "gak"}
MODALS = {"bisa", "dapat", "ingin", "mau", "harus", "boleh", "perlu"}
NON_PREDICATE_STARTS = {
    "dan", "atau", "tetapi", "karena", "kalau", "bahwa",
    "yang", "di", "ke", "dari", "untuk", "dengan",
}
WORD_PATTERN = re.compile(r"[^\W\d_]+", re.UNICODE)


@dataclass(frozen=True)
class MeaningFrame:
    """Hasil penguraian pola sederhana, bukan makna yang dijamin benar."""

    subject: str
    predicate: str
    complement: str = ""
    aspect: str = ""
    modal: str = ""
    negated: bool = False
    source_text: str = ""


def parse_simple_statement(text: str) -> MeaningFrame | None:
    """Urai pernyataan berpola subjek-awal menjadi kerangka dangkal.

    Urutan yang didukung setelah satu token subjek:
    aspek, negasi, dan modal (dalam urutan yang fleksibel), lalu satu
    kepala predikat dan sisa kata sebagai pelengkap.

    Pertanyaan, input terlalu pendek, penanda berulang, dan pola yang
    jelas tidak cocok ditolak dengan None. Hasil tetap heuristik:
    fungsi ini tidak mengetahui apakah token pertama benar-benar subjek
    atau apakah kepala predikat benar-benar verba.
    """
    if not isinstance(text, str):
        raise TypeError("text harus berupa teks.")

    stripped = text.strip()
    if not stripped or "?" in stripped or "？" in stripped:
        return None

    words = WORD_PATTERN.findall(stripped)
    if len(words) < 2:
        return None

    subject = words[0]
    index = 1
    aspect = ""
    modal = ""
    negated = False

    # Penanda gramatikal hanya dikenali tepat setelah token pertama.
    while index < len(words):
        marker = words[index].casefold()

        if marker in ASPECTS:
            if aspect:
                return None
            aspect = marker
        elif marker in NEGATIONS:
            if negated:
                return None
            negated = True
        elif marker in MODALS:
            if modal:
                return None
            modal = marker
        else:
            break

        index += 1

    if index >= len(words):
        return None

    predicate = words[index]
    if predicate.casefold() in NON_PREDICATE_STARTS:
        return None

    complement = " ".join(words[index + 1:])

    return MeaningFrame(
        subject=subject,
        predicate=predicate,
        complement=complement,
        aspect=aspect,
        modal=modal,
        negated=negated,
        source_text=stripped,
    )
