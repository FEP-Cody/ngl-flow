# NGL flow from public data

U.S. propane and NGL imports by port and company, Texas gas plant liquids by buyer, and refinery propane and butane sales. One static page, built from free EIA and Texas Railroad Commission filings.

- `index.html` is generated. Edit `scripts/template.html`, then run `python3 scripts/build.py`.
- `.github/workflows/refresh.yml` checks for new data on the 5th and 20th of each month, rebuilds and commits. Run it any time from the Actions tab.
- To run it yourself: `pip install -r requirements.txt`, then `python3 scripts/update.py`.

Refinery buyers are for May 2025 only, read by hand from Form R-1, and do not refresh. Everything else does.
