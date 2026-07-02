"""Instrument metadata enrichment (stub for future external APIs)."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class InstrumentEnricher:
    """Enriches instrument metadata; Phase B will connect East Money / similar APIs."""

    def enrich_name_zh(self, symbol: str, name_en: str = "") -> str | None:
        """Return Chinese name if available from external source, else None."""
        _ = (symbol, name_en)
        logger.debug("InstrumentEnricher stub: no external provider configured for %s", symbol)
        return None

    def enrich(self, symbol: str, *, name_en: str = "") -> dict[str, str]:
        name_zh = self.enrich_name_zh(symbol, name_en)
        result: dict[str, str] = {}
        if name_zh:
            result["name_zh"] = name_zh
        return result
