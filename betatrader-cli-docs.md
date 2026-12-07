# BetaTrader CLI

**A lightweight command-line client for the BetaTrader API.**

Version: `1.0.0`

BetaTrader CLI is a Python command-line application for retrieving, monitoring, and exporting market data exposed by the BetaTrader FastAPI server.

It provides a ForexGen-style command-line interface, allowing users to fetch historical candles, retrieve developing live candles, monitor market updates, and save results in CSV or JSON format.

It uses Python's standard library and requires no additional CLI dependencies.

---

## Table of Contents

1. Overview
2. Features
3. Requirements
4. Installation
5. Starting the API
6. Command-Line Interface
7. Commands and Options
8. Usage Examples
9. Output Formats
10. Live Monitoring
11. API Integration
12. Architecture
13. Limitations
14. Error Handling
15. Exit Codes
16. Future Improvements

---

## 1. Overview

BetaTrader CLI acts as a client for `betatrader_api.py`.

Rather than generating market data independently, it communicates with the API through HTTP requests and retrieves JSON responses.

The application supports five primary operations:

- Market discovery.
- API configuration inspection.
- Server status inspection.
- Historical candle retrieval.
- Live candle retrieval and monitoring.

The default API address is:

```text
http://127.0.0.1:8765
```

The API address can be changed to connect to another machine running the BetaTrader server.

---

## 2. Features

### Market data retrieval

Retrieve completed OHLCV candles for a specified market and timeframe.

### Live data

Retrieve the current developing candle, including its current OHLC values, volume, and candle progress.

### Continuous monitoring

Poll the live endpoint repeatedly and display changes to the developing candle.

### Multiple output formats

Export retrieved data as:

- CSV
- JSON

### Configurable connection

Specify the API server address and HTTP timeout.

### Reproducible data

Specify the ForexGen seed and data profile when requesting market data.

### Lightweight implementation

Uses only Python standard-library modules:

- `argparse`
- `csv`
- `json`
- `sys`
- `time`
- `datetime`
- `pathlib`
- `urllib`

No external Python packages are required by the CLI itself.

---

## 3. Requirements

- Python 3.10 or newer.
- A running BetaTrader API server.
- Network access to the API server.

The API server has its own dependencies, including FastAPI, Uvicorn, and ForexGen.

---

## 4. Installation

Save the CLI implementation as:

```text
betatrader.py
```

Make it executable:

```bash
chmod +x betatrader.py
```

Run it directly:

```bash
python betatrader.py --help
```

### Optional: Global installation

On Linux, create a symbolic link:

```bash
mkdir -p ~/.local/bin

ln -sf "$(realpath betatrader.py)" ~/.local/bin/betatrader
```

Ensure `~/.local/bin` is included in your PATH.

You can now invoke the application globally:

```bash
betatrader --help
```

---

## 5. Starting the API

BetaTrader CLI requires the API server to be running.

Start it using:

```bash
python betatrader_api.py
```

By default, the server listens on:

```text
http://127.0.0.1:8765
```

Check the server:

```bash
betatrader --status
```

The API also exposes interactive documentation at:

```text
http://127.0.0.1:8765/docs
```

---

## 6. Command-Line Interface

The general syntax is:

```bash
betatrader [options] [market] [timeframe]
```

### Help

```bash
betatrader -h
```

### Version

```bash
betatrader --version
```

### Positional arguments

| Argument | Description | Default |
|---|---|---|
| `market` | Market symbol, e.g. EURUSD or XAUUSD | Required |
| `timeframe` | Candle timeframe | M5 |

Supported timeframes:

```text
M1 M5 M15 M30 H1 H4 D1 W1
```

Supported markets are determined dynamically by the API.

---

## 7. Commands and Options

### API commands

| Option | Description |
|---|---|
| `-h`, `--help` | Display help |
| `--version` | Display CLI version |
| `--list` | List supported markets |
| `--config` | Display API configuration |
| `--status` | Display server status |
| `--live` | Fetch current developing candle |
| `--watch` | Continuously monitor live data |

### Data parameters

| Option | Description | Default |
|---|---|---|
| `--seed SEED` | ForexGen seed | 42 |
| `--profile PROFILE` | Data generation profile | typical |

Available profiles:

```text
typical
calm_aug2026
stressed
```

### Connection parameters

| Option | Description | Default |
|---|---|---|
| `--base-url URL` | API server address | http://127.0.0.1:8765 |
| `--timeout SECONDS` | HTTP timeout | 10 |

### Output parameters

