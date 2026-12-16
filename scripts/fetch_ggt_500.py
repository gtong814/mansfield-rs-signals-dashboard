import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

try:
    import yfinance as yf
except Exception:
    yf = None

try:
    import akshare as ak
except Exception:
    ak = None


VERIFIED_GGT_SEED: list[tuple[str, str]] = [
    ("00700", "騰訊控股"),
    ("09988", "阿里巴巴-W"),
    ("00941", "中國移動"),
    ("03690", "美團-W"),
    ("01810", "小米集團-W"),
    ("00005", "匯豐控股"),
    ("01299", "友邦保險"),
    ("02318", "中國平安"),
    ("00939", "建設銀行"),
    ("01398", "工商銀行"),
    ("03988", "中國銀行"),
    ("01658", "郵儲銀行"),
    ("00388", "香港交易所"),
    ("09618", "京東集團-SW"),
    ("09999", "網易-S"),
    ("09888", "百度集團-SW"),
    ("01024", "快手-W"),
    ("09961", "攜程集團-S"),
    ("01211", "比亞迪股份"),
    ("02015", "理想汽車-W"),
    ("09868", "小鵬汽車-W"),
    ("09866", "蔚來-SW"),
    ("00175", "吉利汽車"),
    ("02382", "舜宇光學科技"),
    ("02276", "康耐特光學"),
    ("00981", "中芯國際"),
    ("01347", "華虹半導體"),
    ("00522", "ASMPT"),
    ("06082", "壁仞科技"),
    ("09660", "地平線機器人-W"),
    ("09880", "優必選"),
    ("02570", "黑芝麻智能"),
    ("00020", "商湯-W"),
    ("00669", "創科實業"),
    ("00992", "聯想集團"),
    ("03800", "協鑫科技"),
    ("01133", "哈爾濱電氣"),
    ("00883", "中國海洋石油"),
    ("00857", "中國石油股份"),
    ("00386", "中國石油化工股份"),
    ("01088", "中國神華"),
    ("00836", "華潤電力"),
    ("02899", "紫金礦業"),
    ("01818", "招金礦業"),
    ("01787", "山東黃金"),
    ("06693", "赤峰黃金"),
    ("03993", "洛陽鉬業"),
    ("01378", "中國宏橋"),
    ("02269", "藥明生物"),
    ("02359", "藥明康德"),
    ("01801", "信達生物"),
    ("09926", "康方生物"),
    ("01177", "中國生物製藥"),
    ("01093", "石藥集團"),
    ("03692", "翰森製藥"),
    ("01833", "平安好醫生"),
    ("06618", "京東健康"),
    ("06060", "眾安在線"),
    ("00268", "金蝶國際"),
    ("02013", "微盟集團"),
    ("09698", "萬國數據-SW"),
    ("01686", "新意網集團"),
    ("02498", "速騰聚創"),
    ("00001", "長和"),
    ("01113", "長實集團"),
    ("00002", "中電控股"),
    ("00003", "香港中華煤氣"),
    ("00006", "電能實業"),
    ("00011", "恒生銀行"),
    ("00012", "恒基地產"),
    ("00016", "新鴻基地產"),
    ("00017", "新世界發展"),
    ("00019", "太古股份公司A"),
    ("00027", "銀河娛樂"),
    ("00066", "港鐵公司"),
    ("00101", "恒隆地產"),
    ("00151", "中國旺旺"),
    ("00241", "阿里健康"),
    ("00288", "萬洲國際"),
    ("00291", "華潤啤酒"),
    ("00316", "東方海外國際"),
    ("00322", "康師傅控股"),
    ("00688", "中國海外發展"),
    ("00728", "中國電信"),
    ("00762", "中國聯通"),
    ("00823", "領展房產基金"),
    ("00960", "龍湖集團"),
    ("01038", "長江基建集團"),
    ("01044", "恒安國際"),
    ("01109", "華潤置地"),
    ("01336", "新華保險"),
    ("01928", "金沙中國有限公司"),
    ("01929", "周大福"),
    ("01997", "九龍倉置業"),
    ("02020", "安踏體育"),
    ("02268", "藥明合聯"),
    ("02313", "申洲國際"),
    ("02319", "蒙牛乳業"),
    ("02331", "李寧"),
    ("02388", "中銀香港"),
    ("02628", "中國人壽"),
    ("03328", "交通銀行"),
    ("03968", "招商銀行"),
    ("06690", "海爾智家"),
    ("06862", "海底撈"),
    ("09626", "嗶哩嗶哩-W"),
    ("09633", "農夫山泉"),
    ("09901", "新東方-S"),
    ("09987", "百勝中國"),
    ("09992", "泡泡瑪特"),
    ("01772", "贛鋒鋰業"),
    ("03998", "波司登"),
    ("02400", "心動公司"),
    ("00780", "同程旅行"),
    ("01308", "海豐國際"),
    ("02018", "瑞聲科技"),
    ("01913", "普拉達"),
    ("00763", "中興通訊"),
    ("01171", "兗礦能源"),
    ("02883", "中海油田服務"),
    ("01898", "中煤能源"),
    ("00914", "海螺水泥"),
    ("03323", "中國建材"),
    ("00753", "中國國航"),
    ("01055", "中國南方航空股份"),
    ("00670", "中國東方航空股份"),
    ("02333", "長城汽車"),
    ("02238", "廣汽集團"),
    ("00489", "東風集團股份"),
    ("02338", "濰柴動力"),
    ("01157", "中聯重科"),
    ("06098", "碧桂園服務"),
    ("02669", "中海物業"),
    ("00966", "中國太平"),
    ("01339", "中國人民保險集團"),
    ("06030", "中信証券"),
    ("06881", "中國銀河"),
    ("01776", "廣發証券"),
    ("03908", "中金公司"),
    ("00135", "崑崙能源"),
    ("02688", "新奧能源"),
    ("01193", "華潤燃氣"),
    ("00392", "北京控股"),
    ("00902", "華能國際電力股份"),
    ("01071", "華電國際電力股份"),
    ("02380", "中國電力"),
    ("00916", "龍源電力"),
    ("02208", "金風科技"),
    ("02727", "上海電氣"),
    ("03898", "時代電氣"),
    ("01766", "中國中車"),
    ("00358", "江西銅業股份"),
    ("02600", "中國鋁業"),
    ("01888", "建滔積層板"),
    ("00148", "建滔集團"),
    ("00772", "閱文集團"),
    ("09899", "網易雲音樂"),
    ("02423", "貝殼-W"),
    ("06682", "第四範式"),
    ("06160", "百濟神州"),
    ("00867", "康哲藥業"),
    ("03900", "綠城中國"),
    ("00123", "越秀地產"),
    ("01128", "永利澳門"),
    ("02282", "美高梅中國"),
    ("00880", "澳博控股"),
    ("01385", "上海復旦"),
    ("00552", "中國通信服務"),
    ("01919", "中遠海控"),
    ("01138", "中遠海能"),
    ("00317", "中船防務"),
    ("01816", "中廣核電力"),
    ("03868", "信義光能"),
    ("00968", "信義玻璃"),
    ("06865", "福萊特玻璃"),
    ("06823", "香港電訊-SS"),
    ("00267", "中信股份"),
    ("00354", "中國軟件國際"),
    ("00425", "敏實集團"),
    ("00921", "海信家電"),
    ("01072", "東方電氣"),
    ("01099", "國藥控股"),
    ("01179", "華住集團-S"),
    ("01186", "中國鐵建"),
    ("01208", "五礦資源"),
    ("01209", "華潤萬象生活"),
    ("01288", "農業銀行"),
    ("01415", "高偉電子"),
    ("01478", "丘鈦科技"),
    ("01585", "雅迪控股"),
    ("01797", "東方甄選"),
    ("01800", "中國交通建設"),
    ("01876", "百威亞太"),
    ("01972", "太古地產"),
    ("02057", "中通快遞-W"),
    ("02196", "復星醫藥"),
    ("02367", "巨子生物"),
    ("02432", "越疆"),
    ("02618", "京東物流"),
    ("03311", "中國建築國際"),
    ("03606", "福耀玻璃"),
    ("03808", "中國重汽"),
    ("03888", "金山軟件"),
    ("06055", "中煙香港"),
    ("06855", "亞盛醫藥-B"),
    ("06869", "長飛光纖光纜"),
    ("09636", "衛龍美味"),
    ("09863", "零跑汽車"),
    ("09896", "名創優品"),
]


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


