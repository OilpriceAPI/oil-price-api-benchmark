#!/usr/bin/env node
/**
 * Oil Price API Benchmark — Node.js 20+ zero-dependency harness.
 * Runs against OilPriceAPI's keyless demo endpoint out of the box, plus
 * optional authenticated endpoints when OILPRICEAPI_KEY is set.
 */

const runs = Number(process.argv[2] || "5") || 5;
const targets = [
  {
    name: "OilPriceAPI (keyless demo)",
    url: "https://api.oilpriceapi.com/v1/demo/prices",
    headers: {},
    keyless: true,
  },
];

if (process.env.OILPRICEAPI_KEY) {
  targets.push({
    name: "OilPriceAPI (/v1/prices/latest batch)",
    url: "https://api.oilpriceapi.com/v1/prices/latest?by_code=BRENT_CRUDE_USD,WTI_USD&format=array",
    headers: { Authorization: `Token ${process.env.OILPRICEAPI_KEY}` },
    keyless: false,
  });
}

function median(nums) {
  if (!nums.length) return null;
  const s = [...nums].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return Number((s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2).toFixed(1));
}

for (const t of targets) {
  const times = [];
  let brent = null;
  let wti = null;
  let observedAt = null;
  for (let i = 0; i < runs; i++) {
    const t0 = performance.now();
    const res = await fetch(t.url, {
      headers: { Accept: "application/json", ...t.headers },
    });
    const elapsed = performance.now() - t0;
    if (res.ok) {
      times.push(elapsed);
      const body = await res.json();
      const list = Array.isArray(body?.data)
        ? body.data
        : Array.isArray(body?.data?.prices)
          ? body.data.prices
          : [];
      for (const row of list) {
        if (row.code === "BRENT_CRUDE_USD") {
          brent = row.price;
          observedAt = row.observed_at || row.updated_at || observedAt;
        }
        if (row.code === "WTI_USD") wti = row.price;
      }
    }
  }
  console.log(
    JSON.stringify(
      {
        measured_at_utc: new Date().toISOString(),
        provider: t.name,
        keyless: t.keyless,
        ok_runs: `${times.length}/${runs}`,
        p50_ms: median(times),
        brent_usd: brent,
        wti_usd: wti,
        observed_at: observedAt,
      },
      null,
      2,
    ),
  );
}
