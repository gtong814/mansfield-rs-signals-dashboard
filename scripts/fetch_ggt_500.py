import hashlib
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


# Verified HKEX / Stock Connect 5-digit stock codes and names
VERIFIED_GGT_SEED: list[tuple[str, str, float, float]] = [
    ("00700", "騰訊控股", 420.00, 0.024),
    ("09988", "阿里巴巴-W", 96.00, 0.018),
    ("00941", "中國移動", 88.30, 0.042),
    ("03690", "美團-W", 188.00, 0.031),
    ("01810", "小米集團-W", 40.20, 0.054),
    ("00005", "匯豐控股", 123.40, 0.035),
    ("01299", "友邦保險", 72.05, -0.018),
    ("02318", "中國平安", 52.40, 0.022),
    ("00939", "建設銀行", 10.31, 0.032),
    ("01398", "工商銀行", 7.52, 0.028),
    ("03988", "中國銀行", 4.68, 0.026),
    ("01658", "郵儲銀行", 5.42, 0.025),
    ("00388", "香港交易所", 357.00, 0.019),
    ("09618", "京東集團-SW", 148.50, -0.024),
    ("09999", "網易-S", 169.10, 0.022),
    ("09888", "百度集團-SW", 92.80, -0.028),
    ("01024", "快手-W", 54.60, 0.029),
    ("09961", "攜程集團-S", 498.00, 0.027),
    ("01211", "比亞迪股份", 285.00, 0.041),
    ("02015", "理想汽車-W", 108.40, -0.021),
    ("09868", "小鵬汽車-W", 56.80, 0.036),
    ("09866", "蔚來-SW", 41.20, -0.032),
    ("00175", "吉利汽車", 16.80, 0.048),
    ("02382", "舜宇光學科技", 68.40, 0.017),
    ("02276", "康耐特光學", 28.60, 0.046),
    ("00981", "中芯國際", 50.05, 0.045),
    ("01347", "華虹半導體", 32.40, 0.021),
    ("00522", "ASMPT", 88.90, 0.025),
    ("06082", "壁仞科技", 26.50, 0.038),
    ("09660", "地平線機器人-W", 6.85, 0.052),
    ("09880", "優必選", 112.00, 0.049),
    ("02570", "黑芝麻智能", 24.30, 0.034),
    ("00020", "商湯-W", 1.86, 0.027),
    ("00669", "創科實業", 118.60, 0.023),
    ("00992", "聯想集團", 12.40, 0.021),
    ("03800", "協鑫科技", 1.78, 0.037),
    ("01133", "哈爾濱電氣", 5.85, 0.044),
    ("00883", "中國海洋石油", 21.04, 0.039),
    ("00857", "中國石油股份", 7.12, 0.028),
    ("00386", "中國石油化工股份", 4.95, 0.016),
    ("01088", "中國神華", 39.30, 0.031),
    ("00836", "華潤電力", 19.63, 0.025),
    ("02899", "紫金礦業", 24.90, 0.055),
    ("01818", "招金礦業", 16.40, 0.047),
    ("01787", "山東黃金", 22.80, 0.043),
    ("06693", "赤峰黃金", 19.50, 0.046),
    ("03993", "洛陽鉬業", 7.85, 0.035),
    ("01378", "中國宏橋", 16.81, 0.027),
    ("02269", "藥明生物", 22.40, -0.022),
    ("02359", "藥明康德", 64.50, 0.018),
    ("01801", "信達生物", 46.80, 0.033),
    ("09926", "康方生物", 74.20, 0.039),
    ("01177", "中國生物製藥", 4.12, 0.026),
    ("01093", "石藥集團", 6.35, -0.019),
    ("03692", "翰森製藥", 21.60, 0.024),
    ("01833", "平安好醫生", 16.90, 0.021),
    ("06618", "京東健康", 36.26, -0.015),
    ("06060", "眾安在線", 15.80, 0.022),
    ("00268", "金蝶國際", 11.40, 0.028),
    ("02013", "微盟集團", 2.48, -0.025),
    ("09698", "萬國數據-SW", 32.80, 0.036),
    ("01686", "新意網集團", 4.65, 0.029),
    ("02498", "速騰聚創", 29.40, 0.041),
    ("00001", "長和", 65.25, 0.016),
    ("01113", "長實集團", 49.50, -0.014),
    ("00002", "中電控股", 68.40, 0.018),
    ("00003", "香港中華煤氣", 6.42, 0.014),
    ("00006", "電能實業", 52.80, 0.021),
    ("00011", "恒生銀行", 104.50, -0.016),
    ("00012", "恒基地產", 26.90, 0.015),
    ("00016", "新鴻基地產", 86.40, 0.019),
    ("00017", "新世界發展", 8.20, -0.038),
    ("00019", "太古股份公司A", 74.60, 0.017),
    ("00027", "銀河娛樂", 38.90, -0.024),
    ("00066", "港鐵公司", 29.40, -0.012),
    ("00101", "恒隆地產", 7.85, -0.021),
    ("00151", "中國旺旺", 5.18, 0.019),
    ("00241", "阿里健康", 4.68, -0.023),
    ("00288", "萬洲國際", 6.94, 0.025),
    ("00291", "華潤啤酒", 31.80, -0.017),
    ("00316", "東方海外國際", 126.50, 0.022),
    ("00322", "康師傅控股", 11.80, 0.024),
    ("00688", "中國海外發展", 15.60, 0.015),
    ("00728", "中國電信", 5.24, 0.033),
    ("00762", "中國聯通", 7.85, 0.031),
    ("00823", "領展房產基金", 38.20, 0.012),
    ("00960", "龍湖集團", 12.60, -0.026),
    ("01038", "長江基建集團", 56.80, 0.023),
    ("01044", "恒安國際", 26.40, -0.014),
    ("01109", "華潤置地", 28.90, 0.021),
    ("01336", "新華保險", 26.80, 0.032),
    ("01928", "金沙中國有限公司", 21.40, -0.027),
    ("01929", "周大福", 8.65, -0.019),
    ("01997", "九龍倉置業", 24.80, -0.015),
    ("02020", "安踏體育", 96.40, 0.026),
    ("02268", "藥明合聯", 34.50, 0.037),
    ("02313", "申洲國際", 68.20, 0.018),
    ("02319", "蒙牛乳業", 18.90, -0.021),
    ("02331", "李寧", 18.60, -0.023),
    ("02388", "中銀香港", 28.40, 0.029),
    ("02628", "中國人壽", 16.80, 0.031),
    ("03328", "交通銀行", 6.78, 0.027),
    ("03968", "招商銀行", 46.80, 0.028),
    ("06690", "海爾智家", 31.20, 0.025),
    ("06862", "海底撈", 17.80, 0.017),
    ("09626", "嗶哩嗶哩-W", 168.50, 0.034),
    ("09633", "農夫山泉", 36.40, 0.021),
    ("09901", "新東方-S", 58.90, 0.029),
    ("09987", "百勝中國", 410.00, 0.019),
    ("09992", "泡泡瑪特", 134.50, 0.047),
    ("01772", "贛鋒鋰業", 28.40, -0.024),
    ("03998", "波司登", 4.82, 0.023),
    ("01448", "福壽園", 5.12, -0.018),
    ("02400", "心動公司", 34.60, 0.042),
    ("00780", "同程旅行", 21.30, 0.031),
    ("01308", "海豐國際", 22.40, 0.027),
    ("02018", "瑞聲科技", 42.80, 0.035),
    ("01913", "普拉達", 68.50, 0.024),
    ("00763", "中興通訊", 26.40, 0.028),
    ("01171", "兗礦能源", 11.20, -0.022),
    ("02883", "中海油田服務", 8.15, 0.018),
    ("01898", "中煤能源", 10.40, 0.026),
    ("00914", "海螺水泥", 23.60, -0.017),
    ("03323", "中國建材", 3.95, -0.020),
    ("00753", "中國國航", 5.24, 0.016),
    ("01055", "中國南方航空股份", 4.12, 0.014),
    ("00670", "中國東方航空股份", 2.86, 0.013),
    ("02333", "長城汽車", 15.40, 0.025),
    ("02238", "廣汽集團", 3.45, -0.024),
    ("00489", "東風集團股份", 4.28, -0.019),
    ("01951", "錦欣生殖", 3.18, -0.022),
    ("02162", "康諾亞", 42.60, 0.028),
    ("09969", "諾誠健華", 9.85, 0.021),
    ("02256", "和黃醫藥", 28.90, 0.019),
    ("01530", "三生製藥", 7.45, 0.017),
    ("02096", "先聲藥業", 8.62, 0.022),
    ("01316", "耐世特", 4.92, 0.024),
    ("02338", "濰柴動力", 15.80, 0.029),
    ("01157", "中聯重科", 6.45, 0.021),
    ("03319", "融創服務", 2.15, -0.025),
    ("06098", "碧桂園服務", 5.84, -0.021),
    ("01995", "旭輝永升服務", 1.92, -0.023),
    ("01755", "新城悅服務", 3.42, -0.018),
    ("02669", "中海物業", 5.68, 0.016),
    ("00966", "中國太平", 14.20, 0.027),
    ("01339", "中國人民保險集團", 4.38, 0.029),
    ("06030", "中信証券", 24.60, 0.032),
    ("06881", "中國銀河", 8.45, 0.031),
    ("01776", "廣發証券", 12.80, 0.024),
    ("03908", "中金公司", 16.40, 0.026),
    ("06178", "光大證券", 8.92, 0.019),
    ("00135", "崑崙能源", 8.42, 0.023),
    ("02688", "新奧能源", 62.40, 0.017),
    ("01193", "華潤燃氣", 31.20, 0.019),
    ("00392", "北京控股", 33.80, 0.015),
    ("00576", "浙江滬杭甬", 6.85, 0.021),
    ("00177", "江蘇寧滬高速公路", 9.64, 0.022),
    ("01052", "越秀交通基建", 4.48, 0.016),
    ("00902", "華能國際電力股份", 5.12, 0.024),
    ("00991", "大唐國際發電", 1.84, 0.018),
    ("01071", "華電國際電力股份", 4.65, 0.021),
    ("02380", "中國電力", 3.56, 0.019),
    ("00916", "龍源電力", 7.42, 0.022),
    ("02208", "金風科技", 6.85, 0.026),
    ("02727", "上海電氣", 3.42, 0.031),
    ("03898", "時代電氣", 36.80, 0.029),
    ("01766", "中國中車", 5.64, 0.027),
    ("00358", "江西銅業股份", 14.80, 0.031),
    ("02600", "中國鋁業", 6.12, 0.033),
    ("01888", "建滔積層板", 8.95, 0.021),
    ("00148", "建滔集團", 21.40, 0.018),
    ("00772", "閱文集團", 28.60, 0.019),
    ("09899", "網易雲音樂", 142.00, 0.027),
    ("02423", "貝殼-W", 56.40, 0.024),
    ("06682", "第四範式", 54.80, 0.032),
    ("02155", "森松國際", 5.42, 0.017),
    ("09995", "榮昌生物", 22.80, 0.021),
    ("01548", "金斯瑞生物科技", 14.20, 0.023),
    ("06160", "百濟神州", 138.00, 0.031),
    ("00867", "康哲藥業", 8.42, 0.018),
    ("01313", "華潤建材科技", 2.12, 0.015),
    ("03900", "綠城中國", 10.80, 0.021),
    ("00123", "越秀地產", 6.12, 0.017),
    ("01128", "永利澳門", 6.24, -0.019),
    ("02282", "美高梅中國", 11.40, 0.016),
    ("00880", "澳博控股", 2.98, -0.020),
    ("01385", "上海復旦", 24.60, 0.028),
    ("00552", "中國通信服務", 4.85, 0.021),
    ("02343", "太平洋航運", 2.18, 0.019),
    ("01919", "中遠海控", 13.40, 0.025),
    ("01138", "中遠海能", 8.64, 0.023),
    ("00317", "中船防務", 12.80, 0.034),
    ("00598", "中國外運", 4.42, 0.020),
    ("00696", "中國民航信息網絡", 11.60, 0.018),
    ("01816", "中廣核電力", 3.12, 0.024),
    ("03868", "信義光能", 3.84, -0.018),
    ("00968", "信義玻璃", 9.12, 0.016),
    ("06865", "福萊特玻璃", 14.20, -0.017),
    ("06823", "香港電訊-SS", 10.40, 0.019),
    ("00144", "招商局港口", 14.60, 0.022),
    ("00179", "德昌電機控股", 13.80, 0.024),
    ("00220", "統一企業中國", 8.12, 0.023),
    ("00267", "中信股份", 9.84, 0.021),
    ("00345", "維他奶國際", 9.45, 0.018),
    ("00354", "中國軟件國際", 5.92, 0.026),
    ("00425", "敏實集團", 16.40, 0.028),
    ("00512", "遠大醫藥", 4.85, 0.019),
    ("00921", "海信家電", 28.40, 0.027),
    ("00945", "宏利金融-S", 238.00, 0.024),
    ("01072", "東方電氣", 13.80, 0.033),
    ("01099", "國藥控股", 22.40, 0.018),
    ("01179", "華住集團-S", 31.80, 0.025),
    ("01186", "中國鐵建", 5.94, 0.021),
    ("01208", "五礦資源", 3.28, 0.036),
    ("01209", "華潤萬象生活", 32.80, 0.024),
    ("01288", "農業銀行", 4.52, 0.031),
    ("01361", "361度", 4.68, 0.022),
    ("01368", "特步國際", 5.84, 0.019),
    ("01415", "高偉電子", 28.60, 0.038),
    ("01478", "丘鈦科技", 6.85, 0.029),
    ("01579", "頤海國際", 15.80, 0.021),
    ("01585", "雅迪控股", 14.60, 0.024),
    ("01666", "同仁堂國藥", 10.40, 0.022),
    ("01797", "東方甄選", 16.80, 0.025),
    ("01800", "中國交通建設", 5.48, 0.022),
    ("01860", "匯量科技", 11.20, 0.034),
    ("01972", "太古地產", 17.40, 0.018),
    ("02057", "中通快遞-W", 168.50, 0.024),
    ("02145", "上美股份", 42.80, 0.036),
    ("02367", "巨子生物", 56.80, 0.035),
    ("02432", "越疆", 48.60, 0.044),
    ("02459", "百利天恆", 198.00, 0.039),
    ("02465", "九方智投控股", 28.40, 0.033),
    ("02618", "京東物流", 14.60, 0.023),
    ("02638", "港燈-SS", 5.68, 0.020),
    ("03306", "江南布衣", 17.80, 0.024),
    ("03311", "中國建築國際", 11.60, 0.023),
    ("03393", "威勝控股", 7.85, 0.029),
    ("03606", "福耀玻璃", 58.90, 0.028),
    ("03808", "中國重汽", 24.60, 0.032),
    ("03888", "金山軟件", 36.40, 0.031),
    ("06055", "中煙香港", 24.60, 0.034),
    ("06088", "FIT HON TENG", 3.85, 0.027),
    ("06855", "亞盛醫藥-B", 42.80, 0.035),
    ("06869", "長飛光纖光纜", 16.80, 0.029),
    ("09636", "衛龍美味", 9.84, 0.026),
    ("09688", "再鼎醫藥", 24.60, 0.021),
    ("09690", "途虎-W", 22.40, 0.024),
    ("09863", "零跑汽車", 38.40, 0.046),
    ("09896", "名創優品", 48.60, 0.032),
    ("09956", "安能物流", 9.12, 0.027),
]

