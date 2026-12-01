"""美股估值看板：SEC EDGAR 財報 + FinMind 美股股價 → us/data/{TICKER}.json（＋日 K us/data/ohlc/{TICKER}.json）
用法：python us/fetch_us.py              # 抓 STOCKS 全部
     python us/fetch_us.py NVDA AVGO    # 指定代號
環境變數：FINMIND_TOKEN（選填）、SEC_UA（SEC 要求的 User-Agent，需含聯絡 email）
只用 Python 標準函式庫。
"""
import json, os, sys, time, gzip, datetime as dt
from pathlib import Path
import urllib.request, urllib.parse

# ---------- 追蹤清單：主題 → [(代號, [(台股代號, 名稱)...], 旗標)] ----------
# 旗標：C = 循環股（以淨值比為主）、D = 需求層（顯示資本支出）
THEMES = [
    ("🛰️ 低軌衛星", [("SPCX", ""), ("ASTS", ""), ("RKLB", ""), ("ECHO", ""), ("IRDM", ""), ("GSAT", ""), ("VSAT", "")],
     [("2313", "華通"), ("3491", "昇達科"), ("6285", "啟碁"), ("2314", "台揚"), ("3105", "穩懋")]),
    ("💿 矽晶圓／基板", [("WOLF", "C"), ("COHR", "")],
     [("6488", "環球晶"), ("5483", "中美晶"), ("6182", "合晶")]),
    ("⚡ 被動元件", [("VSH", "C"), ("LFUS", "")],
     [("2327", "國巨*"), ("2492", "華新科"), ("3026", "禾伸堂")]),
    ("🪢 連接器／線材", [("APH", ""), ("TEL", "")],
     [("3665", "貿聯-KY"), ("3533", "嘉澤"), ("3023", "信邦"), ("6290", "良維"), ("6197", "佳必琪")]),
    ("🧪 半導體材料", [("ENTG", ""), ("LIN", ""), ("Q", "")],
     [("5434", "崇越"), ("4749", "新應材"), ("1785", "光洋科"), ("3010", "華立")]),
    ("🟩 PCB／EMS", [("TTMI", ""), ("SANM", ""), ("JBL", ""), ("CLS", "")],
     [("4958", "臻鼎-KY"), ("3037", "欣興"), ("2368", "金像電"), ("2383", "台光電"), ("2317", "鴻海"), ("6669", "緯穎")]),
    ("💡 矽光子／CPO", [("AVGO", ""), ("MRVL", ""), ("LITE", ""), ("FN", ""), ("CRDO", ""), ("CIEN", ""), ("AAOI", ""), ("MTSI", "")],
     [("3081", "聯亞"), ("3363", "上詮"), ("3163", "波若威"), ("3450", "聯鈞"), ("4977", "眾達-KY"), ("4979", "華星光")]),
    ("🧱 先進封裝／設備", [("AMKR", ""), ("AMAT", "C"), ("KLAC", ""), ("ONTO", ""), ("CAMT", ""), ("LRCX", "C"), ("FORM", ""), ("ASML", ""), ("TER", "")],
     [("3711", "日月光投控"), ("2449", "京元電子"), ("3131", "弘塑"), ("3583", "辛耘"), ("6187", "萬潤"), ("2360", "致茂"), ("6223", "旺矽"), ("6515", "穎崴")]),
    ("🎯 AI 晶片／記憶體", [("NVDA", ""), ("AMD", ""), ("MU", "C"), ("ARM", ""), ("SNDK", "C"), ("CRWV", "D")],
     [("2330", "台積電"), ("3661", "世芯-KY"), ("3443", "創意"), ("2454", "聯發科"), ("2344", "華邦電"), ("2408", "南亞科"), ("8299", "群聯")]),
    ("☁️ 雲端資本支出", [("MSFT", "D"), ("GOOGL", "D"), ("AMZN", "D"), ("META", "D"), ("ORCL", "D")], []),
    ("🖥️ 伺服器", [("SMCI", "")],
     [("2382", "廣達"), ("3231", "緯創"), ("6669", "緯穎"), ("2356", "英業達")]),
    ("❄️ 散熱／電源", [("VRT", ""), ("ETN", "")],
     [("3017", "奇鋐"), ("3324", "雙鴻"), ("3653", "健策"), ("2308", "台達電"), ("2301", "光寶科")]),
    ("🔀 網通／傳輸", [("ANET", ""), ("ALAB", "")],
     [("2345", "智邦"), ("4966", "譜瑞-KY"), ("5269", "祥碩")]),
    ("🔌 電力", [("GEV", ""), ("CEG", ""), ("VST", "")],
     [("1519", "華城"), ("1503", "士電"), ("1513", "中興電"), ("1514", "亞力")]),
    # 2026-11-21 費城半導體（SOX）30 檔補齊：原本不在追蹤清單的 16 檔。費半本身是前端的「指數主題」（us/data/sox.json 權重表，可跟產業主題重疊）
    ("🏭 晶圓代工", [("TSM", ""), ("INTC", ""), ("GFS", ""), ("TSEM", "")],
     [("2330", "台積電"), ("2303", "聯電"), ("5347", "世界"), ("6770", "力積電")]),
    ("🧩 類比／IC 設計", [("TXN", ""), ("ADI", ""), ("QCOM", ""), ("NXPI", ""), ("MPWR", ""), ("MCHP", ""), ("ON", ""), ("LSCC", ""), ("SITM", "")],
     [("6415", "矽力*-KY"), ("8081", "致新"), ("6138", "茂達"), ("2379", "瑞昱"), ("3034", "聯詠"), ("6719", "力智"), ("2481", "強茂")]),
    ("🧠 AI 應用軟體", [("PLTR", ""), ("NOW", ""), ("CRM", ""), ("APP", "")], []),
    # 2026-11-21 美股站主題改跟台股 themes.json 同步（batch17）：台股主題 us 欄有、原本沒追蹤的 25 檔。先暫放（前端不認得這個主題所以不顯示），上線後主題改由 themes.json 決定
    ("🧺 同步暫放", [("ACN", ""), ("AVAV", ""), ("BAC", ""), ("COHU", ""), ("CSCO", ""), ("DELL", ""), ("DHI", ""), ("HPQ", ""), ("HUBB", ""), ("IBM", ""), ("ISRG", ""), ("JPM", ""), ("KTOS", ""), ("LEN", ""), ("LMT", ""), ("MS", ""), ("NVT", ""), ("PWR", ""), ("RMBS", ""), ("ROK", ""), ("RTX", ""), ("SYNA", ""), ("USB", ""), ("VICR", ""), ("WFC", "")], []),
]
# 中文名（首頁、個股頁、搜尋顯示用；沒有通用中文名的就留英文簡稱）
CN = {
    "SPCX": "太空探索 SpaceX", "ASTS": "AST 太空行動", "RKLB": "火箭實驗室", "ECHO": "回聲星 EchoStar",
    "IRDM": "銥星通訊", "GSAT": "全球星", "VSAT": "衛訊 Viasat",
    "WOLF": "沃孚 Wolfspeed", "COHR": "高意 Coherent", "ENTG": "英特格",
    "VSH": "威世", "LFUS": "力特", "APH": "安費諾", "TEL": "泰科電子", "LIN": "林德", "Q": "Qnity 電子材料",
    "TTMI": "TTM 科技", "SANM": "新美亞", "JBL": "捷普", "CLS": "天弘 Celestica",
    "AVGO": "博通", "MRVL": "邁威爾", "LITE": "魯門騰 Lumentum", "FN": "Fabrinet",
    "CRDO": "Credo", "CIEN": "思佳訊 Ciena", "AAOI": "應用光電",
    "AMKR": "艾克爾", "AMAT": "應用材料", "KLAC": "科磊", "ONTO": "安圖 Onto",
    "CAMT": "康特 Camtek", "LRCX": "科林研發", "FORM": "福達 FormFactor",
    "NVDA": "輝達", "AMD": "超微", "MU": "美光", "ARM": "安謀", "SNDK": "閃迪 Sandisk",
    "MSFT": "微軟", "GOOGL": "字母 Google", "AMZN": "亞馬遜", "META": "Meta",
    "SMCI": "美超微", "VRT": "維諦 Vertiv", "ETN": "伊頓",
    "ANET": "Arista", "ALAB": "Astera Labs", "GEV": "奇異威諾華",
    "TSM": "台積電 ADR", "INTC": "英特爾", "GFS": "格芯", "TSEM": "高塔半導體",
    "TXN": "德州儀器", "ADI": "亞德諾", "QCOM": "高通", "NXPI": "恩智浦", "MPWR": "芯源 MPS", "MCHP": "微芯",
    "ON": "安森美", "LSCC": "萊迪思", "SITM": "SiTime", "ASML": "艾司摩爾", "TER": "泰瑞達", "MTSI": "MACOM",
    "CEG": "星座能源", "VST": "維斯特拉 Vistra", "CRWV": "CoreWeave", "ORCL": "甲骨文",
    "PLTR": "Palantir", "NOW": "ServiceNow", "CRM": "Salesforce", "APP": "AppLovin",
    "ACN": "埃森哲", "IBM": "IBM", "CSCO": "思科", "DELL": "戴爾", "HPQ": "惠普", "COHU": "Cohu", "NVT": "nVent",
    "VICR": "Vicor", "RMBS": "Rambus", "SYNA": "新突思 Synaptics", "HUBB": "哈伯", "PWR": "廣達服務 Quanta",
    "ROK": "羅克韋爾", "ISRG": "直覺手術", "LMT": "洛克希德馬丁", "RTX": "雷神 RTX", "AVAV": "AeroVironment", "KTOS": "克拉托斯",
    # 2026-11-30 那斯達克 100 補檔（67 檔）
    "AAPL": "蘋果", "TSLA": "特斯拉", "WMT": "沃爾瑪", "GOOG": "字母 Google C", "COST": "好市多", "PANW": "帕羅奧圖", "NFLX": "網飛", "AMGN": "安進",
    "CRWD": "CrowdStrike", "GILD": "吉利德", "PEP": "百事", "TMUS": "T-Mobile", "SHOP": "Shopify", "VRTX": "福泰製藥", "ADP": "ADP", "SBUX": "星巴克",
    "BKNG": "Booking", "STX": "希捷", "MAR": "萬豪", "WDC": "威騰", "ADBE": "Adobe", "REGN": "再生元", "CSX": "CSX 鐵路", "INTU": "直覺 Intuit",
    "FTNT": "Fortinet", "MNST": "魔爪", "CTAS": "信達思", "MRNA": "莫德納", "CMCSA": "康卡斯特", "CDNS": "益華", "SNPS": "新思", "MDLZ": "億滋",
    "ABNB": "Airbnb", "MELI": "美卡多", "ORLY": "奧萊利", "ROST": "羅斯百貨", "HON": "漢威聯合", "AEP": "美國電力", "DASH": "DoorDash", "FAST": "快扣",
    "DDOG": "Datadog", "PCAR": "帕卡", "IDXX": "愛德士", "ADSK": "歐特克", "PDD": "拼多多", "HONA": "漢威航太", "FANG": "響尾蛇能源", "CCEP": "可口可樂歐洲",
    "XEL": "埃克西爾能源", "PYPL": "PayPal", "KDP": "胡椒博士", "BKR": "貝克休斯", "EXC": "愛克斯龍", "ROP": "儒博", "FER": "法羅里奧", "TTWO": "Take-Two",
    "TRI": "湯森路透", "PAYX": "沛齊", "MSTR": "Strategy", "WDAY": "Workday", "GEHC": "奇異醫療", "ODFL": "老道明貨運", "DXCM": "德康", "CPRT": "科帕特",
    "NBIS": "Nebius", "AXON": "Axon", "ALNY": "艾拉倫",
    # 2026-12-01 道瓊 30 補檔（18 檔）
    "GS": "高盛", "CAT": "開拓重工", "HD": "家得寶", "AXP": "美國運通", "SHW": "宣偉", "UNH": "聯合健康", "V": "Visa", "MCD": "麥當勞",
    "TRV": "旅行家保險", "BA": "波音", "JNJ": "嬌生", "CVX": "雪佛龍", "MMM": "3M", "PG": "寶僑", "DIS": "迪士尼", "MRK": "默克",
    "KO": "可口可樂", "NKE": "Nike",
    "OXY": "西方石油", "MCO": "穆迪", "CB": "安達保險", "KHC": "卡夫亨氏", "DAL": "達美航空", "DVA": "德維特", "SIRI": "天狼星XM",
    "KR": "克羅格", "VRSN": "威瑞信", "LLYVK": "Liberty Live", "ALLY": "Ally 金融", "NYT": "紐約時報", "BSP": "Bending Spoons",
    "NUE": "紐柯鋼鐵", "LPX": "路易斯安那太平洋", "COF": "第一資本", "M": "梅西百貨", "NVR": "NVR", "JEF": "傑富瑞",
    "JPM": "摩根大通", "BAC": "美國銀行", "MS": "摩根士丹利", "WFC": "富國銀行", "USB": "美國合眾銀行", "DHI": "霍頓房屋", "LEN": "萊納房屋",
    # 2026-12-01 標普 500 前 100 補檔（34 檔）
    "BRK-B": "波克夏 B", "LLY": "禮來", "XOM": "艾克森美孚", "MA": "萬事達卡", "ABBV": "艾伯維", "GE": "奇異航太", "PM": "菲利普莫里斯",
    "TMO": "賽默飛", "VZ": "威訊", "C": "花旗", "ABT": "亞培", "WELL": "Welltower", "NEE": "新紀元能源", "UNP": "聯合太平洋",
    "BLK": "貝萊德", "DE": "迪爾", "COP": "康菲石油", "PFE": "輝瑞", "SCHW": "嘉信理財", "DHR": "丹納赫", "TJX": "TJX",
    "T": "AT&T", "PGR": "前進保險", "UBER": "Uber", "MDT": "美敦力", "SPGI": "標普全球", "MO": "奧馳亞", "LOW": "勞氏",
    "MCK": "麥克森", "BMY": "必治妥施貴寶", "SYK": "史賽克", "PLD": "安博", "CME": "芝商所", "PH": "派克漢尼汾",
    # 2026-12-01 標普 500 漲幅榜補進產業主題（BE 電力、FLEX 伺服器、HPE 品牌、P 記憶體、OKTA／AKAM 資訊服務）＋沒主題的 FDXF、URI
    "BE": "布魯姆能源 Bloom", "FLEX": "偉創力", "HPE": "慧與", "P": "Everpure", "OKTA": "Okta", "AKAM": "阿卡邁",
    "FDXF": "FedEx 貨運", "URI": "聯合租賃",
}
# 2026-11-21 batch17：追蹤名單與主題改由台股 data/themes.json 產生（有 us 欄的主題；一檔的本籍＝第一個出現的主題、對應台股＝該主題全部成份股），
# 再加美股獨有的雲端資本支出；上面的 THEMES 只在讀不到 themes.json 時備用。旗標 C＝循環股、D＝需求層（個股頁 CapEx 圖）
FLAGS = {"WOLF": "C", "VSH": "C", "AMAT": "C", "LRCX": "C", "MU": "C", "SNDK": "C",
         "MSFT": "D", "GOOGL": "D", "AMZN": "D", "META": "D", "ORCL": "D", "CRWV": "D"}
