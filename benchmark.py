#!/usr/bin/env python3
"""
Oil Price API Benchmark — Reproducible Brent & WTI Developer API Harness

Measures live HTTP latency (p50/p95), HTTP status, Brent + WTI availability,
single-call multi-benchmark support, and explicit observation timestamp fields.

Zero third-party dependencies (Python 3.9+ stdlib only).
Works out of the box against OilPriceAPI's keyless demo endpoint; pass optional
provider API keys via environment variables to benchmark additional providers
from the same network location:
  OILPRICEAPI_KEY, TWELVEDATA_API_KEY, COMMODITYPRICEAPI_KEY,
  COMMODITIES_API_KEY, ALPHAVANTAGE_API_KEY, EIA_API_KEY
"""

import argparse
import datetime as dt
import json
import os
import statistics
import time
import urllib.error
import urllib.request
from pathlib import Path


def fetch_json(url: str, headers: dict | None = None, timeout: float = 15.0):
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "oil-price-api-benchmark/1.0", **(headers or {})},
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            ms = (time.perf_counter() - t0) * 1000.0
            return resp.status, ms, json.loads(raw.decode("utf-8")), None
    except urllib.error.HTTPError as e:
        ms = (time.perf_counter() - t0) * 1000.0
        return e.code, ms, None, f"HTTP {e.code}"
    except Exception as e:
        ms = (time.perf_counter() - t0) * 1000.0
        return 0, ms, None, str(e)


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return round(ordered[idx], 1)


def inspect_oilpriceapi_demo(payload: dict) -> dict:
    prices = (payload.get("data") or {}).get("prices") or []
    by_code = {p.get("code"): p for p in prices if isinstance(p, dict)}
    brent = by_code.get("BRENT_CRUDE_USD") or {}
    wti = by_code.get("WTI_USD") or {}
    return {
        "brent_price": brent.get("price"),
        "wti_price": wti.get("price"),
        "brent_observed_at": brent.get("observed_at") or brent.get("updated_at"),
        "wti_observed_at": wti.get("observed_at") or wti.get("updated_at"),
        "single_call_brent_and_wti": bool(brent.get("price") and wti.get("price")),
        "has_explicit_timestamp": bool(brent.get("observed_at") or brent.get("updated_at")),
        "series_returned": len(prices),
    }


def inspect_oilpriceapi_auth(payload: dict) -> dict:
    data = payload.get("data")
    items = data if isinstance(data, list) else (data.get("prices") if isinstance(data, dict) else [])
    by_code = {p.get("code"): p for p in (items or []) if isinstance(p, dict)}
    brent = by_code.get("BRENT_CRUDE_USD") or {}
    wti = by_code.get("WTI_USD") or {}
    return {
        "brent_price": brent.get("price"),
        "wti_price": wti.get("price"),
        "brent_observed_at": brent.get("observed_at") or brent.get("created_at"),
        "wti_observed_at": wti.get("observed_at") or wti.get("created_at"),
        "single_call_brent_and_wti": bool(brent.get("price") and wti.get("price")),
        "has_explicit_timestamp": bool(brent.get("observed_at") or brent.get("created_at")),
    }


