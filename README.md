# A08 · FX Exposure and Hedging Report

**Desk decision:** reconcile a fictional EUR-based desk's signed near/far exposures and see how different frictionless overlay sizes affect historical stress sensitivity. This demonstrates analytical reporting, not an executable hedge or recommendation.

- Open `index.html` after `python run.py` (Python 3.10+). Inputs are a frozen official ECB daily USD/EUR, GBP/EUR and JPY/EUR extract (2023–2024), and fictional `demo_positions.csv`. Replay with `python run.py --refresh`, or use `--source PATH`.
- Each spot quote is foreign currency per EUR. Convert by dividing local notional by the quote. Net within the same currency and settlement bucket only; preserve gross receivables and payables in the exposure export.
- Historical scenarios use a common start fixing; the near and far shocks are 20 and 60 observed fixings ahead respectively. Apply each ratio to the 31 December 2024 baseline. These are relative historical moves, not future predictions. Windows overlap.
- Model offsets of 0%, 50%, 75%, and 100% of signed net exposures. This assumes perfect matching with zero carry and transaction costs; the 100% row should be zero sensitivity, not zero economics. No executable forward, forward points, collateral pricing, position suggestion or hedge recommendation.
- ECB reference rates are for informational use. Source: European Central Bank; direct reference observations are faithfully transcribed. Portfolio metrics and rebased chart are independent transformations. See ECB attribution and terms in `provenance.json`.
- Verification: `python -m unittest -v`.

Optional interaction tests: `node check_dashboard.mjs` checks embedded JavaScript locally; `python browser_test.py` also checks desktop and mobile rendering after installing Playwright and Chromium.
