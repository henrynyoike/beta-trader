
#!/usr/bin/env python3

import argparse
import json
import time
import urllib.request
import urllib.error

import pandas as pd
from lightweight_charts import Chart


# ============================================================
# CONFIGURATION
# ============================================================

API_HOST = "127.0.0.1"
API_PORT = 8765

DEFAULT_MARKET = "EURUSD"
DEFAULT_TIMEFRAME = "M5"
DEFAULT_SEED = 42
DEFAULT_PROFILE = "typical"

HISTORY_LIMIT = 300
UPDATE_INTERVAL = 1.0

PRICE_PRECISION = 6

BACKGROUND = "#131722"
TEXT_COLOR = "#D1D4DC"
GRID_COLOR = "#242832"


# ============================================================
# ARGUMENTS
# ============================================================

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="ForexGen live Lightweight Charts client"
    )

    parser.add_argument(
        "--market",
        default=DEFAULT_MARKET
    )

    parser.add_argument(
        "--timeframe",
        default=DEFAULT_TIMEFRAME
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED
    )

    parser.add_argument(
        "--profile",
        default=DEFAULT_PROFILE
    )

    parser.add_argument(
        "--history",
        type=int,
        default=HISTORY_LIMIT
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=UPDATE_INTERVAL
    )

    parser.add_argument(
        "--host",
        default=API_HOST
    )

    parser.add_argument(
        "--port",
        type=int,
        default=API_PORT
    )

    return parser.parse_args()


# ============================================================
# API CLIENT
# ============================================================

class ForexGenAPI:

    def __init__(self, host, port, market, timeframe, seed, profile):

        self.base_url = f"http://{host}:{port}"

        self.params = {
            "market": market.upper(),
            "timeframe": timeframe.upper(),
            "seed": seed,
            "profile": profile,
        }

        self.query = "&".join(
            f"{key}={value}"
            for key, value in self.params.items()
        )

    def get(self, endpoint):

        url = f"{self.base_url}{endpoint}?{self.query}"

        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json"}
        )

        with urllib.request.urlopen(request, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))

    def history(self, limit):

        data = self.get("/api/history")

        candles = data.get("candles", [])

        if limit > 0:
            candles = candles[-limit:]

        return candles

    def live(self):

        data = self.get("/api/live")

        # Support either a nested or direct live-candle response.
        candle = data.get("candle")

        if candle is None:
            candle = data.get("live")

        if candle is None:
            candle = data

        return candle


# ============================================================
# DATA CONVERSION
# ============================================================

def normalize_candle(candle):

    required = (
        "time",
        "open",
        "high",
        "low",
        "close",
    )

    for field in required:
        if field not in candle:
            raise ValueError(
                f"API candle is missing field: {field}"
            )

    # IMPORTANT:
    # Explicitly convert Unix seconds to nanosecond precision.
    # This prevents distorted candle spacing with Pandas 3.x.
    timestamp = pd.Timestamp(
        int(candle["time"]),
        unit="s"
    ).as_unit("ns")

    return {
        "time": timestamp,
        "open": float(candle["open"]),
        "high": float(candle["high"]),
        "low": float(candle["low"]),
        "close": float(candle["close"]),
        "volume": float(candle.get("volume", 0)),
    }


def history_dataframe(candles):

    if not candles:
        raise RuntimeError(
            "The API returned no historical candles."
        )

    rows = [
        normalize_candle(candle)
        for candle in candles
    ]

    df = pd.DataFrame(rows)

    df = df.drop_duplicates(
        subset=["time"],
        keep="last"
    )

    df = df.sort_values("time")

    df = df.reset_index(drop=True)

    df["time"] = pd.DatetimeIndex(
        df["time"]
    ).as_unit("ns")

    return df


# ============================================================
# CHART
# ============================================================