US_ONLY = [("☁️ 雲端資本支出", ["MSFT", "GOOGL", "AMZN", "META", "ORCL"])]


def _sync_themes():
    root = Path(__file__).resolve().parent.parent / "data"
    th = json.loads((root / "themes.json").read_text("utf-8"))["themes"]
    try:
        nm = {r[0]: r[1] for r in json.loads((root / "list.json").read_text("utf-8"))}
    except Exception:
        nm = {}
    out, seen = [], set()
    for t in th:
        us = [u for u in t.get("us") or [] if u not in seen]
        if not us:
            continue
        seen.update(us)
        out.append((t["name"], [(u, FLAGS.get(u, "")) for u in us], [(c, nm.get(c, c)) for c, *_ in t["stocks"]]))
    for name, us in US_ONLY:
        us = [u for u in us if u not in seen]
        seen.update(us)
        if us:
            out.append((name, [(u, FLAGS.get(u, "")) for u in us], []))
    return out


try:
    THEMES = _sync_themes()
except Exception as e:   # 讀不到台股 themes.json：用上面寫死的舊清單
    print("themes.json 讀取失敗，改用內建清單：", e, file=sys.stderr)
CFG = {t: dict(theme=th, flags=f, tw=tw, cn=CN.get(t, "")) for th, items, tw in THEMES for t, f in items}
# 2026-11-30 指數成份補檔：指數主題（us/data/ndx.json 那斯達克 100、sox.json 費半、dji.json 道瓊 30）裡不屬於任何產業主題的成份股也每日追蹤，
# 但另存 us/data/index_x.json（不進 index.json），首頁財報卡／美−台落差這些只看產業主題股的地方不會被 60 多檔非科技股洗版
IDX_X = []
for _f in ("ndx.json", "sox.json", "dji.json", "brk.json", "spx.json", "extra.json"):   # brk＝波克夏 13F 持股（2026-12-01）；spx＝標普 500 前 100（2026-12-01）；extra＝沒主題但要追蹤的
    try:
        for _t in json.loads((Path(__file__).resolve().parent / "data" / _f).read_text("utf-8"))["w"]:
            if _t not in CFG:
                CFG[_t] = dict(theme="📈 指數成份", flags="", tw=[], cn=CN.get(_t, "")); IDX_X.append(_t)
    except Exception as e:
        print(_f, "讀取失敗：", e, file=sys.stderr)
