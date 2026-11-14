
"""
ForexGen Parameter-Driven Live API
===================================

FastAPI + ForexGen

Run:
    python live_api.py

Examples:
    GET /api/markets

    GET /api/config

    GET /api/history?market=EURUSD&timeframe=M5&seed=42

    GET /api/live?market=GBPUSD&timeframe=M1&seed=100

    GET /api/status
"""

from __future__ import annotations

import math
import re
import threading
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from typing import Any

import forexgen

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
import uvicorn

FLUCTUATION_FACTOR = 0.35


# ============================================================
# SERVER CONFIGURATION
# ============================================================

HOST = "127.0.0.1"
PORT = 8765

DEFAULT_TIMEFRAME = "M5"
DEFAULT_PROFILE = "typical"

CACHE_LIMIT = 32

# Price interpolation path:
# Bullish: Open -> Low -> High -> Close
# Bearish: Open -> High -> Low -> Close

app = FastAPI(
    title="ForexGen Live API",
    version="2.0.0",
    description="Parameter-driven deterministic ForexGen data API."
)


# ============================================================
# GLOBAL STATE
# ============================================================

CACHE: OrderedDict = OrderedDict()
CACHE_LOCK = threading.RLock()

REQUEST_COUNT = 0
CACHE_HITS = 0


# ============================================================
# TIME UTILITIES
# ============================================================

def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_midnight(now: datetime) -> datetime:
    return now.replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )


def timeframe_seconds(timeframe: str) -> int:

    timeframe = timeframe.upper().strip()

    match = re.fullmatch(r"([MHDW])(\d+)", timeframe)

    if not match:
        raise ValueError(
            "Unsupported timeframe. Examples: M1, M5, M15, H1, H4, D1, W1"
        )

    unit = match.group(1)
    amount = int(match.group(2))

    if amount < 1:
        raise ValueError("Timeframe amount must be positive")

    multiplier = {
        "M": 60,
        "H": 3600,
        "D": 86400,
        "W": 604800
    }[unit]

    seconds = amount * multiplier

    if seconds > 604800:
        raise ValueError("Timeframe cannot exceed one week")

    return seconds


def unix_timestamp(value: datetime) -> int:
    return int(value.timestamp())


def timeframe_boundary(
    now: datetime,
    seconds: int,
    midnight: datetime
) -> datetime:

    elapsed = (now - midnight).total_seconds()

    index = int(elapsed // seconds)

    return midnight + timedelta(seconds=index * seconds)


# ============================================================
# MARKET VALIDATION
# ============================================================

def available_markets() -> list[str]:

    markets = forexgen.list_markets()

    if isinstance(markets, dict):
        markets = list(markets.keys())

    return sorted(
        str(market).upper()
        for market in markets
    )


def validate_market(market: str) -> str:

    market = market.strip().upper()

    markets = available_markets()

    if market not in markets:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Unsupported market",
                "requested": market,
                "available_markets": markets
            }
        )

    return market


def validate_timeframe(timeframe: str) -> str:

    timeframe = timeframe.strip().upper()

    try:
        timeframe_seconds(timeframe)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return timeframe


def validate_seed(seed: int) -> int:

    if not isinstance(seed, int):
        raise HTTPException(
            status_code=400,
            detail="Seed must be an integer"
        )

    if not 0 <= seed <= 2**32 - 1:
        raise HTTPException(
            status_code=400,
            detail="Seed must be between 0 and 4294967295"
        )

    return seed


def validate_profile(profile: str) -> str:

    allowed = {
        "typical",
        "calm_aug2026",
        "stressed"
    }

    profile = profile.strip().lower()

    if profile not in allowed:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Unsupported profile",
                "available_profiles": sorted(allowed)
            }
        )

    return profile


# ============================================================
# DATA GENERATION
# ============================================================