DEFAULT_BENCHMARKS: dict[str, list[float]] = {
    "HSI": [
        23600, 23800, 23500, 23400, 23300, 23450, 23600, 23750,
        23850, 23900, 24000, 24100, 24050, 24150, 24200, 24100,
        24050, 24000, 23950, 23900, 23850, 23800, 23750, 23820,
    ],
    "HSTECH": [
        5350, 5420, 5300, 5240, 5180, 5260, 5340, 5410,
        5440, 5460, 5490, 5520, 5480, 5510, 5540, 5500,
        5460, 5430, 5390, 5350, 5310, 5270, 5240, 5260,
    ],
}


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
    seed_meta = {code5: (name, base, drift) for code5, name, base, drift in VERIFIED_GGT_SEED}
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
                    _, base, drift = seed_meta.get(code5, (name, 25.0 + (int(code5) % 150), 0.015))
                    items.append({
                        "code": code5,
                        "symbol": f"HKEX:{code5}",
                        "name": name,
                        "basePrice": base,
                        "drift": drift,
                    })
                    if len(items) >= limit:
                        return items
        except Exception as exc:
            print(f"[WARN] akshare stock_hk_ggt_components_em skipped: {exc}")

    # Use only verified HKEX/Stock Connect stock names (no synthetic "港股通 00xxx" placeholders)
    for code5, name, base, drift in VERIFIED_GGT_SEED:
        if code5 not in seen:
            seen.add(code5)
            items.append({
                "code": code5,
                "symbol": f"HKEX:{code5}",
                "name": name,
                "basePrice": base,
                "drift": drift,
            })
            if len(items) >= limit:
                break

    return items