def fetch_ggt_constituents(limit: int = 500) -> list[dict]:
    items: list[dict] = []
    seen: set[str] = set()

    if ak is not None:
        try:
            df = ak.stock_hk_ggt_components_em()
            if df is not None and not df.empty:
                code_col = next(
                    (c for c in df.columns if "代號" in str(c) or "代码" in str(c) or "code" in str(c).lower()),
                    df.columns[0],
                )
                name_col = next(
                    (c for c in df.columns if "名稱" in str(c) or "名称" in str(c) or "name" in str(c).lower()),
                    df.columns[1] if len(df.columns) > 1 else df.columns[0],
                )
                for _, row in df.iterrows():
                    code5 = normalize_hk_code(row[code_col])
                    name = str(row[name_col] or "").strip()
                    if not code5 or not name or code5 in seen:
                        continue
                    seen.add(code5)
                    items.append({"code": code5, "symbol": f"HKEX:{code5}", "name": name})
                    if len(items) >= limit:
                        return items
        except Exception as exc:
            print(f"[WARN] akshare stock_hk_ggt_components_em skipped: {exc}")

    for code5, name in VERIFIED_GGT_SEED:
        if code5 not in seen:
            seen.add(code5)
            items.append({"code": code5, "symbol": f"HKEX:{code5}", "name": name})
            if len(items) >= limit:
                break

    return items