def dataframe_records(df) -> list[dict[str, Any]]:
    """
    Convert ForexGen output to plain Python records.
    ForexGen uses a naive UTC time index by default.
    """

    if "time" not in df.columns:

        frame = df.reset_index()

        if "time" not in frame.columns:
            frame = frame.rename(
                columns={frame.columns[0]: "time"}
            )

    else:
        frame = df.copy()

    required = {
        "open",
        "high",
        "low",
        "close",
        "volume"
    }

    missing = required.difference(frame.columns)

    if missing:
        raise RuntimeError(
            f"ForexGen data is missing columns: {sorted(missing)}"
        )

    records = []

    for row in frame.itertuples(index=False):

        values = row._asdict()

        timestamp = values["time"]

        if hasattr(timestamp, "to_pydatetime"):
            timestamp = timestamp.to_pydatetime()

        if timestamp.tzinfo is not None:
            timestamp = timestamp.astimezone(
                timezone.utc
            ).replace(tzinfo=None)

        timestamp = timestamp.replace(
            microsecond=0
        )

        records.append({
            "time": unix_timestamp(
                timestamp.replace(tzinfo=timezone.utc)
            ),
            "open": float(values["open"]),
            "high": float(values["high"]),
            "low": float(values["low"]),
            "close": float(values["close"]),
            "volume": float(values["volume"]),
        })

    records.sort(key=lambda item: item["time"])

    return records


def generate_daily_data(
    market: str,
    timeframe: str,
    seed: int,
    profile: str,
    date: str
) -> list[dict[str, Any]]:
    """
    Generate a complete UTC day.

    Generating through the next midnight keeps the random path
    stable across repeated requests during the same day.
    """

    cache_key = (
        market,
        timeframe,
        seed,
        profile,
        date
    )

    global CACHE_HITS

    with CACHE_LOCK:

        if cache_key in CACHE:

            CACHE_HITS += 1

            CACHE.move_to_end(cache_key)

            return CACHE[cache_key]

    day = datetime.strptime(
        date,
        "%Y-%m-%d"
    ).replace(tzinfo=timezone.utc)

    next_day = day + timedelta(days=1)

    # ForexGen expects naive UTC timestamps.
    df = forexgen.get_data(
        market=market,
        timeframe=timeframe,
        duration="1d",
        start=day.strftime("%Y-%m-%d %H:%M"),
        end=next_day.strftime("%Y-%m-%d %H:%M"),
        seed=seed,
        profile=profile
    )

    records = dataframe_records(df)

    if not records:
        raise RuntimeError(
            "ForexGen returned no candles for the requested date"
        )

    # Ensure all records belong to the requested UTC day.
    start_ts = unix_timestamp(day)
    end_ts = unix_timestamp(next_day)

    records = [
        record for record in records
        if start_ts <= record["time"] < end_ts
    ]

    with CACHE_LOCK:

        CACHE[cache_key] = records
        CACHE.move_to_end(cache_key)

        while len(CACHE) > CACHE_LIMIT:
            CACHE.popitem(last=False)

    return records


# ============================================================
# LIVE CANDLE GENERATION
# ============================================================

def interpolate_candle(
    source: dict,
    progress: float
) -> dict:

    progress = max(
        0.0,
        min(1.0, progress)
    )

    open_price = source["open"]
    high_price = source["high"]
    low_price = source["low"]
    close_price = source["close"]

    if close_price >= open_price:

        path = [
            open_price,
            low_price,
            high_price,
            close_price
        ]

    else:

        path = [
            open_price,
            high_price,
            low_price,
            close_price
        ]

    segment = progress * 3

    index = min(
        int(segment),
        2
    )

    fraction = segment - index

    current_price = (
        path[index]
        + (path[index + 1] - path[index]) * fraction
    )

    visited = path[:index + 1]

    live_high = max(
        max(visited),
        current_price
    )

    live_low = min(
        min(visited),
        current_price
    )

    return {
        "open": open_price,
        "high": live_high,
        "low": live_low,
        "close": current_price
    }


def get_current_state(
    market: str,
    timeframe: str,
    seed: int,
    profile: str
) -> dict:

    now = utc_now()

    midnight = utc_midnight(now)

    seconds = timeframe_seconds(timeframe)

    current_boundary = timeframe_boundary(
        now,
        seconds,
        midnight
    )

    date = midnight.strftime("%Y-%m-%d")

    records = generate_daily_data(
        market,
        timeframe,
        seed,
        profile,
        date
    )

    current_timestamp = unix_timestamp(
        current_boundary
    )

    # Find the source candle corresponding to the current
    # timeframe interval.
    source = None

    for record in records:

        if record["time"] == current_timestamp:
            source = record
            break

    if source is None:

        # No source candle may exist during a market closure.
        # Do not invent a price for such periods.
        raise HTTPException(
            status_code=404,
            detail=(
                "No ForexGen candle exists for the current "
                "time interval. The market may be closed."
            )
        )

    elapsed = (
        now - current_boundary
    ).total_seconds()

    progress = min(
        1.0,
        max(0.0, elapsed / seconds)
    )

    live_ohlc = interpolate_candle(
        source,
        progress
    )

    volume = source["volume"] * progress

    color = (
        "rgba(38,166,154,.4)"
        if live_ohlc["close"] >= live_ohlc["open"]
        else "rgba(239,83,80,.4)"
    )

    return {
        "market": market,
        "timeframe": timeframe,
        "seed": seed,
        "profile": profile,
        "date": date,
        "server_time": unix_timestamp(now),
        "local_time": now.isoformat(),
        "timezone": "UTC",
        "candle": {
            "time": current_timestamp,
            **live_ohlc
        },
        "volume": {
            "time": current_timestamp,
            "value": volume,
            "color": color
        },
        "progress": progress
    }