def create_chart():

    chart = Chart(
        width=1400,
        height=850,
        inner_width=1.0,
        inner_height=1.0,
        toolbox = True
    )

    chart.layout(
        background_color=BACKGROUND,
        text_color=TEXT_COLOR,
        font_size=12,
        font_family="Arial",
    )

    chart.grid(
        vert_enabled=True,
        horz_enabled=True,
        color=GRID_COLOR,
    )

    chart.candle_style(
        up_color="#26A69A",
        down_color="#EF5350",
        border_up_color="#26A69A",
        border_down_color="#EF5350",
        wick_up_color="#26A69A",
        wick_down_color="#EF5350",
    )

    chart.volume_config(
        scale_margin_top=0.8,
        scale_margin_bottom=0,
    )

    chart.precision(PRICE_PRECISION)

    chart.legend(
        visible=True,
        font_size=12,
    )

    return chart


# ============================================================
# LIVE UPDATE ENGINE
# ============================================================

def run():

    args = parse_arguments()

    api = ForexGenAPI(
        host=args.host,
        port=args.port,
        market=args.market,
        timeframe=args.timeframe,
        seed=args.seed,
        profile=args.profile,
    )

    print("=" * 55)
    print("FOREXGEN LIVE CHART")
    print("=" * 55)

    print(f"Market:    {args.market.upper()}")
    print(f"Timeframe: {args.timeframe.upper()}")
    print(f"Seed:      {args.seed}")
    print(f"Profile:   {args.profile}")
    print(f"API:       {api.base_url}")
    print("=" * 55)

    # --------------------------------------------------------
    # Load historical candles
    # --------------------------------------------------------

    print("\nLoading historical candles...")

    candles = api.history(args.history)

    df = history_dataframe(candles)

    print(f"Loaded {len(df)} candles.")

    # --------------------------------------------------------
    # Create chart
    # --------------------------------------------------------

    chart = create_chart()

    chart.set(df)

    chart.show()

    print("\nChart started.")
    print("Receiving live API updates...")
    print("Press CTRL+C to stop.\n")

    # --------------------------------------------------------
    # Live polling
    # --------------------------------------------------------

    last_timestamp = None

    if not df.empty:
        last_timestamp = int(
            df.iloc[-1]["time"].timestamp()
        )

    last_close = None

    try:

        while True:

            started = time.monotonic()

            try:

                raw_candle = api.live()

                if not raw_candle:
                    time.sleep(args.interval)
                    continue

                candle = normalize_candle(raw_candle)

                timestamp = int(
                    candle["time"].timestamp()
                )

                # Update the current candle or append a new one.
                chart.update(
                    pd.Series(candle)
                )

                last_timestamp = timestamp
                last_close = candle["close"]

                # print(
                #     f"\r"
                #     f"{args.market.upper()} "
                #     f"{args.timeframe.upper()} | "
                #     f"Price: {last_close:.{PRICE_PRECISION}f} | "
                #     f"O: {candle['open']:.{PRICE_PRECISION}f} "
                #     f"H: {candle['high']:.{PRICE_PRECISION}f} "
                #     f"L: {candle['low']:.{PRICE_PRECISION}f} "
                #     f"C: {candle['close']:.{PRICE_PRECISION}f} "
                #     f"| {time.strftime('%H:%M:%S', time.gmtime())} UTC",
                #     end="",
                #     flush=True,
                # )

            except urllib.error.HTTPError as exc:

                body = exc.read().decode(
                    "utf-8",
                    errors="replace"
                )

                print(
                    f"\nAPI HTTP error {exc.code}: {body}"
                )

            except urllib.error.URLError as exc:

                print(
                    f"\nAPI connection error: {exc.reason}"
                )

            except (ValueError, KeyError, TypeError) as exc:

                print(
                    f"\nInvalid API response: {exc}"
                )

            except Exception as exc:

                print(
                    f"\nUpdate error: {type(exc).__name__}: {exc}"
                )

            elapsed = time.monotonic() - started

            time.sleep(
                max(0.0, args.interval - elapsed)
            )

    except KeyboardInterrupt:

        print("\n\nChart stopped.")


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    run()

