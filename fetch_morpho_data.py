"""
fetch_morpho_final.py
Run: python3 /Users/jay/Desktop/fetch_morpho_final.py
Requires: pip install requests pandas
"""

import requests
import pandas as pd
import os

MORPHO_API = "https://blue-api.morpho.org/graphql"

QUERY = """
{
  markets(first: 100) {
    items {
      uniqueKey
      lltv
      collateralAsset { symbol }
      loanAsset { symbol }
      state {
        supplyAssetsUsd
        borrowAssetsUsd
      }
    }
  }
}
"""

def morpho_lb(lltv):
    return min(0.15, (1/lltv - 1) * 0.30)

def fetch_markets():
    print("Fetching Morpho Blue markets...")
    r = requests.post(MORPHO_API, json={"query": QUERY}, timeout=20)
    markets = r.json()["data"]["markets"]["items"]
    print(f"  Got {len(markets)} markets\n")

    rows = []
    seen = set()
    for m in markets:
        uid = m["uniqueKey"]
        if uid in seen:
            continue
        seen.add(uid)

        lltv = float(m["lltv"]) / 1e18
        if lltv <= 0:
            continue

        lb       = morpho_lb(lltv)
        gap_bd   = 1 - lltv
        gap_star = 1 - lltv / (1 + lb)

        state      = m.get("state") or {}
        supply_usd = float(state.get("supplyAssetsUsd") or 0)
        borrow_usd = float(state.get("borrowAssetsUsd") or 0)
        collateral = (m.get("collateralAsset") or {}).get("symbol", "?")
        loan       = (m.get("loanAsset") or {}).get("symbol", "?")

        rows.append({
            "market":        f"{collateral}/{loan}",
            "lltv":          round(lltv, 4),
            "lb":            round(lb, 4),
            "gap_bd_pct":    round(gap_bd * 100, 2),
            "gap_star_pct":  round(gap_star * 100, 2),
            "supply_usd_M":  round(supply_usd / 1e6, 2),
            "borrow_usd_M":  round(borrow_usd / 1e6, 2),
        })

    df = pd.DataFrame(rows).sort_values("supply_usd_M", ascending=False)

    total_tvl = df["supply_usd_M"].sum()
    w_gap_bd  = (df["gap_bd_pct"] * df["supply_usd_M"]).sum() / total_tvl if total_tvl > 0 else 0

    print(df[["market","lltv","gap_bd_pct","gap_star_pct","supply_usd_M"]].head(20).to_string(index=False))

    print(f"\nTotal TVL:             ${total_tvl:,.0f}M")
    print(f"TVL-weighted gap_bd:   {w_gap_bd:.2f}%  (Aave v3: 17.50%)")

    vuln = df[df["gap_bd_pct"] < 10]
    print(f"\nVulnerable markets (gap_bd < 10%): {len(vuln)}")
    print(f"Vulnerable TVL: ${vuln['supply_usd_M'].sum():,.0f}M  ({vuln['supply_usd_M'].sum()/total_tvl*100:.1f}%)")

    may21_v = 40/6
    at_risk = df[df["gap_bd_pct"] < may21_v * 1.0]  # 60-min lag
    print(f"\nTVL where May-2021 crash + 60-min oracle lag triggers bad debt:")
    print(f"  ${at_risk['supply_usd_M'].sum():,.0f}M")

    # Save to Desktop
    save_path = os.path.expanduser("~/Desktop/morpho_markets.csv")
    df.to_csv(save_path, index=False)
    print(f"\nSaved to {save_path}")

if __name__ == "__main__":
    fetch_markets()
