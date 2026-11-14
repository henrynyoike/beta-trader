# beta--trader

<<<<<<< HEAD
A market simulator and API that uses ForexGen
=======
**A lightweight Python-based live market plotting and price-access application powered by ForexGen.**

BetaTrader provides a graphical interface for viewing generated financial market data and accessing live-updating prices through a parameter-driven API.

The application uses **ForexGen** as its market data source and a **FastAPI** backend to provide historical candles and continuously changing current-candle prices. The GUI displays the market data visually, allowing users to monitor price movements across supported markets and timeframes.

> **Project status:** Live plotting and price access. Technical analysis, indicators, strategy evaluation, and automated trading are not currently implemented.

---

## Features

- **Multi-market access:** Retrieve any market supported by ForexGen.
- **Configurable timeframes:** Select different candle intervals.
- **Seed-based generation:** Reproduce generated market data using a specified integer seed.
- **Market profiles:** Choose between `typical`, `calm_aug2026`, and `stressed`.
- **Historical candle access:** Retrieve completed OHLCV candles for the current UTC day.
- **Live price access:** Retrieve the current evolving candle and its latest interpolated price.
- **Live plotting:** Display price movements through the graphical interface.
- **UTC-based generation:** Daily data generation follows a consistent UTC midnight boundary.
- **API caching:** Cache generated daily datasets to reduce repeated generation work.

## Architecture

BetaTrader uses a simple separation between data generation, API access, and visualization.

```text
              ForexGen
                 |
                 v
          FastAPI Backend
                 |
          +------+------+
          |             |
          v             v
     Historical       Live Price
       Candles          Access
          |             |
          +------+------+
                 |
                 v
           BetaTrader GUI
                 |
                 v
          Live Market Plot
```

### Components

| Component | Responsibility |
|---|---|
| ForexGen | Generates synthetic market data |
| FastAPI | Provides market data through HTTP endpoints |
| BetaTrader GUI | Displays market prices and candle movements |
| Lightweight Charts | Provides candlestick chart visualization |

## Technology Stack

- Python
- FastAPI
- Uvicorn
- ForexGen
- Lightweight Charts
- NumPy
- pandas

## Market Data

BetaTrader uses ForexGen to generate synthetic OHLCV market data.

Each candle contains:

| Field | Description |
|---|---|
| `time` | Unix timestamp in seconds |
| `open` | Opening price |
| `high` | Highest price |
| `low` | Lowest price |
| `close` | Closing or current price |
| `volume` | Generated trading volume |

The API returns prices as floating-point values, preserving their available precision.

### Deterministic generation

Market data is generated using four primary parameters:

- `market`: The requested ForexGen market.
- `timeframe`: The candle interval.
- `seed`: An integer used to reproduce the generated data.
- `profile`: The selected generation profile.

The API generates a complete day's data using a UTC-based daily boundary.

**Daily generation boundary:** `00:00 UTC`

Repeated requests using the same parameters and UTC date access the same generated daily dataset.

### Supported timeframes

The API supports:

| Timeframe | Interval |
|---|---|
| M1 | 1 minute |
| M5 | 5 minutes |
| M15 | 15 minutes |
| M30 | 30 minutes |
| H1 | 1 hour |
| H4 | 4 hours |
| D1 | 1 day |
| W1 | 1 week |

The API also validates timeframe formats and rejects unsupported intervals.

### Market profiles

| Profile | Description |
|---|---|
| `typical` | Standard generation profile |
| `calm_aug2026` | Calm generation profile |
| `stressed` | Stressed generation profile |

---

## API Documentation

The backend exposes a REST API through FastAPI.

### Running the API

```bash
python live_api.py
```

Default server address:

```text
http://127.0.0.1:8765
```

Interactive API documentation:

```text
http://127.0.0.1:8765/docs
```