STOCKS = list(CFG)
PRICE_ALIAS = {"ECHO": ["SATS"]}   # 改過代號：舊代號的股價接在前面，歷史才不會斷
# 2026-12-01：Visa 有 A／B／C 多類股，EPS 與股數只用 class A 維度申報，companyfacts 抓不到 → 用年報「淨利 ÷ class A 稀釋 EPS」推算各年稀釋股數，
# 錨在會計年度中點，季與季之間線性內插，再算 季 EPS＝季淨利 ÷ 推算股數。值：{會計年度結束日: (全年淨利 百萬美元, 全年 GAAP 稀釋 EPS)}
# FY23～FY26 已對過年報／財報新聞稿；FY20～FY22 來自歷年年報（未逐一重新查證）。每年 10 月底新年報出來要補一行
SHARE_FIX = {"V": {"2020-09-30": (10866, 4.89), "2021-09-30": (12311, 5.63), "2022-09-30": (14957, 7.00),
                   "2023-09-30": (17273, 8.28), "2024-09-30": (19743, 9.73), "2025-09-30": (20058, 10.20),
                   "2026-09-30": (23504, 12.32)}}


# 2026-12-01：直接給股數錨點（百萬股，錨在日期上）。BRK-B：SEC 沒有 EPS／股數事實（只有 2013 年以前），用「平均約當 B 股股數」
# （＝A 股約當 ×1500）；2024、2025 全年與 26Q2 來自 Berkshire 財報新聞稿／10-Q，26Q3 用 10/28 流通股數估；2020～2023 依每年買回金額估算（未逐一查證）
SHARE_SET = {"BRK-B": {"2020-07-01": 2400, "2021-07-01": 2290, "2022-07-01": 2200, "2023-07-01": 2170,
                       "2024-07-01": 2156.58, "2025-07-01": 2157.34, "2026-05-15": 2154.66, "2026-08-15": 2135}}


def share_fix(tk, Q):
    fx = SHARE_FIX.get(tk)
    if tk in SHARE_SET:
        pts = sorted((D(d), v) for d, v in SHARE_SET[tk].items())
    elif not fx:
        return False
    else:
        pts = sorted((D(e) - dt.timedelta(days=182), ni / ep) for e, (ni, ep) in fx.items())
    def at(d):   # 兩錨點之間內插；最後一個錨點之後沿用最後一段的斜率外插（庫藏股持續減少股數）
        segs = list(zip(pts, pts[1:]))
        for (d0, s0), (d1, s1) in segs:
            if d <= d1:
                break
        if tk in SHARE_SET and not pts[0][0] <= d <= pts[-1][0]:   # 錨點範圍外：用最近的錨點值，不外插
            return pts[0][1] if d < pts[0][0] else pts[-1][1]
        return s0 + (s1 - s0) * (d - d0).days / (d1 - d0).days
    hit = False
    for x in Q:
        if x.get("eps") is None and x.get("ni") is not None:
            mid = D(x["end"]) - dt.timedelta(days=45)
            s = at(mid)
            x["eps"], x["sh"], hit = round(x["ni"] / s, 3), round(s, 2), True
    return hit


ADR = {"TSM": 5}   # 1 ADR = n 股普通股：SEC 的 EPS／股數是普通股，股價是 ADR → EPS × n、股數 ÷ n，本益比／淨值比／市值才對得上

YEARS = 6
FM = "https://api.finmindtrade.com/api/v4/data"
OUT = Path(__file__).resolve().parent / "data"
TOKEN = os.environ.get("FINMIND_TOKEN", "")
UA = os.environ.get("SEC_UA") or "tw-valuation research jey2204-creator@users.noreply.github.com"

# 科目候選（依序）：us-gaap 與 ifrs-full 都找
REV = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
       "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "SalesRevenueGoodsNet",
       "Revenue",
       "RevenuesNetOfInterestExpense"]   # 2026-12-01：銀行／券商（GS、JPM、MS、WFC）只申報「扣除利息支出後淨收益」
