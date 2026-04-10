# Oracle-Mediated Bad Debt in DeFi Lending

A velocity-based risk framework comparing Aave v3 and Morpho Blue.

**Author:** Gayatri Dittakavi | Columbia University QMSS

## Contents
- `lendingNSGD.pdf` — Full paper
- `fetch_aave_positions.py` — Fetches Aave v3 Ethereum reserve parameters
- `fetch_morpho_data.py` — Fetches live Morpho Blue market data
- `aave_reserves.csv` / `morpho_markets.csv` — Data used in analysis (April 2025)
- `chart1–7` — Figures from the paper

## Key Finding
Morpho's GMORPHO/cbBTC market ($13.2B TVL) has a bad debt buffer (gap_bd) of 2.0% vs
Aave v3's 17.5% for WETH — a 9.5× difference. At May 2021 crash speed, bad debt triggers
at just 18 minutes of oracle lag in Morpho vs 158 minutes in Aave.
