"""Real-time quote endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from quantray.api.deps import AppState, get_state
from quantray.models import MarketQuoteResponse
from quantray.utils.market_hours import us_market_session

router = APIRouter(tags=["quotes"])


@router.get("/quote", response_model=MarketQuoteResponse)
def get_quote(
    symbol: str = Query(..., min_length=1),
    state: AppState = Depends(get_state),
) -> MarketQuoteResponse:
    sync = getattr(state, "data_sync", None)
    if sync is None:
        raise HTTPException(status_code=503, detail="Data sync service not initialized")

    sym = symbol.upper()
    quote = sync.get_quote(sym)

    if quote is None:
        end = datetime.now(timezone.utc).replace(tzinfo=None)
        start = end - timedelta(days=30)
        sync.sync_bars(sym, "1d", start, end)
        quote = sync.get_quote(sym)

    if quote is None:
        raise HTTPException(status_code=404, detail=f"No quote available for {sym}")

    return MarketQuoteResponse(
        symbol=quote.symbol,
        last=quote.last,
        bid=quote.bid,
        ask=quote.ask,
        volume=quote.volume,
        timestamp=quote.timestamp,
        source=quote.source,
        market_session=us_market_session(),
    )