GP = ["GrossProfit"]
COST = ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfSales"]
OPI = ["OperatingIncomeLoss", "ProfitLossFromOperatingActivities"]
NI = ["NetIncomeLoss", "ProfitLossAttributableToOwnersOfParent", "ProfitLoss"]
EPS = ["EarningsPerShareDiluted", "DilutedEarningsLossPerShare", "EarningsPerShareBasicAndDiluted"]
SHR = ["WeightedAverageNumberOfDilutedSharesOutstanding",
       "WeightedAverageNumberOfShareOutstandingBasicAndDiluted"]
EQ = ["StockholdersEquity", "EquityAttributableToOwnersOfParent",
      "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
CAPEX = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
         "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"]
OCF = ["NetCashProvidedByUsedInOperatingActivities", "CashFlowsFromUsedInOperatingActivities",
       "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]   # 營業現金流（自由現金流 = OCF − CapEx）
# 第二批圖表（庫存／應收天數、股數＋SBC、現金 vs 債務）：q 列欄位 12～16
INV = ["InventoryNet", "InventoryGross", "InventoryFinishedGoodsNetOfReserves", "Inventories"]
AR = ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent", "AccountsNotesAndLoansReceivableNetCurrent",
      "AccountsAndOtherReceivablesNetCurrent", "AccountsReceivableNet", "ContractWithCustomerReceivableAfterAllowanceForCreditLossCurrent",
      "TradeAndOtherCurrentReceivables", "TradeReceivables"]
SBC = ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense", "StockOptionPlanExpense"]   # 現金流量表的股票酬勞加回
CASH = ["CashCashEquivalentsAndShortTermInvestments", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        "CashAndCashEquivalentsAtCarryingValue", "CashAndCashEquivalents"]
STI = ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent",
       "DebtSecuritiesCurrent", "HeldToMaturitySecuritiesCurrent"]   # CASH[0]（已含短投）沒有的期間才加上；不含權益投資
# 債務：有「合計」科目就用，否則 非流動＋流動（merged 每期只認一個科目，不會重複加）
DEBT_TOT = ["LongTermDebt", "DebtLongtermAndShorttermCombinedAmount", "LongTermDebtAndCapitalLeaseObligations", "Borrowings"]
DEBT_NC = ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligationsNoncurrent", "ConvertibleNotesPayableNoncurrent",
           "SeniorNotesNoncurrent", "NoncurrentBorrowings"]
DEBT_CUR = ["LongTermDebtCurrent", "DebtCurrent", "ShortTermBorrowings", "CommercialPaper", "ConvertibleNotesPayableCurrent"]
QFORMS = {"10-Q", "10-Q/A", "10-K", "10-K/A", "6-K", "6-K/A"}
AFORMS = {"20-F", "20-F/A", "40-F", "40-F/A"}


def http(url, headers=None, tries=3):
    req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip", **(headers or {})})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                b = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    b = gzip.decompress(b)
                return json.loads(b)
        except Exception as e:
            if i == tries - 1:
                raise RuntimeError(f"{url}: {e}")
            time.sleep(4 * (i + 1))


def sec(url):
    time.sleep(0.15)  # SEC 上限每秒 10 次
    return http(url, {"User-Agent": UA})


def finmind(dataset, sid, start):
    q = urllib.parse.urlencode({k: v for k, v in dict(dataset=dataset, data_id=sid, start_date=start).items() if v})
    h = {"Authorization": "Bearer " + TOKEN} if TOKEN else {}
    js = http(FM + "?" + q, h)
    if js.get("status") not in (200, None) and not js.get("data"):
        raise RuntimeError(f"FinMind {dataset} {sid}: {js.get('msg')}")
    return js.get("data", [])


D = lambda s: dt.date.fromisoformat(s)


def days(a, b):
    return (D(b) - D(a)).days


# ---------- SEC 事實抽取 ----------
def facts_of(cf, names, unit_pred):
    """回傳 {concept: [entries]}，entries 只保留指定單位與表單"""
    out = {}
    for ns in ("us-gaap", "ifrs-full"):
        for n in names:
            node = cf.get("facts", {}).get(ns, {}).get(n)
            if not node:
                continue
            rows = []
            for u, lst in node.get("units", {}).items():
                if unit_pred(u):
                    rows += [r for r in lst if r.get("form") in QFORMS | AFORMS]
            if rows:
                out.setdefault(n, []).extend(rows)
    return out


def latest_by_period(rows):
    """同一期間（start,end）多次申報 → 取最晚申報（含修正與分割後重述），保留最早申報日當作公布日"""
    m = {}
    for r in rows:
        k = (r.get("start"), r["end"])
        if k not in m:
            m[k] = dict(r, first=r["filed"])
        else:
            o = m[k]
            first = min(o["first"], r["filed"])
            if r["filed"] >= o["filed"]:
                m[k] = dict(r, first=first)
            else:
                o["first"] = first
    return m


def restatements(cf, names, unit_pred, inverse=False):
    """同一期間前後兩次申報的比例接近整數 n≥2 → [(後一次申報日, n, 期間)]"""
    ev = []
    for rows in facts_of(cf, names, unit_pred).values():
        by = {}
        for r in rows:
            by.setdefault((r.get("start"), r["end"]), []).append(r)
        for k, lst in by.items():
            lst.sort(key=lambda r: r["filed"])
            for a, b in zip(lst, lst[1:]):
                if not a["val"] or not b["val"] or (a["val"] > 0) != (b["val"] > 0):
                    continue
                ratio = b["val"] / a["val"] if inverse else a["val"] / b["val"]
                n = round(ratio)
                if 2 <= n <= 50 and abs(ratio - n) / n < 0.03:
                    ev.append((b["filed"], n, k))
    return ev


def split_events(cf):
    """股票分割：EPS 被重述縮小 n 倍，且符合下列任一佐證才採用（避免把會計重述誤判成分割）：
    ① 稀釋股數同時重述放大 n 倍；② 同一份財報把 2 個以上期間都按 n 倍重述。
    同一倍數、相隔 400 天內的重述視為同一次分割，生效日取最早那次。回傳 [(生效日, n)]"""
    eps = sorted(restatements(cf, EPS, lambda u: "/" in u))
    sh = restatements(cf, SHR, lambda u: u == "shares", inverse=True)
    per_filing = {}
    for d, n, k in eps:
        per_filing.setdefault((d, n), set()).add(k)
    clusters = []
    for (d, n), ks in sorted(per_filing.items()):
        # 找任何一個同倍數、400 天內的群（不只最後一個）：中間若夾著別的倍數重述，同一次分割才不會被拆成兩次
        c = next((c for c in reversed(clusters) if c["n"] == n and days(c["last"], d) < 400), None)
        if c:
            c["last"] = d
            c["multi"] |= len(ks) >= 2
        else:
            clusters.append(dict(first=d, last=d, n=n, multi=len(ks) >= 2))
    out = []
    for c in clusters:
        by_shares = any(m == c["n"] and -200 <= days(c["first"], d2) <= days(c["first"], c["last"]) + 200
                        for d2, m, _ in sh)
        if c["multi"] or by_shares:
            out.append((c["first"], c["n"]))
    return out


def split_factor(filed, splits):
    f = 1
    for d, n in splits:
        if filed < d:
            f *= n
    return f