| Option | Description | Default |
|---|---|---|
| `--out DIRECTORY` | Output directory | data |
| `--file FILE` | Exact output file path | Automatic |
| `--format FORMAT` | Output format: csv or json | csv |
| `--quiet` | Suppress informational messages | False |

### Monitoring parameters

| Option | Description | Default |
|---|---|---|
| `--interval SECONDS` | Live polling interval | 1 |

---

## 8. Usage Examples

### 8.1 List available markets

```bash
betatrader --list
```

The CLI retrieves the supported market list from `/api/markets`.

### 8.2 Inspect API configuration

```bash
betatrader --config
```

Displays information such as:

- Default timeframe.
- Default profile.
- Supported timeframes.
- Supported profiles.
- Timezone.
- Cache configuration.

### 8.3 Check server status

```bash
betatrader --status
```

Displays:

- Server status.
- Request count.
- Cache entries.
- Cache hits.
- Cache limit.

### 8.4 Fetch historical data

```bash
betatrader EURUSD M5
```

Fetches completed EURUSD M5 candles.

The output is saved in the default `data/` directory.

### 8.5 Specify a seed

```bash
betatrader EURUSD M5 --seed 100
```

Uses seed `100` when requesting data.

### 8.6 Specify a profile

```bash
betatrader EURUSD M5 --profile stressed
```

Uses the stressed ForexGen profile.

### 8.7 Fetch another market

```bash
betatrader GBPUSD M15
```

### 8.8 Fetch gold data

```bash
betatrader XAUUSD H1
```

### 8.9 Specify an output directory

```bash
betatrader EURUSD M5 --out ~/MarketData
```

### 8.10 Specify an exact filename

```bash
betatrader EURUSD M5 --file prices.csv
```

### 8.11 Export JSON

```bash
betatrader EURUSD M5 --format json
```

### 8.12 Use another API server

```bash
betatrader EURUSD M5 \
    --base-url http://192.168.1.10:8765
```

This is useful when the API is running on another machine in your local network.

---

## 9. Output Formats

BetaTrader CLI supports CSV and JSON.

### 9.1 CSV

Example:

```csv
time,open,high,low,close,volume
1796640000,1.0800,1.0810,1.0790,1.0805,1200
1796640300,1.0805,1.0820,1.0800,1.0815,1400
```

CSV is suitable for:

- Pandas.
- NumPy.
- Backtesting applications.
- Statistical analysis.
- Machine learning pipelines.
- Spreadsheet applications.

### 9.2 JSON

Example:

```json
[
  {
    "time": 1796640000,
    "open": 1.08,
    "high": 1.081,
    "low": 1.079,
    "close": 1.0805,
    "volume": 1200
  }
]
```

JSON is useful for:

- API integrations.
- Other Python applications.
- Automated processing.
- Data exchange.

### Timestamp format

The API returns timestamps as Unix timestamps.

These timestamps represent UTC time.

Convert them in Python:

```python
from datetime import datetime, timezone

timestamp = 1796640000

date = datetime.fromtimestamp(
    timestamp,
    tz=timezone.utc
)

print(date)
```

---

## 10. Live Monitoring

BetaTrader supports two live-data operations.

### 10.1 Fetch one live candle

```bash
betatrader EURUSD M5 --live
```

This retrieves the current developing candle.

The response contains:

- Candle timestamp.
- Open.
- High.
- Low.
- Current close.
- Current volume.
- Candle progress.

### 10.2 Continuous monitoring

```bash
betatrader EURUSD M5 --watch
```

The application repeatedly requests `/api/live`.

Specify a polling interval:

```bash
betatrader EURUSD M5 --watch --interval 2
```

This polls every two seconds.

Example terminal output:

```text
Monitoring EURUSD M5
API: http://127.0.0.1:8765

2026-12-07 16:20:00 UTC | O=1.08 H=1.081 L=1.079 C=1.0805 V=100.0 Progress=25.0%
2026-12-07 16:20:00 UTC | O=1.08 H=1.082 L=1.079 C=1.0815 V=200.0 Progress=35.0%
```

Press `Ctrl+C` to stop monitoring.

### Live data persistence

Watch mode automatically appends updates to a CSV or JSON file when monitoring.

Example:

```bash
betatrader EURUSD M5 \
    --watch \
    --interval 1 \
    --file live_prices.csv
```

This allows the developing candle to be recorded as it changes.

---

## 11. API Integration

BetaTrader CLI communicates with five API endpoints.

