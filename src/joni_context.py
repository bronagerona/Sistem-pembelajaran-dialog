"""Lapisan penghubung pencarian konteks untuk runtime Joni.

Modul ini menyiapkan konteks dari memori dialog. Modul ini tidak menyusun
atau memilih balasan untuk pengguna.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from src.theme_search import ThemeSearch


class JoniContextProvider:
    """Menggabungkan hasil pencarian percakapan dan pasangan lama sebagai konteks."""

    def __init__(
        self,
        memory_path: str | Path = "data/pengetahuan_dialog.json",
        search_engine: ThemeSearch | None = None,
    ) -> None:
        self.search_engine = search_engine or ThemeSearch(memory_path)

    def get_context(
        self,
        message: str,
        conversation_limit: int = 5,
        pair_limit: int = 5,
    ) -> dict[str, Any]:
        """Kembalikan konteks relevan; tidak pernah mengembalikan field jawaban."""
        if not isinstance(message, str):
            raise TypeError("Pesan Joni harus berupa teks.")

        if not message.strip():
            return {
                "message": message,
                "detected_themes": [],
                "conversation_contexts": [],
                "pair_contexts": [],
                "usage": "konteks_pengetahuan_bukan_jawaban",
            }

        return {
            "message": message,
            "detected_themes": self.search_engine.detect_themes(message),
            "conversation_contexts": self.search_engine.search(
                message, limit=conversation_limit
            ),
            "pair_contexts": self.search_engine.search_pair_contexts(
                message, limit=pair_limit
            ),
            "usage": "konteks_pengetahuan_bukan_jawaban",
        }