QLO, QHI = 80, 118   # 一季的天數範圍；上限 118 是為了 Kroger 這類 16 週第一季（112 天），2026-12-01 前是 100


def quarters(rows):
    """把一個科目整理成 {季末日: (值, 公布日, 起日, 採用值的申報日)}。
    優先用 3 個月數值；沒有的用累計（YTD）相減（現金流量表只有 YTD），
    10-K 只給全年時 Q4 = 全年 − 前三季"""
    m = latest_by_period(rows)
    out, cum, ann = {}, {}, []
    for (s, e), r in m.items():
        if not s:
            continue
        n = days(s, e)
        if QLO <= n <= QHI:
            out[e] = (r["val"], r["first"], s, r["filed"])
        if n >= 80:
            cum.setdefault(s, []).append((e, n, r))
        if 350 <= n <= 380:
            ann.append((s, e, r))
    for s, lst in cum.items():
        lst.sort(key=lambda x: x[0])
        for (e0, n0, r0), (e1, n1, r1) in zip(lst, lst[1:]):
            if 80 <= n1 - n0 <= 100 and e1 not in out:
                st = (D(e0) + dt.timedelta(days=1)).isoformat()
                out[e1] = (r1["val"] - r0["val"], r1["first"], st, r1["filed"])
    # 往回推：新上市公司第一份 10-Q 只有「本季 3 個月」＋「年初至今 6 個月」，沒有單獨的 Q1
    # → 6 個月累計 − 本季 = 前一季（SpaceX 26Q1 就是這樣漏掉的）
    for s, lst in cum.items():
        for e1, n1, r1 in lst:
            if not (170 <= n1 <= 190) or e1 not in out:
                continue
            q = out[e1]
            if not q[2] or q[2] <= s:
                continue
            pe = (D(q[2]) - dt.timedelta(days=1)).isoformat()
            if pe not in out and QLO <= days(s, pe) <= QHI:
                out[pe] = (r1["val"] - q[0], r1["first"], s, r1["filed"])
    for s, e, r in ann:
        if e in out:
            continue
        inside = sorted(k for k, v in out.items() if v[2] >= s and k < e)
        if len(inside) == 3:
            st = (D(inside[-1]) + dt.timedelta(days=1)).isoformat()
            out[e] = (r["val"] - sum(out[k][0] for k in inside), r["first"], st, r["filed"])
    return out


def direct_quarters(rows):
    m = latest_by_period(rows)
    return {e: (r["val"], r["first"], s, r["filed"]) for (s, e), r in m.items() if s and QLO <= days(s, e) <= QHI}


def annuals(rows):
    m = latest_by_period(rows)
    return {e: (r["val"], r["first"], s, r["filed"]) for (s, e), r in m.items() if s and 350 <= days(s, e) <= 380}


def instants(rows):
    m = latest_by_period(rows)
    return {e: (r["val"], r["first"], None, r["filed"]) for (s, e), r in m.items() if not s}


def merged(cf, names, fn, unit_pred=lambda u: u == "USD", adj=None):
    """多個候選科目先合併成同一組期間資料再推算（公司常換科目名稱，
    例如 9 個月累計與全年分屬不同科目時才能相減出 Q4）。
    同一期間：數值取「最新資料的科目」；公布日取所有科目中最早的申報日。
    adj(row) → 調整後數值（分割還原），在推算 Q4 之前先做"""
    raw = facts_of(cf, names, unit_pred)
    if adj:
        raw = {n: [dict(r, val=adj(r)) for r in rows] for n, rows in raw.items()}
    order = sorted(raw, key=lambda n: (max(r["end"] for r in raw[n]), len(raw[n])), reverse=True)
    owner, earliest = {}, {}
    for n in order:
        for r in raw[n]:
            k = (r.get("start"), r["end"])
            owner.setdefault(k, n)
            earliest[k] = min(earliest.get(k, r["filed"]), r["filed"])
    rows = []
    for n in order:
        rows += [r for r in raw[n] if owner[(r.get("start"), r["end"])] == n]
    # 補一筆「最早申報日」的影子資料：值與採用值相同，只用來讓公布日取到最早
    chosen = latest_by_period(rows)
    for k, r in chosen.items():
        if earliest[k] < r["first"]:
            rows.append(dict(r, filed=earliest[k]))
    return fn(rows)


def cal_label(start, end):
    mid = D(start) + (D(end) - D(start)) / 2
    return f"{str(mid.year)[2:]}Q{(mid.month - 1) // 3 + 1}"


def fiscal_label(end, fye):
    """fye：最近一次會計年度結束日；回傳 FY26Q1 這種會計季別"""
    if not fye:
        return ""
    e, a = D(end), D(fye)
    fy_end = dt.date(e.year, a.month, min(a.day, 28))
    if fy_end < e - dt.timedelta(days=10):  # 52/53 週制年底日期會前後飄幾天
        fy_end = dt.date(e.year + 1, a.month, min(a.day, 28))
    y = fy_end.year
    q = 4 - round((fy_end - e).days / 91.3)
    q = min(4, max(1, q))
    return f"FY{str(y)[2:]}Q{q}"


def _m(v):
    return None if v is None else round(v / 1e6, 1)


def _cash(e, comb, cash, sti):
    v = comb.get(e, (None,))[0]
    if v is not None:
        return v
    c = cash.get(e, (None,))[0]
    if c is None:
        return None
    return c + (sti.get(e, (None,))[0] or 0)


def _debt(e, dt_, dn, dc):
    t = dt_.get(e, (None,))[0]
    if t is not None:
        return t
    n, c = dn.get(e, (None,))[0], dc.get(e, (None,))[0]
    if n is None and c is None:
        return None
    return (n or 0) + (c or 0)


# 2026-12-01：companyfacts 有時漏收某些公司的新財報（C 停在 25Q4、NEE／PLD 停在 26Q1，但 10-Q 都已申報且有 XBRL）。
# 補法：submissions 裡比 companyfacts 最晚申報日還新的 10-Q／10-K，直接讀那份財報的 XBRL instance（*_htm.xml），
# 只取沒有維度（segment）的 us-gaap／ifrs-full 事實，轉成 companyfacts 同格式塞進 cf，後面推算流程不用改
XNS = {"http://fasb.org/us-gaap/": "us-gaap", "http://xbrl.ifrs.org/taxonomy/": "ifrs-full"}


def http_raw(url, tries=3):
    req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip", "User-Agent": UA})
    for i in range(tries):
        try:
            time.sleep(0.15)
            with urllib.request.urlopen(req, timeout=120) as r:
                b = r.read()
                return gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
        except Exception as e:
            if i == tries - 1:
                raise RuntimeError(f"{url}: {e}")
            time.sleep(4 * (i + 1))


