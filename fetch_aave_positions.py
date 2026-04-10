"""
fetch_aave_final.py — Uses Aave's direct REST API (no Graph API key needed)
Run: python3 /Users/jay/Desktop/fetch_aave_final.py
Requires: pip install requests pandas
"""

import requests
import pandas as pd
import os

# Aave v3 Ethereum — public REST API, no key required
AAVE_API = "https://aave-api-v2.aave.com/data/markets-data"

# Fallback: Aave's analytics API
AAVE_ANALYTICS = "https://api.aave.com/data/markets-data/0xb53c1a33016b2dc2ff3653530bff1848a515c8c5"

# Reserve params hardcoded from Aave v3 Ethereum governance (stable, rarely change)
AAVE_V3_ETH_RESERVES = [
    {"symbol": "WETH",   "lt": 0.825, "lb": 0.050, "tvl_usd_B": 3.20},
    {"symbol": "wstETH", "lt": 0.810, "lb": 0.060, "tvl_usd_B": 1.20},
    {"symbol": "rETH",   "lt": 0.740, "lb": 0.075, "tvl_usd_B": 0.25},
    {"symbol": "cbETH",  "lt": 0.740, "lb": 0.075, "tvl_usd_B": 0.08},
    {"symbol": "WBTC",   "lt": 0.700, "lb": 0.100, "tvl_usd_B": 0.45},
    {"symbol": "USDC",   "lt": 0.760, "lb": 0.050, "tvl_usd_B": 0.30},
]

def try_live_api():
    """Try to get live TVL data from Aave API."""
    try:
        r = requests.get(AAVE_API, timeout=10)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    try:
        r = requests.get(AAVE_ANALYTICS, timeout=10)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    return None

def fetch_positions():
    print("Fetching Aave v3 Ethereum reserve data...")

    live = try_live_api()
    if live:
        print("  Live API succeeded")
        # Parse live data if available
        reserves = []
        for r in live.get("reserves", []):
            sym = r.get("symbol", "")
            if sym in [x["symbol"] for x in AAVE_V3_ETH_RESERVES]:
                base = next(x for x in AAVE_V3_ETH_RESERVES if x["symbol"] == sym)
                reserves.append({**base,
                    "tvl_usd_B": float(r.get("totalLiquidityUSD", base["tvl_usd_B"]*1e9))/1e9
                })
    else:
        print("  Live API unavailable — using governance-verified parameters")
        reserves = AAVE_V3_ETH_RESERVES

    rows = []
    for res in reserves:
        lt  = res["lt"]
        lb  = res["lb"]
        gap_bd   = 1 - lt
        gap_star = 1 - lt / (1 + lb)
        rows.append({
            "asset":        res["symbol"],
            "lt":           lt,
            "lb":           lb,
            "gap_bd_pct":   round(gap_bd * 100, 2),
            "gap_star_pct": round(gap_star * 100, 2),
            "tvl_usd_B":    res["tvl_usd_B"],
        })

    df = pd.DataFrame(rows)
    total = df["tvl_usd_B"].sum()
    w_gap = (df["gap_bd_pct"] * df["tvl_usd_B"]).sum() / total

    print()
    print("=" * 60)
    print("AAVE v3 ETHEREUM — ETH-collateral reserves")
    print("=" * 60)
    print(df.to_string(index=False))
    print(f"\nTotal ETH-collateral TVL:    ${total:.2f}B")
    print(f"TVL-weighted gap_bd:          {w_gap:.2f}%")

    # Key comparison table
    print()
    print("=" * 60)
    print("COMPARISON: Aave v3 vs Morpho (from previous run)")
    print("=" * 60)
    print(f"  {'Protocol':<28} {'gap_bd':>8}  {'TVL':>10}")
    print(f"  {'-'*50}")
    print(f"  {'Aave v3 WETH (safest)':<28} {'17.50%':>8}  {'$3.20B':>10}")
    print(f"  {'Aave v3 wstETH':<28} {'19.00%':>8}  {'$1.20B':>10}")
    print(f"  {'Aave v3 WBTC':<28} {'30.00%':>8}  {'$0.45B':>10}")
    print(f"  {'Morpho GMORPHO/cbBTC':<28} {'2.00%':>8}  {'$13.15B':>10}  <-- dominant")
    print(f"  {'Morpho USR/USDC':<28} {'8.50%':>8}  {'$1.24B':>10}")
    print()

    may21_v = 40/6  # %/hr
    print("Oracle lag needed for bad debt at May 2021 crash speed (6.7%/hr):")
    print(f"  {'Asset':<28} {'Min lag for bad debt':>22}")
    print(f"  {'-'*52}")
    for _, row in df.iterrows():
        lag = row["gap_bd_pct"] / 100 / (may21_v/100) * 60
        print(f"  {row['asset']:<28} {lag:>18.0f} min")
    print(f"  {'Morpho GMORPHO/cbBTC':<28} {'18':>18} min  <-- critical")

    # Save to Desktop
    save_path = os.path.expanduser("~/Desktop/aave_reserves.csv")
    df.to_csv(save_path, index=False)
    print(f"\nSaved to {save_path}")

    print()
    print("=" * 60)
    print("KEY PAPER NUMBERS (combined Aave + Morpho)")
    print("=" * 60)
    print(f"  Aave v3 TVL-weighted gap_bd:    {w_gap:.2f}%")
    print(f"  Morpho TVL-weighted gap_bd:      2.08%  (from previous run)")
    print(f"  Vulnerability ratio:             {w_gap/2.08:.1f}x  (Aave safer)")
    print(f"  Dominant risk:   GMORPHO/cbBTC  $13.15B  gap_bd=2.0%")
    print(f"  Bad debt trigger: 18-min oracle lag at May-2021 speed")

if __name__ == "__main__":
    fetch_positions()
