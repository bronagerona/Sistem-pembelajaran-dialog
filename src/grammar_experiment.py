"""Eksperimen realisasi kalimat Indonesia dari kerangka makna terstruktur.

Modul ini menguji urutan unsur kalimat; bukan mesin dialog, parser,
atau pengambil jawaban dari korpus.
"""
from __future__ import annotations

from dataclasses import dataclass, field


ALLOWED_ASPECTS = {"", "sudah", "sedang", "akan", "belum"}


@dataclass(frozen=True)
class ClauseFrame:
    """Kerangka proposisi yang sudah disediakan oleh pemanggil."""

    subject: str
    predicate: str
    object: str = ""
    adjuncts: tuple[str, ...] = field(default_factory=tuple)
    aspect: str = ""
    modal: str = ""
    negated: bool = False


def _clean_phrase(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} harus berupa teks.")
    cleaned = " ".join(value.split())
    if not cleaned:
        if field_name == "object":
            return ""
        raise ValueError(f"{field_name} tidak boleh kosong.")
    return cleaned


def realize_clause(frame: ClauseFrame) -> str:
    """Susun kerangka S-(aspek)-(negasi)-(modal)-P-O-K menjadi kalimat.

    Fungsi ini hanya merealisasikan unsur yang sudah diketahui.
    Ia tidak menebak maksud pesan, memilih kosakata, atau membuat dialog.
    """
    if not isinstance(frame, ClauseFrame):
        raise TypeError("frame harus berupa ClauseFrame.")

    if frame.aspect not in ALLOWED_ASPECTS:
        raise ValueError("aspek tidak didukung.")

    parts = [_clean_phrase(frame.subject, "subject")]

    if frame.aspect:
        parts.append(frame.aspect)

    if frame.negated:
        parts.append("tidak")

    if frame.modal:
        parts.append(_clean_phrase(frame.modal, "modal"))

    parts.append(_clean_phrase(frame.predicate, "predicate"))

    if frame.object:
        parts.append(_clean_phrase(frame.object, "object"))

    for adjunct in frame.adjuncts:
        parts.append(_clean_phrase(adjunct, "adjunct"))

    sentence = " ".join(parts)
    return sentence[0].upper() + sentence[1:] + "."
