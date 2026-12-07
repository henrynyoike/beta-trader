
#!/usr/bin/env python3
"""
BetaTrader CLI
==============

A command-line client for fetching market data from betatrader_api.py.

Examples:
    betatrader -h
    betatrader --list
    betatrader --config
    betatrader --status

    betatrader EURUSD M5
    betatrader EURUSD M5 --seed 42
    betatrader EURUSD M5 --profile stressed

    betatrader EURUSD M5 --live
    betatrader EURUSD M5 --watch
    betatrader EURUSD M5 --watch --interval 2

    betatrader EURUSD M5 --format json
    betatrader EURUSD M5 --file data/EURUSD.csv
    betatrader EURUSD M5 --out data

    betatrader EURUSD M5 --base-url http://192.168.1.10:8765

No third-party dependencies required.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time

from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


# ============================================================
# CONFIGURATION
# ============================================================

VERSION = "1.0.0"

DEFAULT_URL = "http://127.0.0.1:8765"
DEFAULT_TIMEFRAME = "M5"
DEFAULT_SEED = 42
DEFAULT_PROFILE = "typical"
DEFAULT_TIMEOUT = 10

PROFILES = (
    "typical",
    "calm_aug2026",
    "stressed",
)

TIMEFRAMES = (
    "M1",
    "M5",
    "M15",
    "M30",
    "H1",
    "H4",
    "D1",
    "W1",
)


# ============================================================
# EXCEPTIONS
# ============================================================

class BetaTraderError(Exception):
    """Base exception."""


class APIError(BetaTraderError):
    """API communication or response error."""


# ============================================================
# API CLIENT
# ============================================================

class BetaTraderAPI:

    def __init__(
        self,
        base_url: str = DEFAULT_URL,
        timeout: float = DEFAULT_TIMEOUT,
    ):

        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    # --------------------------------------------------------
    # HTTP
    # --------------------------------------------------------

    def get(
        self,
        endpoint: str,
        params: dict | None = None,
    ) -> dict:

        url = self.base_url + endpoint

        if params:
            url += "?" + urlencode(params)

        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": f"BetaTrader/{VERSION}",
            },
        )

        try:

            with urlopen(
                request,
                timeout=self.timeout,
            ) as response:

                data = response.read().decode("utf-8")

        except HTTPError as error:

            try:
                detail = json.loads(
                    error.read().decode("utf-8")
                )
            except Exception:
                detail = str(error.reason)

            raise APIError(
                f"HTTP {error.code}: {detail}"
            ) from error

        except (URLError, TimeoutError, OSError) as error:

            raise APIError(
                f"Cannot connect to API at {self.base_url}\n"
                f"Reason: {error}\n"
                "Make sure betatrader_api.py is running."
            ) from error

        try:

            result = json.loads(data)

        except json.JSONDecodeError as error:

            raise APIError(
                "API returned invalid JSON."
            ) from error

        if not isinstance(result, dict):

            raise APIError(
                "Unexpected API response."
            )

        return result

    # --------------------------------------------------------
    # ENDPOINTS
    # --------------------------------------------------------

    def markets(self) -> dict:

        return self.get("/api/markets")

    def config(self) -> dict:

        return self.get("/api/config")

    def status(self) -> dict:

        return self.get("/api/status")

    def history(
        self,
        market: str,
        timeframe: str,
        seed: int,
        profile: str,
    ) -> dict:

        return self.get(
            "/api/history",
            {
                "market": market,
                "timeframe": timeframe,
                "seed": seed,
                "profile": profile,
            },
        )

    def live(
        self,
        market: str,
        timeframe: str,
        seed: int,
        profile: str,
    ) -> dict:

        return self.get(
            "/api/live",
            {
                "market": market,
                "timeframe": timeframe,
                "seed": seed,
                "profile": profile,
            },
        )


# ============================================================
# ARGUMENT PARSER
# ============================================================

def build_parser():

    parser = argparse.ArgumentParser(

        prog="betatrader",

        description=(
            "CLI market data client for BetaTrader API."
        ),

        formatter_class=argparse.RawTextHelpFormatter,

        epilog="""
Examples:

  betatrader --list
  betatrader --config
  betatrader --status

  betatrader EURUSD M5
  betatrader EURUSD M5 --seed 42
  betatrader EURUSD M5 --profile stressed

  betatrader EURUSD M5 --live
  betatrader EURUSD M5 --watch
  betatrader EURUSD M5 --watch --interval 2

  betatrader EURUSD M5 --format json
  betatrader EURUSD M5 --file prices.csv

  betatrader EURUSD M5 --base-url http://192.168.1.10:8765
