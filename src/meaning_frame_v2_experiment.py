"""Eksperimen penguraian pernyataan Indonesia dengan subjek frasa sederhana.

Parser ini sengaja konservatif. Ia mengenali penanda yang terbatas dan
menolak pola yang tidak dapat dipisahkan dengan cukup aman. Bukan parser
bahasa umum dan bukan mesin dialog.
"""
from __future__ import annotations

from dataclasses import dataclass
import re


ASPECTS = {"sudah", "sedang", "lagi", "akan", "belum"}
NEGATIONS = {"tidak", "tak", "nggak", "enggak", "gak"}
MODALS = {"bisa", "dapat", "ingin", "mau", "harus", "boleh", "perlu"}
IMPERATIVE_STARTS = {"jangan", "tolong", "silakan"}
QUESTION_WORDS = {
    "apa", "apakah", "siapa", "kapan", "dimana", "kemana", "kenapa",
    "mengapa", "bagaimana", "berapa",
}
CASUAL_ONLY_STARTS = {
    "makasih", "terima", "wah", "aduh", "hehe", "wkwk",
}
# Tanpa penanda, batas subjek hanya diterima untuk pronomina yang eksplisit.
PRONOUN_SUBJECTS = {
    "aku", "saya", "gue", "gua", "kamu", "engkau", "anda",
    "dia", "ia", "beliau", "kami", "kita", "mereka", "kalian", "lo",
}
LEADING_TIME = {
    ("besok",), ("kemarin",), ("tadi",), ("nanti",), ("sekarang",),
    ("barusan",), ("hari", "ini"), ("malam", "ini"),
    ("pagi", "ini"), ("siang", "ini"), ("minggu", "depan"),
}
NON_PREDICATE_STARTS = {
    "dan", "atau", "tetapi", "karena", "kalau", "bahwa",
    "yang", "di", "ke", "dari", "untuk", "dengan",
}
WORD_PATTERN = re.compile(r"[^\W\d_]+", re.UNICODE)


@dataclass(frozen=True)
class MeaningFrame:
    """Kerangka makna dangkal; semua bidang tetap bersifat heuristik."""

    subject: str
    predicate: str
    complement: str = ""
    aspect: str = ""
    modal: str = ""
    negated: bool = False
    time_context: str = ""
    source_text: str = ""


def _strip_leading_time(words: list[str]) -> tuple[list[str], str]:
    folded = [word.casefold() for word in words]
    for phrase in sorted(LEADING_TIME, key=len, reverse=True):
        if tuple(folded[:len(phrase)]) == phrase and len(words) > len(phrase):
            return words[len(phrase):], " ".join(words[:len(phrase)])
    return words, ""


def parse_statement(text: str) -> MeaningFrame | None:
    """Urai pola pernyataan terbatas; kembalikan None jika batas unsur kabur.

    Subjek multi-kata diterima jika diikuti penanda aspek, negasi, atau
    modal yang dikenali. Tanpa penanda, hanya pronomina eksplisit yang
    diterima sebagai subjek; subjek nomina ditolak karena batasnya ambigu.
    """
    if not isinstance(text, str):
        raise TypeError("text harus berupa teks.")

    stripped = text.strip()
    if not stripped or "?" in stripped or "？" in stripped:
        return None

    words = WORD_PATTERN.findall(stripped)
    if len(words) < 2:
        return None
    folded_words = [word.casefold() for word in words]
    # Pertanyaan tanpa tanda tanya tetap ditolak dari parser pernyataan.
    if any(word in QUESTION_WORDS for word in folded_words):
        return None
    if folded_words[0] in ASPECTS or folded_words[0] in CASUAL_ONLY_STARTS:
        return None
    if folded_words[0] in IMPERATIVE_STARTS:
        return None

    words, time_context = _strip_leading_time(words)
    if len(words) < 2 or words[0].casefold() in IMPERATIVE_STARTS:
        return None

    marker_index = None
    for i, word in enumerate(words[1:], start=1):
        folded = word.casefold()
        if folded in ASPECTS or folded in NEGATIONS or folded in MODALS:
            marker_index = i
            break

    aspect = ""
    modal = ""
    negated = False

    if marker_index is None:
        if words[0].casefold() not in PRONOUN_SUBJECTS:
            return None
        subject = words[0]
        predicate_index = 1
    else:
        subject_words = words[:marker_index]
        if not subject_words:
            return None
        subject = " ".join(subject_words)
        predicate_index = marker_index

        seen = set()
        while predicate_index < len(words):
            marker = words[predicate_index].casefold()
            if marker in ASPECTS:
                kind = "aspect"
                if aspect:
                    return None
                aspect = marker
            elif marker in NEGATIONS:
                kind = "negation"
                if negated:
                    return None
                negated = True
            elif marker in MODALS:
                kind = "modal"
                if modal:
                    return None
                modal = marker
            else:
                break
            if kind in seen:
                return None
            seen.add(kind)
            predicate_index += 1

    if predicate_index >= len(words):
        return None

    predicate = words[predicate_index]
    if predicate.casefold() in NON_PREDICATE_STARTS or predicate.casefold() in IMPERATIVE_STARTS:
        return None

    complement = " ".join(words[predicate_index + 1:])
    return MeaningFrame(
        subject=subject,
        predicate=predicate,
        complement=complement,
        aspect=aspect,
        modal=modal,
        negated=negated,
        time_context=time_context,
        source_text=stripped,
    )
