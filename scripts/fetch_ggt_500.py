import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

try:
    import akshare as ak
except Exception:
    ak = None


def normalize_hk_code(raw_code: str) -> str:
    digits = re.sub(r"\D", "", str(raw_code or ""))
    if not digits:
        return ""
    return digits.zfill(5)


def to_yahoo_ticker(code5: str) -> str:
    num = int(code5)
    if num < 10000:
        return f"{str(num).zfill(4)}.HK"
    return f"{code5}.HK"


def fetch_ggt_from_akshare(limit: int = 550) -> list[dict]:
    if ak is None:
        return []
    try:
        df = ak.stock_hk_ggt_components_em()
        if df is None or df.empty:
            return []
        code_col = next((c for c in df.columns if "代號" in str(c) or "代码" in str(c) or "code" in str(c).lower()), df.columns[0])
        name_col = next((c for c in df.columns if "名稱" in str(c) or "名称" in str(c) or "name" in str(c).lower()), df.columns[1])

        seen = set()
        items = []
        for _, row in df.iterrows():
            code5 = normalize_hk_code(row[code_col])
            name = str(row[name_col] or "").strip()
            if not code5 or not name or code5 in seen:
                continue
            seen.add(code5)
            items.append({"code": code5, "symbol": f"HKEX:{code5}", "name": name})
            if len(items) >= limit:
                break
        return items
    except Exception as exc:
        print(f"[WARN] akshare GGT list failed: {exc}")
        return []


def fetch_ggt_from_hkex(limit: int = 550) -> list[dict]:
    urls = [
        "https://www.hkex.com.hk/chi/csm/DailyStat/data_tab_daily_c.js",
        "https://www.hkex.com.hk/eng/csm/DailyStat/data_tab_daily_e.js",
    ]
    headers = {"User-Agent": "Mozilla/5.0"}
    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=20)
            if resp.status_code != 200:
                continue
            text = resp.text
            matches = re.findall(r'\[\s*"(\d{5})"\s*,\s*"([^"]+)"', text)
            seen = set()
            items = []
            for code5, raw_name in matches:
                name = raw_name.encode("utf-8").decode("unicode_escape") if "\\u" in raw_name else raw_name
                name = name.strip()
                if code5 in seen or not name:
                    continue
                seen.add(code5)
                items.append({"code": code5, "symbol": f"HKEX:{code5}", "name": name})
                if len(items) >= limit:
                    break
            if len(items) >= 50:
                print(f"[INFO] Fetched {len(items)} GGT stocks from HKEX official list.")
                return items
        except Exception as exc:
            print(f"[WARN] HKEX list fetch failed ({url}): {exc}")

    try:
        items = []
        seen = set()
        for page in range(1, 15):
            url = (
                "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
                f"Market_Center.getHKStockData?page={page}&num=80&sort=symbol&asc=1&node=hgt_hk"
            )
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code != 200 or not resp.text.strip().startswith("["):
                break
            rows = json.loads(resp.text)
            if not rows:
                break
            for r in rows:
                code5 = normalize_hk_code(r.get("symbol", ""))
                name = str(r.get("name", "")).strip()
                if not code5 or not name or code5 in seen:
                    continue
                seen.add(code5)
                items.append({"code": code5, "symbol": f"HKEX:{code5}", "name": name})
                if len(items) >= limit:
                    break
            if len(items) >= limit:
                break
            time.sleep(0.3)
        if len(items) >= 50:
            print(f"[INFO] Fetched {len(items)} GGT stocks from Sina Finance.")
            return items
    except Exception as exc:
        print(f"[WARN] Sina GGT fetch failed: {exc}")

    return []


def download_batch_closes(tickers: list[str], period: str = "6mo", chunk_size: int = 80) -> dict[str, list[float]]:
    result: dict[str, list[float]] = {}
    for i in range(0, len(tickers), chunk_size):
        batch = tickers[i : i + chunk_size]
        try:
            df = yf.download(
                tickers=batch,
                period=period,
                interval="1d",
                auto_adjust=True,
                progress=False,
                threads=True,
            )
            if df is None or df.empty:
                continue

            if isinstance(df.columns, pd.MultiIndex):
                if "Close" in df.columns.get_level_values(0):
                    close_df = df["Close"]
                    for t in batch:
                        if t in close_df.columns:
                            s = close_df[t].dropna()
                            if len(s) >= 20:
                                result[t] = [round(float(v), 2) for v in s.tail(80).tolist()]
            else:
                if "Close" in df.columns and len(batch) == 1:
                    s = df["Close"].dropna()
                    if len(s) >= 20:
                        result[batch[0]] = [round(float(v), 2) for v in s.tail(80).tolist()]
        except Exception as exc:
            print(f"[WARN] yf.download batch {i} failed: {exc}")
        time.sleep(0.5)
    return result


def main() -> None:
    out_path = Path("data/ggt_500.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    constituents = fetch_ggt_from_akshare(limit=550)
    if len(constituents) < 50:
        constituents = fetch_ggt_from_hkex(limit=550)

    if not constituents:
        raise RuntimeError("Unable to retrieve verified HK Stock Connect constituents list.")

    bench_map = download_batch_closes(["^HSI", "^HSTECH"], period="6mo", chunk_size=2)
    hsi_closes = bench_map.get("^HSI", [])
    hstech_closes = bench_map.get("^HSTECH", [])
    if len(hsi_closes) < 20:
        raise RuntimeError("Failed to fetch ^HSI closes from yfinance.")
    if len(hstech_closes) < 20:
        hstech_closes = hsi_closes[:]

    yahoo_map = {item["symbol"]: to_yahoo_ticker(item["code"]) for item in constituents}
    unique_yf_tickers = list(dict.fromkeys(yahoo_map.values()))
    closes_by_yf = download_batch_closes(unique_yf_tickers, period="6mo", chunk_size=80)

    stocks_payload = []
    for item in constituents:
        yf_sym = yahoo_map[item["symbol"]]
        closes = closes_by_yf.get(yf_sym, [])
        if len(closes) < 20:
            continue
        stocks_payload.append({
            "code": item["code"],
            "symbol": item["symbol"],
            "name": item["name"],
            "closes": closes,
        })
        if len(stocks_payload) >= 500:
            break

    if not stocks_payload:
        raise RuntimeError("No valid stock close series downloaded.")

    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(stocks_payload),
        "live_hist_count": len(stocks_payload),
        "benchmarks": {
            "HSI": hsi_closes,
            "HSTECH": hstech_closes,
        },
        "stocks": stocks_payload,
    }

    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(stocks_payload)} verified GGT stocks with real prices to {out_path}")


if __name__ == "__main__":
    main()