### Available endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | API information |
| `/api/markets` | GET | Retrieve available markets |
| `/api/config` | GET | Retrieve API configuration |
| `/api/history` | GET | Retrieve completed candles |
| `/api/live` | GET | Retrieve the current live candle and price |
| `/api/status` | GET | Retrieve server and cache statistics |

### 1. Available markets

```http
GET /api/markets
```

Returns the markets currently supported by ForexGen.

Example:

```bash
curl http://127.0.0.1:8765/api/markets
```

### 2. API configuration

```http
GET /api/config
```

Returns configuration information, including:

- Default timeframe
- Default generation profile
- Supported profiles
- Supported timeframes
- Timezone
- Daily generation boundary
- Cache limit

Example:

```bash
curl http://127.0.0.1:8765/api/config
```

### 3. Historical candles

```http
GET /api/history
```

Required parameters:

| Parameter | Description |
|---|---|
| `market` | Market symbol |
| `timeframe` | Candle interval |
| `seed` | Generation seed |

Optional parameter:

| Parameter | Default |
|---|---|
| `profile` | `typical` |

Example:

```bash
curl "http://127.0.0.1:8765/api/history?market=EURUSD&timeframe=M5&seed=42"
```

The endpoint returns completed candles for the current UTC day. It does not include the currently forming candle.

### 4. Live price access

```http
GET /api/live
```

Required parameters:

| Parameter | Description |
|---|---|
| `market` | Market symbol |
| `timeframe` | Candle interval |
| `seed` | Generation seed |

Optional parameter:

| Parameter | Default |
|---|---|
| `profile` | `typical` |

Example:

```bash
curl "http://127.0.0.1:8765/api/live?market=EURUSD&timeframe=M5&seed=42"
```

The endpoint returns the current candle state, including:

- Current candle timestamp
- Opening price
- Current high
- Current low
- Current interpolated price
- Volume progress
- Candle progress
- Server timestamp
- UTC date and time

The current price is calculated by interpolating along a deterministic path through the generated candle's OHLC values. The path depends on whether the generated candle is bullish or bearish.

The endpoint therefore provides an evolving synthetic candle price, not an independently generated real-time market tick.

### 5. API status

```http
GET /api/status
```

Returns:

- Server status
- Request count
- Cache entries
- Cache hits
- Cache capacity
- Data source
- Timezone

Example:

```bash
curl http://127.0.0.1:8765/api/status
```

---

## GUI

The BetaTrader graphical interface provides access to the market data exposed by the API.

Its current purpose is to:

- View market candlesticks.
- Observe live price movements.
- Access the current market price.
- Display historical and currently forming candles.
- View market data at the selected timeframe.

The GUI is focused on visualization and price access. It does not currently provide technical analysis, trading signals, backtesting, automated execution, or portfolio management.

## Project Scope

BetaTrader is currently focused on building a lightweight market data visualization application.

The current implementation covers:

1. Synthetic market data generation through ForexGen.
2. Parameter-driven historical data retrieval.
3. Current-candle price interpolation.
4. API-based market data access.
5. Graphical live market plotting.

Future functionality can be introduced independently without changing the current purpose of the application.

## Important Notes

- BetaTrader uses synthetic market data generated by ForexGen.
- Prices are not sourced from a live financial exchange or broker.
- The live endpoint interpolates prices within a generated candle; it does not represent actual exchange ticks.
- The API uses UTC for its daily generation boundary and timestamps.
- A market closure or missing current interval can result in a `404` response when no corresponding generated candle exists.
- The application is intended for market data visualization and experimentation, not real-money trading.

## Author

**Henry Ndirangu Nyoike**

- GitHub: [henrynyoike](https://github.com/henrynyoike)
- Portfolio: [henrynyoike.github.io](https://henrynyoike.github.io/)
- LinkedIn: [Henry Nyoike](https://www.linkedin.com/in/henry-nyoike-a56b54379/)
- Email: henrynyoikedev@gmail.com

---

**BetaTrader — Synthetic market data, live price access, and lightweight visualization.**
>>>>>>> 3a74421 (Changed the README)
