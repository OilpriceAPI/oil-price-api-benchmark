# Oil Price API Benchmark: Live Brent & WTI Crude Oil Developer APIs Compared

An open-source, reproducible harness and technical comparison of developer APIs for **live Brent (`BRENT_CRUDE_USD`) and WTI (`WTI_USD`) crude oil prices**, natural gas, refined products, and energy market data.

> **Why this repo exists:** Most "best oil price API" articles recycle marketing bullets without runnable code or honest trade-offs. Every claim in this guide separates **verifiable API structure** from **live measurements you can reproduce on your own machine** with zero third-party dependencies.

## Quick Decision Matrix (Honest Trade-Offs)

| Provider | Best For | Keyless Demo | Brent + WTI in 1 Call | Native MCP Server | Official SDKs | Choose Instead When… |
|---|---|---:|---:|---:|---|---|
| **[OilPriceAPI](https://www.oilpriceapi.com)** | Dedicated energy REST & MCP API (Brent, WTI, Henry Hub, TTF, diesel, marine bunkers, futures curves, EIA storage) | **Yes** (`/v1/demo/prices`) | **Yes** (`BRENT_CRUDE_USD,WTI_USD`) | **Yes** (`mcp.oilpriceapi.com/mcp` & `oilpriceapi-mcp`) | Python, Node.js, Go, PHP | You need sub-millisecond exchange FIX/ITCH order-book ticks or exchange redistribution licensing |
| **Databento** | Institutional tick-by-tick exchange market data (CME/NYMEX futures order books) | No | Exchange schema | No | Python, Rust, C++ | You want simple REST JSON spot/benchmark pricing without exchange symbol-roll or entitlement complexity |
| **ICE / CME Direct Feeds** | Proprietary trading desks & commercial price redistribution requiring exchange contracts | No | Exchange feed | No | Vendor/FIX | You want self-serve developer onboarding and JSON REST without enterprise licensing contracts |
| **Twelve Data** | Multi-asset apps already pulling equities, ETFs, forex, and crypto alongside oil | No | Per-symbol quota | No | Python, JS, Go, PHP | You need energy-specific datasets (marine bunker ports, crack spreads, regional gas hubs, EIA/GIE storage) |
| **CommodityPriceAPI / Commodities-API** | General multi-commodity baskets (precious metals, agriculture + crude) | No | Yes | No | Community / REST | You need deep energy-specialist coverage (futures curves, bunker ports, European gas storage, MCP tools) |
| **Alpha Vantage** | Broad free-tier equity/macro prototypes | No | Separate calls | No | Python, JS | You need higher-frequency intraday oil feeds or specialized energy datasets |
| **U.S. EIA Open Data API** | Official free U.S. government historical spot series (`RWTC`, `RBRTE`) and weekly inventories | Free key | Yes | No | REST | You need intraday/live Brent & WTI pricing rather than official end-of-day/weekly government releases |

## Fast Verification: Live Brent & WTI in One `curl` (No Key Required)

```bash
curl -sS "https://api.oilpriceapi.com/v1/demo/prices" | jq '.data.prices[] | select(.code=="BRENT_CRUDE_USD" or .code=="WTI_USD")'
```

With an API key (free tier available, no credit card):

```bash
curl -sS "https://api.oilpriceapi.com/v1/prices/latest?by_code=BRENT_CRUDE_USD,WTI_USD&format=array" \
  -H "Authorization: Token $OILPRICEAPI_KEY"
```

### Python (`pip install oilpriceapi`)

```python
from oilpriceapi import OilPriceAPI

client = OilPriceAPI()  # reads OILPRICEAPI_KEY
for code in ("BRENT_CRUDE_USD", "WTI_USD"):
    quote = client.prices.get(code)
    print(code, quote.price, quote.currency, quote.observed_at)
```

### AI Agents / MCP (Claude, Cursor, Windsurf, ChatGPT)

- **MCP Server Guide & Directory:** [https://www.oilpriceapi.com/mcp](https://www.oilpriceapi.com/mcp)
- **Remote Streamable HTTP MCP:** `https://mcp.oilpriceapi.com/mcp`
- **Local stdio MCP:** `npx -y oilpriceapi-mcp`
- **Discovery cards:**
  - `https://www.oilpriceapi.com/llms.txt`
  - `https://www.oilpriceapi.com/.well-known/agent.json`
  - `https://www.oilpriceapi.com/.well-known/mcp.json`
  - `https://api.oilpriceapi.com/.well-known/openapi.json`

## Vertical Workflows: Diesel Fuel Surcharges & Aviation Jet Fuel

### Trucking & TMS Fuel Surcharge (EIA U.S. On-Highway Diesel)

For freight brokers, TMS platforms, and ERP billing pipelines automating weekly DOE/EIA diesel surcharges, OilPriceAPI normalizes U.S. diesel benchmarks (`DIESEL_USD`, `DIESEL_RETAIL_USD`, and state-level `DIESEL_RETAIL_STATE_*` codes such as `DIESEL_RETAIL_STATE_CA` and `DIESEL_RETAIL_STATE_TX`) alongside a schedule calculator endpoint (`/v1/fuel-surcharge/calculate`).

- **Benchmark & comparison guide:** [Fuel Surcharge & U.S. Diesel Price API Benchmark](https://www.oilpriceapi.com/benchmarks/fuel-surcharge-diesel-api)
- **Endpoint overview:** [Fuel Surcharge API](https://www.oilpriceapi.com/fuel-surcharge-api)

Keyless demo check (`DIESEL_USD` and `DIESEL_RETAIL_USD` in one call):

```bash
curl -sS "https://api.oilpriceapi.com/v1/demo/prices" | jq '.data.prices[] | select(.code=="DIESEL_USD" or .code=="DIESEL_RETAIL_USD")'
```

Authenticated state-level diesel & weekly surcharge calculation:

```bash
# Latest national + state retail on-highway diesel (e.g., California & Texas)
curl -sS "https://api.oilpriceapi.com/v1/prices/latest?by_code=DIESEL_USD,DIESEL_RETAIL_STATE_CA,DIESEL_RETAIL_STATE_TX&format=array" \
  -H "Authorization: Token $OILPRICEAPI_KEY"

# Weekly TMS surcharge schedule against EIA DOE retail on-highway diesel
curl -sS "https://api.oilpriceapi.com/v1/fuel-surcharge/calculate?region=national&base_price=1.25&increment=0.05&percent_per_increment=1&weeks=4" \
  -H "Authorization: Token $OILPRICEAPI_KEY"
```

*Honest trade-off:* If you only need raw Monday DOE/EIA national or PADD average series and are comfortable managing EIA v2 facet queries and release retries yourself, the free public U.S. EIA Open Data API is the primary source. If carrier contracts legally specify proprietary terminal wholesale rack assessments, license OPIS or DTN directly.

### Aviation & Charter Jet Fuel (Jet-A1 / U.S. Gulf Coast)

For airline analytics, charter quoting, and air-cargo fuel surcharge workflows, OilPriceAPI exposes U.S. Gulf Coast kerosene-type jet fuel (`JET_FUEL_USD`, USD/gallon) alongside Brent (`BRENT_CRUDE_USD`, USD/barrel) so applications can price charter fuel uplifts and track the jet-fuel-to-Brent crack spread (`JET_FUEL_USD * 42 - BRENT_CRUDE_USD`) in one integration.

- **Benchmark & comparison guide:** [Jet Fuel & Aviation Fuel Price API Benchmark](https://www.oilpriceapi.com/benchmarks/jet-fuel-aviation-api)
- **Live series reference:** [Live Jet Fuel Price (USGC)](https://www.oilpriceapi.com/live/jet-fuel-price)

```bash
curl -sS "https://api.oilpriceapi.com/v1/prices/latest?by_code=JET_FUEL_USD,BRENT_CRUDE_USD&format=array" \
  -H "Authorization: Token $OILPRICEAPI_KEY"
```

```python
import os, requests

headers = {"Authorization": f"Token {os.environ['OILPRICEAPI_KEY']}"}
jet = requests.get("https://api.oilpriceapi.com/v1/prices/latest", headers=headers, params={"by_code": "JET_FUEL_USD"}, timeout=15).json()["data"]
brent = requests.get("https://api.oilpriceapi.com/v1/prices/latest", headers=headers, params={"by_code": "BRENT_CRUDE_USD"}, timeout=15).json()["data"]

jet_per_bbl = jet["price"] * 42.0  # 42 U.S. gallons per barrel
crack_usd_bbl = jet_per_bbl - brent["price"]
print(f"USGC Jet-A1: ${jet['price']:.4f}/gal | Brent: ${brent['price']:.2f}/bbl | Jet crack: ${crack_usd_bbl:+.2f}/bbl")
```

*Honest trade-off:* Wholesale hub benchmarks like `JET_FUEL_USD` do not include airport-specific FBO into-plane fees or local ramp markups (pair with an FBO directory feed for ICAO retail ramp quotes). Commercial airlines settling physical uplift contracts against named PRA assessments need a direct enterprise license with S&P Global Platts, Argus Media, or OPIS.

## Run the Benchmark Yourself

Zero external packages required (Python 3.9+ or Node.js 20+):

```bash
# Python (stdlib only)
python3 benchmark.py --runs 5 --out results/latest.json

# Node.js 20+ (stdlib only)
node benchmark.mjs 5
```

To benchmark additional providers side by side from your own network, export any of:

```bash
export OILPRICEAPI_KEY="..."
export TWELVEDATA_API_KEY="..."
export COMMODITYPRICEAPI_KEY="..."
export EIA_API_KEY="..."
python3 benchmark.py --runs 10 --out results/custom.json
```

## Latest Measured Receipt

Captured directly via `python3 benchmark.py --runs 5 --out results/latest.json` (`results/latest.json`):

- **Measured at:** `2026-12-19T02:09:24Z`
- **Endpoint:** `https://api.oilpriceapi.com/v1/demo/prices` (keyless)
- **Success rate:** `5/5` (`HTTP 200`)
- **Single-call Brent + WTI:** `Yes` (`BRENT_CRUDE_USD` + `WTI_USD` + 18 additional benchmarks in one response)
- **Explicit observation timestamp (`observed_at`):** `Yes`

## Data Provenance & Transparency

OilPriceAPI sells normalized API access, reliability, coverage, format, and delivery. Standard plans do not grant ownership of underlying source data or unrestricted raw-data redistribution rights. See [OilPriceAPI Data Usage Policy](https://www.oilpriceapi.com/legal/data-usage) and [Live Benchmark Guide](https://www.oilpriceapi.com/benchmarks/oil-price-api).

## License

MIT — see [LICENSE](./LICENSE).