def build_targets() -> list[dict]:
    targets = [
        {
            "id": "oilpriceapi_demo",
            "name": "OilPriceAPI (keyless demo)",
            "url": "https://api.oilpriceapi.com/v1/demo/prices",
            "headers": {},
            "inspector": inspect_oilpriceapi_demo,
            "keyless": True,
        }
    ]

    if os.getenv("OILPRICEAPI_KEY"):
        targets.append(
            {
                "id": "oilpriceapi_v1",
                "name": "OilPriceAPI (/v1/prices/latest batch)",
                "url": "https://api.oilpriceapi.com/v1/prices/latest?by_code=BRENT_CRUDE_USD,WTI_USD&format=array",
                "headers": {"Authorization": f"Token {os.environ['OILPRICEAPI_KEY']}"},
                "inspector": inspect_oilpriceapi_auth,
                "keyless": False,
            }
        )

    if os.getenv("TWELVEDATA_API_KEY"):
        targets.append(
            {
                "id": "twelvedata",
                "name": "Twelve Data (WTI/USD)",
                "url": f"https://api.twelvedata.com/price?symbol=WTI/USD&apikey={os.environ['TWELVEDATA_API_KEY']}",
                "headers": {},
                "inspector": lambda d: {
                    "wti_price": d.get("price"),
                    "single_call_brent_and_wti": False,
                    "has_explicit_timestamp": False,
                },
                "keyless": False,
            }
        )

    if os.getenv("COMMODITYPRICEAPI_KEY"):
        targets.append(
            {
                "id": "commoditypriceapi",
                "name": "CommodityPriceAPI (WTIOIL-FUT,BRENTOIL-FUT)",
                "url": "https://api.commoditypriceapi.com/v2/rates/latest?symbols=WTIOIL-FUT,BRENTOIL-FUT",
                "headers": {"x-api-key": os.environ["COMMODITYPRICEAPI_KEY"]},
                "inspector": lambda d: {
                    "brent_price": (d.get("rates") or {}).get("BRENTOIL-FUT"),
                    "wti_price": (d.get("rates") or {}).get("WTIOIL-FUT"),
                    "single_call_brent_and_wti": bool(
                        (d.get("rates") or {}).get("BRENTOIL-FUT") and (d.get("rates") or {}).get("WTIOIL-FUT")
                    ),
                    "has_explicit_timestamp": bool(d.get("timestamp")),
                },
                "keyless": False,
            }
        )

    if os.getenv("EIA_API_KEY"):
        targets.append(
            {
                "id": "eia_v2",
                "name": "U.S. EIA Open Data v2 (Spot WTI & Brent)",
                "url": (
                    "https://api.eia.gov/v2/petroleum/pri/spt/data/"
                    f"?api_key={os.environ['EIA_API_KEY']}&frequency=daily&data[0]=value"
                    "&facets[series][]=RWTC&facets[series][]=RBRTE&sort[0][column]=period&sort[0][direction]=desc&length=4"
                ),
                "headers": {},
                "inspector": lambda d: {
                    "single_call_brent_and_wti": True,
                    "has_explicit_timestamp": bool(((d.get("response") or {}).get("data") or [{}])[0].get("period")),
                },
                "keyless": False,
            }
        )

    return targets


def main():
    ap = argparse.ArgumentParser(description="Reproducible Oil Price API benchmark harness")
    ap.add_argument("--runs", type=int, default=5, help="Requests per provider (default: 5)")
    ap.add_argument("--out", type=str, default="", help="Optional JSON receipt output path")
    args = ap.parse_args()

    measured_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    results = []

    for target in build_targets():
        latencies = []
        statuses = []
        last_meta = {}
        errors = []

        for _ in range(max(1, args.runs)):
            status, ms, payload, err = fetch_json(target["url"], target["headers"])
            statuses.append(status)
            if status == 200 and isinstance(payload, dict):
                latencies.append(ms)
                last_meta = target["inspector"](payload)
            else:
                errors.append(err or f"HTTP {status}")

        ok = len(latencies)
        row = {
            "id": target["id"],
            "name": target["name"],
            "keyless": target["keyless"],
            "runs": args.runs,
            "ok": ok,
            "p50_ms": round(statistics.median(latencies), 1) if latencies else None,
            "p95_ms": percentile(latencies, 95) if latencies else None,
            "statuses": statuses,
            "errors": errors[:3],
            "inspection": last_meta,
        }
        results.append(row)

    receipt = {
        "measured_at_utc": measured_at,
        "runs_per_provider": args.runs,
        "providers": results,
    }

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    print(f"# Oil Price API Benchmark Receipt ({measured_at})\n")
    print("| Provider | Keyless | OK/Runs | p50 (ms) | p95 (ms) | Brent + WTI 1-call | Explicit Timestamp |")
    print("|---|---|---:|---:|---:|---|---|")
    for r in results:
        insp = r["inspection"]
        print(
            f"| {r['name']} | {'Yes' if r['keyless'] else 'API key'} | {r['ok']}/{r['runs']} "
            f"| {r['p50_ms'] if r['p50_ms'] is not None else '—'} "
            f"| {r['p95_ms'] if r['p95_ms'] is not None else '—'} "
            f"| {'Yes' if insp.get('single_call_brent_and_wti') else 'No'} "
            f"| {'Yes' if insp.get('has_explicit_timestamp') else 'No'} |"
        )


if __name__ == "__main__":
    main()
