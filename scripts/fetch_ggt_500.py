name: Update GGT 500 Data

on:
  schedule:
    - cron: "30 9 * * 1-5"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update-data:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install yfinance akshare pandas requests

      - name: Fetch GGT 500 constituents and real closes
        run: python scripts/fetch_ggt_500.py

      - name: Commit and push if data/ggt_500.json changed
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add data/ggt_500.json
          if git diff --staged --quiet; then
            echo "No changes to data/ggt_500.json"
          else
            git commit -m "Update data/ggt_500.json with verified GGT names and real closes"
            git push
          fi