def xbrl_instance(cik, acc, form, filed):
    """讀單一財報的 XBRL instance → {ns: {科目: {單位: [事實]}}}"""
    import xml.etree.ElementTree as ET
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/"
    items = [x["name"] for x in sec(base + "index.json")["directory"]["item"]]
    xs = [n for n in items if n.endswith("_htm.xml")] or \
         [n for n in items if n.endswith(".xml") and not n.startswith("FilingSummary") and not any(n.endswith(f"_{k}.xml") for k in ("cal", "def", "lab", "pre"))]
    if not xs:
        return {}
    root = ET.fromstring(http_raw(base + xs[0]))
    XI = "{http://www.xbrl.org/2003/instance}"
    ctx, unit = {}, {}
    for c in root.iter(XI + "context"):
        if c.find(f"{XI}entity/{XI}segment") is not None or c.find(f"{XI}scenario") is not None:
            continue
        p = c.find(XI + "period")
        st, en, ins = p.find(XI + "startDate"), p.find(XI + "endDate"), p.find(XI + "instant")
        ctx[c.get("id")] = dict(start=st.text.strip(), end=en.text.strip()) if en is not None else dict(end=ins.text.strip())
    ms = lambda el: (el.text or "").strip().split(":")[-1]
    for u in root.iter(XI + "unit"):
        d = u.find(XI + "divide")
        if d is not None:
            unit[u.get("id")] = ms(d.find(f"{XI}unitNumerator/{XI}measure")) + "/" + ms(d.find(f"{XI}unitDenominator/{XI}measure"))
        else:
            m = u.find(XI + "measure")
            unit[u.get("id")] = ms(m) if m is not None else ""
    out, seen = {}, set()
    for el in root:
        cr, ur = el.get("contextRef"), el.get("unitRef")
        if not cr or cr not in ctx or not ur or not el.tag.startswith("{"):
            continue
        uri, name = el.tag[1:].split("}")
        ns = next((v for k, v in XNS.items() if uri.startswith(k)), None)
        if not ns or el.text is None or el.get("{http://www.w3.org/2001/XMLSchema-instance}nil") == "true":
            continue
        try:
            v = float(el.text.strip())
        except ValueError:
            continue
        k = (ns, name, cr, ur)
        if k in seen:
            continue
        seen.add(k)
        r = dict(ctx[cr], val=int(v) if v.is_integer() else v, accn=acc, form=form, filed=filed, fy=None, fp=None)
        out.setdefault(ns, {}).setdefault(name, {}).setdefault(unit[ur], []).append(r)
    return out