| Endpoint | HTTP method | Purpose |
|---|---|---|
| `/api/markets` | GET | Retrieve available markets |
| `/api/config` | GET | Retrieve configuration |
| `/api/status` | GET | Retrieve server status |
| `/api/history` | GET | Retrieve completed candles |
| `/api/live` | GET | Retrieve current developing candle |

### Historical request

```http
GET /api/history?market=EURUSD&timeframe=M5&seed=42&profile=typical
```

### Live request

```http
GET /api/live?market=EURUSD&timeframe=M5&seed=42&profile=typical
```

### Live response structure

```json
{
  "market": "EURUSD",
  "timeframe": "M5",
  "seed": 42,
  "profile": "typical",
  "date": "2026-12-07",
  "server_time": 1796640000,
  "local_time": "2026-12-07T16:20:00+00:00",
  "timezone": "UTC",
  "candle": {
    "time": 1796640000,
    "open": 1.08,
    "high": 1.081,
    "low": 1.079,
    "close": 1.0805
  },
  "volume": {
    "time": 1796640000,
    "value": 100.0
  },
  "progress": 0.25
}
```

The API response is converted into a normalized row before being exported.

---

## 12. Architecture

BetaTrader CLI uses a simple layered architecture.

```text
                  USER
                    |
                    v
             ARGUMENT PARSER
                    |
                    v
               MAIN LOGIC
                    |
          +---------+---------+
          |                   |
          v                   v
     API CLIENT          DATA PROCESSING
          |                   |
          v                   v
     FASTAPI SERVER       NORMALIZATION
          |                   |
          v                   v
      JSON RESPONSE       OUTPUT HANDLER
                              |
                    +---------+---------+
                    |         |         |
                    v         v         v
                   CSV       JSON     TERMINAL
```

### Main components

**BetaTraderAPI**

Responsible for HTTP communication with the API.

**Argument parser**

Processes command-line arguments and options.

**Data normalization**

Converts API responses into consistent records.

**Output handler**

Handles CSV and JSON serialization.

**Live monitor**

Repeatedly fetches and displays changing candle data.

The separation allows the API client to be reused independently of the CLI.

---

## 13. Limitations

The CLI inherits the capabilities and limitations of the underlying API.

### Historical data range

The current `/api/history` endpoint returns completed candles from the current UTC day only.

It does not support arbitrary historical date ranges.

### Data source

The API currently uses ForexGen for synthetic market data.

It does not retrieve actual broker prices.

### Live monitoring

The live endpoint interpolates the current candle from its generated source candle.

It is not a real-time broker price feed.

### Market availability

Supported markets are determined by the ForexGen installation used by the API.

### Timezone

The API uses UTC and a daily boundary of 00:00 UTC.

### Live monitoring persistence

Watch mode records successive changes to the developing candle. These are observations of one evolving candle, not independent completed candles.

---

## 14. Error Handling

The CLI handles common communication and data errors.

Examples include:

| Error | Possible cause |
|---|---|
| Cannot connect | API server is not running |
| HTTP 400 | Invalid market, timeframe, seed, or profile |
| HTTP 404 | No current candle exists, possibly due to market closure |
| Invalid JSON | Unexpected API response |
| Timeout | API did not respond within the configured timeout |
| Permission denied | Output directory cannot be written |

Example:

```text
betatrader: error: Cannot connect to API at http://127.0.0.1:8765
```

Start the server and retry.

---

## 15. Exit Codes

| Code | Meaning |
|---|---|
| `0` | Successful execution |
| `1` | API, connection, or processing error |
| `2` | No candles returned |

---

## 16. Future Improvements

Potential future extensions include:

### Historical range support

Extend the API and CLI to support:

```bash
betatrader EURUSD M5 \
    --start "2026-01-01" \
    --end "2026-02-01"
```

This requires corresponding changes to the API.

### Parquet export

Support efficient columnar storage for larger datasets.

### Multiple market retrieval

Allow several markets to be fetched in one command.

### Streaming

Replace repeated polling with WebSocket-based streaming.

### Data transformations

Add optional technical indicator calculations.

### Python library interface

Expose the API client as a reusable Python package:

```python
from betatrader import BetaTraderAPI

api = BetaTraderAPI(
    "http://127.0.0.1:8765"
)

data = api.history(
    market="EURUSD",
    timeframe="M5",
    seed=42,
    profile="typical",
)

print(data)
```

---

## License

MIT License.

---

**BetaTrader CLI — A lightweight interface for accessing and exporting BetaTrader market data.**