# ============================================================
# REQUEST PARAMETERS
# ============================================================

def request_parameters(
    market: str,
    timeframe: str,
    seed: int,
    profile: str
):

    return (
        validate_market(market),
        validate_timeframe(timeframe),
        validate_seed(seed),
        validate_profile(profile)
    )


# ============================================================
# ENDPOINTS
# ============================================================

@app.get("/")
def root():

    return {
        "name": "ForexGen Live API",
        "version": "2.0.0",
        "timezone": "UTC",
        "daily_boundary": "00:00 UTC",
        "endpoints": [
            "/api/markets",
            "/api/config",
            "/api/history",
            "/api/live",
            "/api/status",
            "/docs"
        ]
    }


@app.get("/api/markets")
def markets():

    return {
        "markets": available_markets(),
        "count": len(available_markets())
    }


@app.get("/api/config")
def config():

    return {
        "source": "ForexGen",
        "version": "2.0.0",
        "timezone": "UTC",
        "daily_boundary": "00:00 UTC",
        "default_timeframe": DEFAULT_TIMEFRAME,
        "default_profile": DEFAULT_PROFILE,
        "profiles": [
            "typical",
            "calm_aug2026",
            "stressed"
        ],
        "timeframes": [
            "M1",
            "M5",
            "M15",
            "M30",
            "H1",
            "H4",
            "D1",
            "W1"
        ],
        "seed_required": True,
        "cache_limit": CACHE_LIMIT
    }


@app.get("/api/history")
def history(
    market: str = Query(...),
    timeframe: str = Query(...),
    seed: int = Query(...),
    profile: str = Query(DEFAULT_PROFILE)
):

    global REQUEST_COUNT
    REQUEST_COUNT += 1

    market, timeframe, seed, profile = request_parameters(
        market,
        timeframe,
        seed,
        profile
    )

    now = utc_now()
    midnight = utc_midnight(now)

    seconds = timeframe_seconds(timeframe)

    current_boundary = timeframe_boundary(
        now,
        seconds,
        midnight
    )

    date = midnight.strftime("%Y-%m-%d")

    records = generate_daily_data(
        market,
        timeframe,
        seed,
        profile,
        date
    )

    current_timestamp = unix_timestamp(
        current_boundary
    )

    # History contains completed candles only.
    completed = [
        candle for candle in records
        if candle["time"] < current_timestamp
    ]

    return {
        "market": market,
        "timeframe": timeframe,
        "seed": seed,
        "profile": profile,
        "date": date,
        "timezone": "UTC",
        "daily_boundary": "00:00 UTC",
        "count": len(completed),
        "candles": completed
    }


@app.get("/api/live")
def live(
    market: str = Query(...),
    timeframe: str = Query(...),
    seed: int = Query(...),
    profile: str = Query(DEFAULT_PROFILE)
):

    global REQUEST_COUNT
    REQUEST_COUNT += 1

    market, timeframe, seed, profile = request_parameters(
        market,
        timeframe,
        seed,
        profile
    )

    return get_current_state(
        market,
        timeframe,
        seed,
        profile
    )


@app.get("/api/status")
def status():

    with CACHE_LOCK:
        cache_size = len(CACHE)
        cache_hits = CACHE_HITS

    return {
        "status": "running",
        "source": "ForexGen",
        "timezone": "UTC",
        "requests": REQUEST_COUNT,
        "cache_entries": cache_size,
        "cache_hits": cache_hits,
        "cache_limit": CACHE_LIMIT
    }


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    print("=" * 55)
    print("ForexGen Parameter-Driven API")
    print("=" * 55)

    print("Markets:", ", ".join(available_markets()))
    print("Timezone: UTC")
    print("Daily boundary: 00:00 UTC")
    print(f"Server: http://{HOST}:{PORT}")
    print("=" * 55)

    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
        log_level="warning",
        access_log=False
    )