def fill_missing(cik, cf):
    """companyfacts 漏收的新財報：從 submissions 找出來逐份讀 instance 補進 cf。回傳補了幾份"""
    # 已收的財報＝損益科目（營收／淨利／EPS 任一）有事實的申報編號；只看近 450 天的 10-Q／10-K
    # （不能用「最晚申報日」判斷：companyfacts 也收 8-K、S-8 等表單，日期會比漏收的 10-Q 還新）
    have = {r.get("accn") for ns in ("us-gaap", "ifrs-full") for nm in REV + NI + EPS
            for lst in cf.get("facts", {}).get(ns, {}).get(nm, {}).get("units", {}).values() for r in lst}
    last = (dt.date.today() - dt.timedelta(days=450)).isoformat()
    try:
        r = sec(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")["filings"]["recent"]
    except Exception as e:
        print("submissions 讀取失敗：", cik, e, file=sys.stderr); return 0
    n = 0
    for i, form in enumerate(r["form"]):
        if form not in ("10-Q", "10-K") or not r["isXBRL"][i] or r["filingDate"][i] <= last or r["accessionNumber"][i] in have:
            continue
        try:
            add = xbrl_instance(cik, r["accessionNumber"][i], form, r["filingDate"][i])
        except Exception as e:
            print("XBRL instance 讀取失敗：", cik, r["accessionNumber"][i], e, file=sys.stderr); continue
        for ns, tags in add.items():
            for nm, units in tags.items():
                node = cf.setdefault("facts", {}).setdefault(ns, {}).setdefault(nm, {"units": {}})
                for u, rows in units.items():
                    node.setdefault("units", {}).setdefault(u, []).extend(rows)
        n += 1
    return n


# 2026-12-01：換成控股公司新登記（新 CIK）的公司，舊 CIK 的歷史財報接在前面（同一期間 merged() 會取最新申報那筆）
# XOM：2026 年 5 月起由 ExxonMobil Holdings（2115436）申報，舊 Exxon Mobil Corp（34088）到 26Q1；BLK：2024 年 10 月起新 BlackRock（2012383），舊 BlackRock Finance（1364742）到 24Q2
CIK_OLD = {2115436: [34088], 2012383: [1364742]}


# 2026-12-01：已生效、但 SEC 還沒用新股數重述財報的分割（下一份 10-Q 才會重述，split_events() 抓不到；FinMind 股價又已經回溯調整，
# price_splits() 也看不到跳空）→ 手動補。{代號: [(新股數開始交易日, 倍數)]}。之後 SEC 重述時偵測到的同倍數分割（400 天內）會被這筆取代，不會重複除
SPLIT_MANUAL = {"SNDK": [("2026-11-20", 8)]}   # Sandisk 1 拆 8：11/19 收盤後生效、11/20 起以新股數交易（10/29 8-K）


def build_fin(cik, tk=None):
    cf = sec(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    for oc in CIK_OLD.get(cik, []):
        try:
            of = sec(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{oc:010d}.json")
        except Exception as e:
            print("舊 CIK", oc, "讀取失敗：", e, file=sys.stderr); continue
        for ns, tags in of.get("facts", {}).items():
            dst = cf.setdefault("facts", {}).setdefault(ns, {})
            for n, node in tags.items():
                d = dst.setdefault(n, {"units": {}})
                for u, rows in node.get("units", {}).items():
                    d.setdefault("units", {}).setdefault(u, [])
                    d["units"][u] = rows + d["units"][u]
    try:
        k = fill_missing(cik, cf)
        if k:
            print(f"CIK {cik}：companyfacts 漏收，直接讀 {k} 份財報 XBRL 補上")
            cf["_filled"] = k
    except Exception as e:
        print("fill_missing 失敗：", cik, e, file=sys.stderr)
    splits = split_events(cf)
    for d, n in SPLIT_MANUAL.get(tk, []):
        splits = [(d2, n2) for d2, n2 in splits if not (n2 == n and 0 <= days(d, d2) <= 400)] + [(d, n)]
    splits.sort()
    usd = lambda u: u == "USD"
    ps = lambda u: "/" in u and u.upper().startswith("USD")
    sh = lambda u: u == "shares"

    rev = merged(cf, REV, quarters)
    revA = merged(cf, REV, annuals)
    freq = "Q"
    if len([e for e in rev if days(e, dt.date.today().isoformat()) < 800]) < 4 and len(revA) >= 2:
        freq = "A"  # 只交 20-F/40-F：沒有季報
    pick = quarters if freq == "Q" else annuals
    rev = rev if freq == "Q" else revA
    gp, cost = merged(cf, GP, pick), merged(cf, COST, pick)
    opi, ni = merged(cf, OPI, pick), merged(cf, NI, pick)
    eps = merged(cf, EPS, pick, ps, adj=lambda r: r["val"] / split_factor(r["filed"], splits))
    shr_adj = lambda r: r["val"] * split_factor(r["filed"], splits)
    # 股數不能相加減：只用單季（3 個月）原始值，Q4 用全年加權平均股數
    shr_q = merged(cf, SHR, direct_quarters, sh, adj=shr_adj)
    shr_a = merged(cf, SHR, annuals, sh, adj=shr_adj)
    shr = {**shr_a, **shr_q} if freq == "Q" else shr_a
    capex = merged(cf, CAPEX, pick)
    ocf = merged(cf, OCF, pick)
    eq = merged(cf, EQ, instants)
    inv, ar = merged(cf, INV, instants), merged(cf, AR, instants)
    sbc = merged(cf, SBC, pick)
    cash_comb = merged(cf, CASH[:1], instants)          # 已含短投的科目
    cash, sti = merged(cf, CASH[1:], instants), merged(cf, STI, instants)
    # 債務：長期（含非流動）＋ 流動；LongTermDebt 本身多半已含一年內到期，取到它就不再加 LongTermDebtCurrent
    debt_t, debt_n, debt_c = merged(cf, DEBT_TOT, instants), merged(cf, DEBT_NC, instants), merged(cf, DEBT_CUR, instants)
    fyes = sorted(revA) or sorted(merged(cf, NI, annuals))
    fye = fyes[-1] if fyes else None

    rows = []
    for e in sorted(rev):
        r, filed, s, _ = rev[e]
        if not r or r <= 0:
            continue
        g = gp.get(e, (None,))[0]
        if g is None and e in cost:
            g = r - cost[e][0]
        n = ni.get(e, (None,))[0]
        ep = None
        if e in eps:
            ep = eps[e][0]
        shares = None
        if e in shr and shr[e][0]:
            shares = shr[e][0]
        if ep is None and n is not None and shares:
            ep = n / shares
        implied = n / ep if n and ep else None
        if shares is None or (implied and not 0.01 < abs(shares / implied) < 100):
            shares = implied or shares   # 申報股數與 淨利÷EPS 差上百倍（單位填錯）→ 用推算值
        pct = lambda v: None if v is None else round(v / r * 100, 1)
        cx = capex.get(e, (None,))[0]
        rows.append(dict(end=e, start=s, filed=filed, cal=cal_label(s, e) if freq == "Q" else f"FY{e[2:4]}",
                         fis=fiscal_label(e, fye) if freq == "Q" else f"FY{e[2:4]}",
                         rev=round(r / 1e6, 1), gm=pct(g), om=pct(opi.get(e, (None,))[0]), nm=pct(n),
                         eps=None if ep is None else round(ep, 3), sh=None if not shares else round(shares / 1e6, 2),
                         capex=None if cx is None else round(cx / 1e6, 1), ni=None if n is None else round(n / 1e6, 1),
                         ocf=None if (oc := ocf.get(e, (None,))[0]) is None else round(oc / 1e6, 1),
                         inv=_m(inv.get(e, (None,))[0]), ar=_m(ar.get(e, (None,))[0]), sbc=_m(sbc.get(e, (None,))[0]),
                         cash=_m(_cash(e, cash_comb, cash, sti)), debt=_m(_debt(e, debt_t, debt_n, debt_c))))
    # 2026-12-01：某季 EPS 與股數都沒申報（LEN FY25Q4：10-K 只有 A／B 股維度的 EPS）→ 淨利 ÷ 相鄰季（前一季優先）稀釋股數
    for i, x in enumerate(rows):
        if x["eps"] is None and x["ni"] is not None and not x["sh"]:
            nb = [y["sh"] for y in (rows[i - 1:i] + rows[i + 1:i + 2]) if y["sh"] and abs(days(x["end"], y["end"])) < 200]
            if nb:
                x["sh"] = nb[0]
                x["eps"] = round(x["ni"] / nb[0], 3)
    # 2026-12-01：16 週第一季（Kroger）用期中點標日曆季會撞號（Q2、Q3 都標成 Q3）→ 年底在 1～2 月的公司改用「會計年度 − 1＋會計季」
    if freq == "Q" and fye and int(fye[5:7]) in (1, 2) and len({x["cal"] for x in rows}) < len(rows):
        for x in rows:
            fy, fq = int(x["fis"][2:4]), x["fis"][-1]
            x["cal"] = f"{fy - 1:02d}Q{fq}"
    eqs = sorted((e, v / 1e6, f) for e, (v, f, _, _) in eq.items())
    return dict(name=cf.get("entityName", ""), freq=freq, fye=fye, splits=splits, q=rows,
                eq=[[e, round(v, 1), f] for e, v, f in eqs if e >= rows[0]["end"][:4] + "-01-01"] if rows else [])


# ---------- 股價 ----------
def price_splits(px, splits):
    """FinMind 的 Close 若未做分割調整，在分割日附近會有 ≈1/n 的跳空 → 回傳需要除的因子"""
    fix = []
    for d, n in splits:
        lo = (D(d) - dt.timedelta(days=200)).isoformat()
        win = [r for r in px if lo <= r["date"] <= d]
        for a, b in zip(win, win[1:]):
            if a["Close"] and b["Close"]:
                ratio = a["Close"] / b["Close"]
                if abs(ratio - n) / n < 0.12:
                    fix.append((b["date"], n))
                    break
    return fix


OHLC_DAYS = 760   # 日 K 檔保留約 3 年交易日（2 年區間的 MA200 要往前多 200 根才算得出）


def pick(r, *keys):
    """FinMind 欄位名不同版本大小寫不一（Open／open、High／max、Low／min、Volume／volume），依序取第一個有值的"""
    for k in keys:
        v = r.get(k)
        if v not in (None, "", 0):
            return v
    return None


def write_ohlc(tk, px, fix):
    """日 K（個股頁「K線」圖用）→ us/data/ohlc/{TICKER}.json
    k 欄位：[日期, 開, 高, 低, 收, 量]；價格依分割因子調整（同 Close 的作法），量乘回同一因子。
    開高低任一缺就整列略過只留收盤（o=h=l=c），避免畫出假影線。"""
    rows = []
    for r in px[-OHLC_DAYS:]:
        f = split_factor(r["date"], [(d, n) for d, n in fix]) if fix else 1
        c = r["Close"] / f
        o = pick(r, "Open", "open")
        h = pick(r, "High", "high", "max", "Max")
        l = pick(r, "Low", "low", "min", "Min")
        v = pick(r, "Volume", "volume", "Trading_Volume")
        rd = (lambda x: round(x, 2) if x >= 10 else round(x, 3))
        if o and h and l:
            o, h, l = o / f, h / f, l / f
            h, l = max(h, o, c), min(l, o, c)   # 防資料源偶發高低顛倒
        else:
            o = h = l = c
        rows.append([r["date"], rd(o), rd(h), rd(l), rd(c), int(round(v * f)) if v else None])
    keys = sorted(px[-1].keys()) if px else []
    out = dict(id=tk, updated=dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), src="FinMind USStockPrice",
               cols=["date", "o", "h", "l", "c", "v"], fields=keys,
               split=[[d, n] for d, n in fix], k=rows)
    d = OUT / "ohlc"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{tk}.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return len(rows)


def build(tk, cik_map, today=None):
    today = today or dt.date.today()
    cfg = CFG.get(tk, dict(theme="", flags="", tw=[]))
    cik = cik_map.get(tk)
    fin = build_fin(cik, tk) if cik else dict(name="", freq="Q", fye=None, splits=[], q=[], eq=[])
    px = finmind("USStockPrice", tk, f"{today.year - YEARS}-01-01")
    for old in PRICE_ALIAS.get(tk, []):
        have = {r["date"] for r in px}
        px += [r for r in finmind("USStockPrice", old, f"{today.year - YEARS}-01-01") if r["date"] not in have]
    px = sorted([r for r in px if r.get("Close")], key=lambda r: r["date"])
    if not px:
        raise RuntimeError("FinMind 沒有股價")
    fix = price_splits(px, fin["splits"])
    for r in px:
        r["c"] = r["Close"] / split_factor(r["date"], [(d, n) for d, n in fix]) if fix else r["Close"]
    try:
        print(f"{tk:5} ohlc {write_ohlc(tk, px, fix)} 根")
    except Exception as e:   # 日 K 失敗不影響主檔
        print(f"{tk:5} ohlc FAILED: {e}", file=sys.stderr)

    Q, EQS = fin["q"], fin["eq"]
    sfix = share_fix(tk, Q)
    if tk in ADR:   # 換算成每 ADR
        for x in Q:
            if x.get("eps") is not None:
                x["eps"] = round(x["eps"] * ADR[tk], 4)
            if x.get("sh"):
                x["sh"] = round(x["sh"] / ADR[tk], 3)
    need = 4 if fin["freq"] == "Q" else 1

    def ttm_at(day):
        av = [q for q in Q if q["filed"] <= day and q["eps"] is not None]
        if len(av) < need:
            return None
        last = av[-need:]
        if fin["freq"] == "Q" and days(last[0]["end"], last[-1]["end"]) > 300:  # 中間缺季
            return None
        return round(sum(q["eps"] for q in last), 4)

    def bvps_at(day):
        av = [e for e in EQS if e[2] <= day]
        sh = [q["sh"] for q in Q if q["filed"] <= day and q["sh"]]
        if not av or not sh:
            return None
        return av[-1][1] / sh[-1]

    # 月底收盤
    mon = {}
    for r in px:
        mon[r["date"][:7]] = r
    riv = []
    for k in sorted(mon):
        r = mon[k]
        c, t, b = r["c"], ttm_at(r["date"]), bvps_at(r["date"])
        riv.append([k, round(c, 2), None if t is None else round(t, 3), None if b is None else round(b, 2),
                    round(c / t, 1) if t and t >= 0.01 else None, round(c / b, 2) if b and b > 0 else None])
    last_r, prev_r = px[-1], px[-2] if len(px) > 1 else px[-1]
    t, b = ttm_at(last_r["date"]), bvps_at(last_r["date"])
    last = dict(date=last_r["date"], close=round(last_r["c"], 2), prev=round(prev_r["c"], 2),
                ttm=None if t is None else round(t, 3), bvps=None if b is None else round(b, 2),
                pe=round(last_r["c"] / t, 1) if t and t >= 0.01 else None,
                pb=round(last_r["c"] / b, 2) if b and b > 0 else None)
    stale = bool(Q) and days(Q[-1]["end"], today.isoformat()) > 500   # 最新一期財報超過 500 天（SEC 沒收到新年報）：舊 EPS 算出來的本益比會誤導，不算
    if stale:
        last["pe"] = last["pb"] = None
    q = [[x["cal"], x["fis"], x["rev"], x["gm"], x["om"], x["nm"], x["eps"], x["capex"], x["sh"], x["end"], x["filed"], x.get("ocf"),
          x.get("inv"), x.get("ar"), x.get("sbc"), x.get("cash"), x.get("debt")]
         for x in Q if x["end"] >= f"{today.year - YEARS - 1}-01-01"]
    note = []
    if not cik:
        note.append("SEC 查無此代號（可能剛上市尚未申報），沒有財報資料")
    if fin["freq"] == "A":
        note.append("外國發行人只交年報（20-F／40-F），財報為年度資料")
    elif cik and len(Q) < 4:
        note.append(f"上市不久，財報只有 {len(Q)} 季，歷史資料不足")
    if sfix:
        note.append("EPS 與股數為推算：SEC 沒有 B 股 EPS，用 淨利 ÷ 平均約當 B 股股數（A 股 ×1500，逐季內插）" if tk in SHARE_SET else
                    "EPS 與股數為推算：多類股公司只申報 class A 維度的 EPS，改用年報 淨利÷稀釋 EPS 推算股數（逐季內插）")
    if stale:
        note.append(f"SEC 最新財報只到 {Q[-1]['cal']}，資料過舊，本益比／淨值比不計算")
    if tk in ADR:
        note.append(f"ADR：1 ADR = {ADR[tk]} 股普通股，EPS、每股淨值已換算成每 ADR")
    if tk in PRICE_ALIAS:
        note.append("原代號 " + "、".join(PRICE_ALIAS[tk]) + "，股價歷史已合併")
    if fix:
        note.append("股價已依分割調整：" + "、".join(f"{d} 1拆{n}" for d, n in fix))
    elif fin["splits"]:
        note.append("EPS 已依分割調整：" + "、".join(f"{d[:7]} 1拆{n}" for d, n in fin["splits"]))
    return dict(id=tk, name=fin["name"], theme=cfg["theme"], cyclical="C" in cfg["flags"],
                demand="D" in cfg["flags"], tw=cfg["tw"], freq=fin["freq"], fye=fin["fye"], cik=cik,
                updated=dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), last=last, q=q, riv=riv, note=note)


def main():
    ids = [a.upper() for a in sys.argv[1:]] or STOCKS
    OUT.mkdir(parents=True, exist_ok=True)
    tick = sec("https://www.sec.gov/files/company_tickers.json")
    cik_map = {v["ticker"].upper(): int(v["cik_str"]) for v in tick.values()}
    ok, bad = [], []
    for tk in ids:
        try:
            d = build(tk, cik_map)
            (OUT / f"{tk}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), "utf-8")
            lq = d["q"][-1] if d["q"] else None
            L = d["last"]
            ok.append(dict(id=tk, name=d["name"], cn=CFG[tk]["cn"], theme=d["theme"], freq=d["freq"], n=len(d["q"]),
                           close=L["close"], chg=round((L["close"] / L["prev"] - 1) * 100, 2) if L["prev"] else None,
                           pe=L["pe"], pb=L["pb"], lq=lq[0] if lq else None, cyc=d["cyclical"], dem=d["demand"],
                           tw=d["tw"], date=L["date"]))
            print(f"{tk:5} ok  {d['name'][:28]:28} close={d['last']['close']} pe={d['last']['pe']} "
                  f"pb={d['last']['pb']} q={lq[0] if lq else '-'}({lq[1] if lq else ''}) rev={lq[2] if lq else '-'} "
                  f"eps={lq[6] if lq else '-'} {';'.join(d['note'])}")
        except Exception as e:
            bad.append(tk)
            print(f"{tk:5} FAILED: {e}", file=sys.stderr)
        time.sleep(0.5)
    idx, idx_x = OUT / "index.json", OUT / "index_x.json"
    old = [s for p in (idx, idx_x) if p.exists() for s in json.loads(p.read_text("utf-8"))]
    m = {s["id"]: s for s in old if s["id"] in CFG}
    m.update({s["id"]: s for s in ok})
    xs = set(IDX_X)
    idx.write_text(json.dumps([m[t] for t in STOCKS if t in m and t not in xs], ensure_ascii=False), "utf-8")
    idx_x.write_text(json.dumps([m[t] for t in IDX_X if t in m], ensure_ascii=False), "utf-8")
    print(f"完成 {len(ok)}／{len(ids)}，失敗：{bad}")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