def download_yfinance_closes(tickers: list[str], period: str = "6mo", chunk_size: int = 40) -> dict[str, list[float]]:
    if yf is None or not tickers:
        return {}
    result: dict[str, list[float]] = {}
    for start in range(0, len(tickers), chunk_size):
        batch = tickers[start : start + chunk_size]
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
                level0 = df.columns.get_level_values(0)
                if "Close" in level0:
                    close_df = df["Close"]
                    for sym in batch:
                        if sym in close_df.columns:
                            s = close_df[sym].dropna()
                            if len(s) >= 15:
                                result[sym] = [round(float(v), 2) for v in s.tail(60).tolist()]
            elif "Close" in df.columns and len(batch) == 1:
                s = df["Close"].dropna()
                if len(s) >= 15:
                    result[batch[0]] = [round(float(v), 2) for v in s.tail(60).tolist()]
        except Exception as exc:
            print(f"[WARN] yfinance batch {start} failed: {exc}")
        time.sleep(0.35)
    return result


def fetch_yahoo_chart_closes(ticker: str, range_str: str = "6mo") -> list[float]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(ticker)}"
    headers = {"User-Agent": "Mozilla/5.0"}
    params = {"range": range_str, "interval": "1d"}
    try:
        resp = requests.get(url, headers=headers, params=params, timeout=12)
        if resp.status_code != 200:
            return []
        data = resp.json()
        res_list = data.get("chart", {}).get("result") or []
        if not res_list:
            return []
        quote = (res_list[0].get("indicators", {}).get("quote") or [{}])[0]
        raw_closes = quote.get("close") or []
        cleaned = [round(float(v), 2) for v in raw_closes if isinstance(v, (int, float)) and not math.isnan(float(v))]
        return cleaned[-60:] if len(cleaned) >= 15 else []
    except Exception:
        return []


def fetch_tencent_hk_closes(code5: str, count: int = 60) -> list[float]:
    """Secondary real-price fallback via Tencent HK daily kline API."""
    url = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
    params = {"param": f"hk{code5},day,,,{count},qfq"}
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        if resp.status_code != 200:
            return []
        payload = resp.json()
        node = payload.get("data", {}).get(f"hk{code5}", {})
        rows = node.get("qfqday") or node.get("day") or []
        closes = [round(float(r[2]), 2) for r in rows if isinstance(r, list) and len(r) >= 3]
        return closes[-60:] if len(closes) >= 15 else []
    except Exception:
        return []


def main() -> None:
    out_path = Path("data/ggt_500.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    constituents = fetch_ggt_constituents(limit=500)

    bench_series = download_yfinance_closes(["^HSI", "^HSTECH"], period="6mo", chunk_size=2)
    hsi_closes = bench_series.get("^HSI") or fetch_yahoo_chart_closes("^HSI")
    hstech_closes = bench_series.get("^HSTECH") or fetch_yahoo_chart_closes("^HSTECH") or hsi_closes
    if not hsi_closes:
        raise RuntimeError("Failed to fetch real benchmark closes for ^HSI.")

    yahoo_tickers = [to_yahoo_ticker(item["code"]) for item in constituents]
    live_closes_map = download_yfinance_closes(yahoo_tickers, period="6mo", chunk_size=40)

    stocks_payload: list[dict] = []
    for item in constituents:
        code5 = item["code"]
        yf_sym = to_yahoo_ticker(code5)
        closes = live_closes_map.get(yf_sym, [])

        if not closes:
            closes = fetch_yahoo_chart_closes(yf_sym)
            if closes:
                time.sleep(0.15)

        if not closes:
            closes = fetch_tencent_hk_closes(code5, count=60)
            if closes:
                time.sleep(0.15)

        # Only include stocks with verified real historical close prices
        if not closes:
            print(f"[SKIP] No real historical closes found for {code5} {item['name']}")
            continue

        stocks_payload.append({
            "code": code5,
            "symbol": item["symbol"],
            "name": item["name"],
            "closes": closes,
        })

    if not stocks_payload:
        raise RuntimeError("No real stock close series retrieved.")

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
    print(f"Wrote {len(stocks_payload)} GGT stocks with 100% real closes to {out_path}")


if __name__ == "__main__":
    main()