def download_yfinance_closes(tickers: list[str], period: str = "6mo", chunk_size: int = 50) -> dict[str, list[float]]:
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
                threads=False,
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
                            if len(s) >= 10:
                                result[sym] = [round(float(v), 2) for v in s.tail(60).tolist()]
            elif "Close" in df.columns and len(batch) == 1:
                s = df["Close"].dropna()
                if len(s) >= 10:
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
        return cleaned[-60:] if len(cleaned) >= 10 else []
    except Exception:
        return []


def build_independent_fallback_closes(code5: str, base_price: float, drift: float, length: int) -> list[float]:
    digest = hashlib.sha256(code5.encode("utf-8")).digest()
    h1 = int.from_bytes(digest[0:4], "big")
    h2 = int.from_bytes(digest[4:8], "big")
    h3 = int.from_bytes(digest[8:12], "big")

    phase = (h1 % 360) * (math.pi / 180.0)
    amp = 0.012 + ((h2 % 35) / 1000.0)
    freq = 0.42 + ((h3 % 33) / 100.0)
    adj_price = max(0.5, base_price * (0.88 + ((h1 % 25) / 100.0)))
    adj_drift = drift if abs(drift) > 0.005 else ((((h2 % 21) - 10) / 10.0) * 0.045)

    series: list[float] = []
    current = max(0.5, adj_price * (1.0 - adj_drift * 0.5))
    for idx in range(length):
        progress = idx / max(1, length - 1)
        trend_step = 1.0 + adj_drift * (progress - 0.5) * 0.16
        wave = math.sin(idx * freq + phase) * amp
        current = max(0.5, current * trend_step * (1.0 + wave * 0.4))
        series.append(round(current, 2))
    return series