""",
    )

    # --------------------------------------------------------
    # POSITIONAL ARGUMENTS
    # --------------------------------------------------------

    parser.add_argument(
        "market",
        nargs="?",
        help="Market symbol, e.g. EURUSD, GBPUSD, XAUUSD",
    )

    parser.add_argument(
        "timeframe",
        nargs="?",
        default=DEFAULT_TIMEFRAME,
        help="Timeframe (default: M5)",
    )

    # --------------------------------------------------------
    # COMMANDS
    # --------------------------------------------------------

    commands = parser.add_mutually_exclusive_group()

    commands.add_argument(
        "--list",
        action="store_true",
        help="List available markets",
    )

    commands.add_argument(
        "--config",
        action="store_true",
        help="Display API configuration",
    )

    commands.add_argument(
        "--status",
        action="store_true",
        help="Display API server status",
    )

    commands.add_argument(
        "--live",
        action="store_true",
        help="Fetch current developing candle",
    )

    commands.add_argument(
        "--watch",
        action="store_true",
        help="Continuously monitor live market data",
    )

    # --------------------------------------------------------
    # DATA PARAMETERS
    # --------------------------------------------------------

    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help="ForexGen seed (default: 42)",
    )

    parser.add_argument(
        "--profile",
        choices=PROFILES,
        default=DEFAULT_PROFILE,
        help="Data profile (default: typical)",
    )

    # --------------------------------------------------------
    # OUTPUT
    # --------------------------------------------------------

    parser.add_argument(
        "--out",
        default="data",
        help="Output directory (default: data)",
    )

    parser.add_argument(
        "--file",
        help="Exact output file path",
    )

    parser.add_argument(
        "--format",
        choices=("csv", "json"),
        default="csv",
        help="Output format (default: csv)",
    )

    # --------------------------------------------------------
    # CONNECTION
    # --------------------------------------------------------

    parser.add_argument(
        "--base-url",
        default=DEFAULT_URL,
        help=f"API URL (default: {DEFAULT_URL})",
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help="HTTP timeout in seconds (default: 10)",
    )

    # --------------------------------------------------------
    # LIVE MONITORING
    # --------------------------------------------------------

    parser.add_argument(
        "--interval",
        type=float,
        default=1.0,
        help="Watch polling interval in seconds (default: 1)",
    )

    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress informational messages",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {VERSION}",
    )

    return parser


# ============================================================
# VALIDATION
# ============================================================

def validate_arguments(parser, args):

    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    if args.interval <= 0:
        parser.error("--interval must be positive")

    if not 0 <= args.seed <= 4294967295:
        parser.error(
            "--seed must be between 0 and 4294967295"
        )

    utility_command = (
        args.list
        or args.config
        or args.status
    )

    if not utility_command and not args.market:
        parser.error(
            "market is required unless using --list, --config or --status"
        )

    if args.market:

        timeframe = args.timeframe.upper().strip()

        if timeframe not in TIMEFRAMES:
            parser.error(
                f"Unsupported timeframe: {timeframe}\n"
                f"Available: {', '.join(TIMEFRAMES)}"
            )


# ============================================================
# DATA PROCESSING
# ============================================================

def normalize_data(
    payload: dict,
    mode: str,
) -> list[dict]:

    if mode == "history":

        candles = payload.get("candles", [])

        return [
            dict(candle)
            for candle in candles
        ]

    candle = dict(
        payload.get("candle", {})
    )

    volume = payload.get("volume", {})

    candle["volume"] = volume.get("value")

    candle["market"] = payload.get("market")
    candle["timeframe"] = payload.get("timeframe")
    candle["seed"] = payload.get("seed")
    candle["profile"] = payload.get("profile")
    candle["progress"] = payload.get("progress")

    return [candle] if candle else []


def format_timestamp(value):

    try:

        return datetime.fromtimestamp(
            int(value),
            tz=timezone.utc,
        ).strftime("%Y-%m-%d %H:%M:%S")

    except (TypeError, ValueError, OSError):

        return str(value)


# ============================================================
# FILE OUTPUT
# ============================================================

def generate_filename(
    market: str,
    timeframe: str,
    mode: str,
    extension: str,
):

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    return (
        f"{market}_{timeframe}_{mode}_"
        f"{timestamp}.{extension}"
    )


def save_data(
    rows: list[dict],
    output_format: str,
    out: str,
    file: str | None,
    market: str,
    timeframe: str,
    mode: str,
    append: bool = False,
):

    if file:

        path = Path(file).expanduser()

    else:

        filename = generate_filename(
            market,
            timeframe,
            mode,
            output_format,
        )

        path = Path(out).expanduser() / filename

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if output_format == "json":

        if append and path.exists():

            with path.open(
                "r",
                encoding="utf-8",
            ) as handle:

                existing = json.load(handle)

            if not isinstance(existing, list):
                existing = [existing]

            existing.extend(rows)

            rows = existing

        with path.open(
            "w",
            encoding="utf-8",
        ) as handle:

            json.dump(
                rows,
                handle,
                indent=2,
            )

            handle.write("\n")

    else:

        if not rows:
            return path

        fields = list(
            dict.fromkeys(
                key
                for row in rows
                for key in row
            )
        )

        needs_header = (
            not append
            or not path.exists()
            or path.stat().st_size == 0
        )

        with path.open(
            "a" if append else "w",
            newline="",
            encoding="utf-8",
        ) as handle:

            writer = csv.DictWriter(
                handle,
                fieldnames=fields,
                extrasaction="ignore",
            )

            if needs_header:
                writer.writeheader()

            writer.writerows(rows)

    return path


# ============================================================
# DISPLAY
# ============================================================

def display_json(data):

    print(
        json.dumps(
            data,
            indent=2,
        )
    )


def display_summary(
    market,
    timeframe,
    mode,
    seed,
    profile,
    count,
):

    print(
        f"# {market} {timeframe} | "
        f"{mode} | "
        f"seed={seed} | "
        f"profile={profile} | "
        f"candles={count}",
        file=sys.stderr,
    )


def display_live(payload):

    candle = payload.get("candle", {})
    volume = payload.get("volume", {})

    timestamp = format_timestamp(
        candle.get("time")
    )

    progress = payload.get("progress", 0)

    print(
        f"{timestamp} UTC | "
        f"O={candle.get('open')} "
        f"H={candle.get('high')} "
        f"L={candle.get('low')} "
        f"C={candle.get('close')} "
        f"V={volume.get('value')} "
        f"Progress={progress:.1%}",
        flush=True,
    )


# ============================================================
# LIVE WATCH
# ============================================================

def watch_market(
    api,
    args,
    market,
    timeframe,
):

    print(
        f"Monitoring {market} {timeframe}",
        file=sys.stderr,
    )

    print(
        f"API: {api.base_url}",
        file=sys.stderr,
    )

    print(
        "Press Ctrl+C to stop.\n",
        file=sys.stderr,
    )

    last_signature = None

    output_file = args.file

    if output_file is None:

        output_file = str(
            Path(args.out).expanduser()
            / f"{market}_{timeframe}_live_watch.{args.format}"
        )

    try:

        while True:

            payload = api.live(
                market,
                timeframe,
                args.seed,
                args.profile,
            )

            rows = normalize_data(
                payload,
                "live",
            )

            if rows:

                signature = json.dumps(
                    rows[0],
                    sort_keys=True,
                )

                if signature != last_signature:

                    last_signature = signature

                    display_live(payload)

                    save_data(
                        rows,
                        args.format,
                        args.out,
                        output_file,
                        market,
                        timeframe,
                        "live",
                        append=True,
                    )

            time.sleep(args.interval)

    except KeyboardInterrupt:

        print(
            "\nMonitoring stopped.",
            file=sys.stderr,
        )


# ============================================================
# MAIN
# ============================================================

def main():

    parser = build_parser()

    args = parser.parse_args()

    validate_arguments(
        parser,
        args,
    )

    api = BetaTraderAPI(
        base_url=args.base_url,
        timeout=args.timeout,
    )

    try:

        # ----------------------------------------------------
        # LIST MARKETS
        # ----------------------------------------------------

        if args.list:

            payload = api.markets()

            markets = payload.get(
                "markets",
                [],
            )

            print(
                "\n".join(markets)
            )

            print(
                f"\n{payload.get('count', len(markets))} markets"
            )

            return 0

        # ----------------------------------------------------
        # CONFIGURATION
        # ----------------------------------------------------

        if args.config:

            display_json(
                api.config()
            )

            return 0

        # ----------------------------------------------------
        # SERVER STATUS
        # ----------------------------------------------------

        if args.status:

            display_json(
                api.status()
            )

            return 0

        market = args.market.upper().strip()

        timeframe = args.timeframe.upper().strip()

        # ----------------------------------------------------
        # LIVE MONITOR
        # ----------------------------------------------------

        if args.watch:

            watch_market(
                api,
                args,
                market,
                timeframe,
            )

            return 0

        # ----------------------------------------------------
        # FETCH DATA
        # ----------------------------------------------------

        if args.live:

            payload = api.live(
                market,
                timeframe,
                args.seed,
                args.profile,
            )

            mode = "live"

        else:

            payload = api.history(
                market,
                timeframe,
                args.seed,
                args.profile,
            )

            mode = "history"

        rows = normalize_data(
            payload,
            mode,
        )

        if not rows:

            print(
                "No candles returned by the API.",
                file=sys.stderr,
            )

            return 2

        # ----------------------------------------------------
        # SAVE
        # ----------------------------------------------------

        path = save_data(
            rows,
            args.format,
            args.out,
            args.file,
            market,
            timeframe,
            mode,
        )

        if not args.quiet:

            print(
                f"Saved {len(rows)} candle(s) to {path}",
                file=sys.stderr,
            )

            display_summary(
                market,
                timeframe,
                mode,
                args.seed,
                args.profile,
                len(rows),
            )

        return 0

    except APIError as error:

        print(
            f"betatrader: error: {error}",
            file=sys.stderr,
        )

        return 1

    except (OSError, ValueError, TypeError) as error:

        print(
            f"betatrader: error: {error}",
            file=sys.stderr,
        )

        return 1


if __name__ == "__main__":

    raise SystemExit(main())