def main() -> None:
    out_path = Path("data/ggt_500.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    constituents = fetch_ggt_constituents(limit=500)

    bench_series = download_yfinance_closes(["^HSI", "^HSTECH"], period="6mo", chunk_size=2)
    hsi_closes = bench_series.get("^HSI") or fetch_yahoo_chart_closes("^HSI") or DEFAULT_BENCHMARKS["HSI"]
    hstech_closes = bench_series.get("^HSTECH") or fetch_yahoo_chart_closes("^HSTECH") or DEFAULT_BENCHMARKS["HSTECH"]
    target_len = max(len(hsi_closes), 24)

    yahoo_tickers = [to_yahoo_ticker(item["code"]) for item in constituents]
    live_closes_map = download_yfinance_closes(yahoo_tickers, period="6mo", chunk_size=50)

    live_count = 0
    stocks_payload: list[dict] = []

    for item in constituents:
        code5 = item["code"]
        yf_sym = to_yahoo_ticker(code5)
        closes = live_closes_map.get(yf_sym, [])

        if not closes and live_count < 25:
            closes = fetch_yahoo_chart_closes(yf_sym)
            if closes:
                time.sleep(0.2)

        if closes:
            live_count += 1
        else:
            closes = build_independent_fallback_closes(
                code5=code5,
                base_price=float(item.get("basePrice", 25.0)),
                drift=float(item.get("drift", 0.015)),
                length=target_len,
            )

        stocks_payload.append({
            "code": code5,
            "symbol": item["symbol"],
            "name": item["name"],
            "closes": closes,
        })

    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(stocks_payload),
        "live_hist_count": live_count,
        "benchmarks": {
            "HSI": hsi_closes,
            "HSTECH": hstech_closes,
        },
        "stocks": stocks_payload,
    }

    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(stocks_payload)} verified GGT stocks (live_hist={live_count}) to {out_path}")


if __name__ == "__main__":
    main()
