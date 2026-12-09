"""交通位置圖：所有版本的參數（11-25 john：「多做一些版本也多留一些材料以後可以活用，參數也都記下來」）。
改圖只改這支；render.py 照這裡出圖，每張圖另存一份 *_params.json（含實際算出的相機與各地點像素位置）。

座標：經緯度 (lon, lat)，WGS84。畫面座標：「設計稿像素」＝成品寬度 / dscale；dx/dy 是卡片左上角相對錨點的位移。
"""
from overlay import BLUE, GOLD, GOLD_D, GREEN, INK, MUTED, NAVY, ORANGE, RED, TEAL, BROWN  # noqa

# ---------- 地點（經緯度）----------
PLACES = {
    "store": (121.520126, 25.030625),          # 羅斯福路一段 105 號（官網 STORE_GEO），在史坦威大樓 1 樓（john 11-25 確認）
    "store_top": (121.520126, 25.030625),       # 大頭針插在史坦威大樓頂（高度 STORE_TOP_Z）
    "台北車站": (121.51747, 25.04624), "台大醫院站": (121.51618, 25.04165), "中正紀念堂站": (121.51755, 25.0337),
    "古亭站": (121.52272, 25.02672), "小南門站": (121.51081, 25.0359), "東門站": (121.52926, 25.03384),
    "西門站": (121.50861, 25.04271), "善導寺站": (121.52342, 25.04476),
    "中正紀念堂站3號出口": (121.51891, 25.03218), "中正紀念堂站2號出口": (121.51825, 25.03247),
    "古亭站6號出口": (121.52229, 25.02755), "古亭站7號出口": (121.52174, 25.02773),
    "臺大醫院": (121.51877, 25.04007),          # 東址（H 標在這）
    "婦幼院區": (121.519, 25.02896), "婦幼院區門口": (121.5185, 25.0291), "和平院區": (121.5064, 25.03523),
    "南門市場": (121.51823, 25.03234),          # 南門大樓，羅斯福路一段 8 號
    "中正紀念堂": (121.52175, 25.03458), "公車站_羅斯福潮州街口": (121.52022, 25.02999),
    "公車站_捷運中正紀念堂站": (121.51939, 25.031), "公車道_古亭前": (121.5215, 25.0288),
}
STORE_TOP_Z = 52                               # 史坦威大樓 15 樓 ≈ 52 m
# 11-25 23:1x john：「中正門市不要建築物，只要圖示就好」→ 門市大樓不畫，大頭針直接插在門市地面
# "none"＝不畫門市大樓（只留大頭針）；"plain"＝畫成一般灰色大樓、針插樓頂；"gold"＝金色大樓、針插樓頂（11-25 舊版）
STORE_BUILDING = "none"
STORE_PIN_Z = 0 if STORE_BUILDING == "none" else STORE_TOP_Z

# ---------- 寫在圖上的數字（john 11-25：捷運站步行時間各減 1 分鐘）----------
# 道路網量的距離：3 號出口 279 m、6 號出口 451 m、婦幼院區 334 m、南門市場 336 m（walk.py；人行道與斑馬線沒算，略長）
FACTS = {
    "cks3_min": 3,      # 中正紀念堂站 3 號出口 → 門市（原 4，john 改 3）
    "gt6_min": 5,       # 古亭站 6 號出口 → 門市（原 6，john 改 5）
    "fy_min": 5,        # 聯合醫院婦幼院區
    "mk_min": 5,        # 南門市場
    "tpe_stops": 2,     # 中正紀念堂 → 台北車站（紅線 R08→R09→R10）
    "ntuh_stops": 1,    # 中正紀念堂 → 台大醫院（紅線）
    "hp_stops": 1,      # 中正紀念堂 → 小南門（綠線）
    "credit": "地圖資料 © OpenStreetMap 貢獻者｜步行時間為約略值，僅供參考",
}

# 卡片文字（各版本共用；短版給小圖）。11-26 john「文字方塊都優化一下」：
#   步行時間用卡片主色＋粗體跳出來；醫院、台北車站、和平院區用小一號的「minor」卡（CARD_STYLE）；商圈（南門市場、南昌路）拿掉
def card_rows(key, short=False):
    F = FACTS
    walk = lambda pre, n, col, sz: ("r", [(pre, sz, False, INK), (f"{n} 分鐘", sz + 2, True, col)])
    rows = {
        "store": [("t", "韻譯助聽器", 18, True, GOLD_D), ("t", "睿聲中正門市", 34, True, INK),
                  ("t", "台北市中正區羅斯福路一段105號", 17, False, MUTED)],
        "cks": [("p", [("R08", RED), ("G10", GREEN)], "中正紀念堂站", 24, True, INK), walk("3號出口　步行約 ", F["cks3_min"], RED, 18)],
        "gt": [("p", [("G09", GREEN), ("O05", ORANGE)], "古亭站", 24, True, INK), walk("6號出口　步行約 ", F["gt6_min"], GREEN, 18)],
        "bus": [("t", "羅斯福路公車專用道", 22, True, NAVY), ("t", "羅斯福路幹線等多線公車　門市旁就有站牌", 17, False, INK)],
        "tpe": [("p", [("R10", RED), ("BL12", BLUE)], "台北車站", 20, True, INK),
                ("t", f"紅線 {F['tpe_stops']} 站直達｜轉台鐵・高鐵・機場捷運", 15, False, MUTED)],
        "ntuh": [("t", "臺大醫院", 18, True, TEAL), ("t", f"紅線 {F['ntuh_stops']} 站（台大醫院站）", 15, False, INK)],
        "fy": [("t", "聯合醫院 婦幼院區", 18, True, TEAL), walk("步行約 ", F["fy_min"], TEAL, 15)],
        "hp": [("t", "聯合醫院 和平院區", 18, True, TEAL), ("t", f"綠線 {F['hp_stops']} 站（小南門站）", 15, False, INK)],
    }
    short_rows = {
        "store": [("t", "韻譯助聽器", 18, True, GOLD_D), ("t", "睿聲中正門市", 32, True, INK)],
        "cks": [("p", [("R08", RED), ("G10", GREEN)], "中正紀念堂站", 24, True, INK), walk("3號出口 步行 ", F["cks3_min"], RED, 19)],
        "gt": [("p", [("G09", GREEN), ("O05", ORANGE)], "古亭站", 24, True, INK), walk("6號出口 步行 ", F["gt6_min"], GREEN, 19)],
        "bus": [("t", "羅斯福路公車專用道", 21, True, NAVY), ("t", "門市旁就有站牌", 18, False, INK)],
        "fy": [("t", "聯合醫院婦幼院區", 18, True, TEAL), walk("步行 ", F["fy_min"], TEAL, 16)],
        "ntuh": [("t", "臺大醫院", 18, True, TEAL), ("t", f"紅線 {F['ntuh_stops']} 站", 16, False, INK)],
        "tpe": [("p", [("R10", RED)], "台北車站", 20, True, INK), ("t", f"紅線 {F['tpe_stops']} 站直達", 16, False, MUTED)],
        "hp": [("t", "聯合醫院和平院區", 18, True, TEAL), ("t", f"綠線 {F['hp_stops']} 站", 16, False, INK)],
    }
    return (short_rows if short else rows)[key]


CARD_STYLE = {"cks": "main", "gt": "main", "bus": "main", "fy": "minor", "ntuh": "minor", "tpe": "minor", "hp": "minor"}
MARKET_HIGHLIGHT = False     # 11-26 john「商圈都不要了」：南門市場不再上棕色、不放卡片；南昌路色帶不畫
# 焦點（11-26 john「仍然感覺失焦」）：門市為中心，地面 r0 公尺內清楚、到 r1 漸漸淡成底色，最外面淡 s
FOCUS_WIDE = dict(r0=560, r1=1500, s=0.55)
FOCUS_NEAR = dict(r0=330, r1=900, s=0.5)

ACCENT = {"store": GOLD, "cks": RED, "gt": GREEN, "tpe": RED, "bus": NAVY, "ntuh": TEAL, "fy": TEAL, "hp": TEAL}
# 卡片錨點：(地點, 高度 m, 圖示)
ANCHOR = {"cks": ("中正紀念堂站", 0, None), "gt": ("古亭站", 0, None), "tpe": ("台北車站", 0, None),
          "bus": ("公車道_古亭前", 0, "bus"), "ntuh": ("臺大醫院", 40, "H"), "fy": ("婦幼院區", 30, "H"),
          "hp": ("和平院區", 30, "H")}

LANDMARKS_ALL = [("中正紀念堂", (121.52175, 25.0349), 22), ("國家音樂廳", (121.51866, 25.03703), 15),
                 ("國家戲劇院", (121.51759, 25.03527), 15),
                 ("植物園", (121.5095, 25.0315), 17), ("二二八和平公園", (121.5150, 25.0410), 16),
                 ("總統府", (121.5119, 25.0401), 15), ("建國中學", (121.5134, 25.0293), 14)]
# 11-26 john「商圈都不要了」：拿掉南昌路商圈、永康街、榕錦時光生活園區
NEAR_LANDMARKS = ["中正紀念堂", "國家戲劇院", "建國中學"]
WIDE_FIT = ["store", (121.5170, 25.0478), (121.5162, 25.0414), "古亭站", "和平院區", "中正紀念堂", "婦幼院區"]   # 第一版取景點（台北車站北側、台大醫院）
LEGEND_ALL = ["mrt", "R", "G", "O", "BL", "bus", "walk_fy"]

# ---------- 版本 ----------
# 11-25 晚 john：卡片不要離太遠 → 卡片貼近錨點，引線短；站卡的錨點＝出口站牌上緣（中正紀念堂 3 號、古亭 6 號）
# frame：fit＝這些地點（含 60 m 高）都入鏡＋留邊；或 center＋scale（成品 px/m）＋at（中心放在畫面的比例位置）
PRESETS = {
    "wide": dict(
        desc="橫式 16:9｜官網電腦版、FB 連結、簡報", w=2400, h=1350, ss=3, heading=40, elev=42,
        frame=dict(fit=WIDE_FIT, mx=(0.10, 120), my=(0.16, 120), top=1.2, bottom=0.8),
        fs=1.2, lw=1.0, dscale=1.0,
        cards={"cks": (-500, -60), "gt": (30, 50), "tpe": (40, -120), "bus": (70, -175), "ntuh": (40, -100),
               "fy": (-60, 75), "hp": (-140, 60), "store": (-40, -180)}, pin=1.6, focus=FOCUS_WIDE,
        short=False, labels=[n for n, _, _ in LANDMARKS_ALL], minor_stations=True,
        title=dict(x=40, y=36, rows="full"), legend=dict(x=40, y=-40, items=LEGEND_ALL), compass=(-70, 76), notes=[]),
}

_UP_NOTE = "往臺大醫院 紅線 1 站・台北車站 2 站"
PRESETS.update({
    "mobile": dict(
        desc="直式 4:5｜官網手機版、FB／IG 貼文", w=1080, h=1350, ss=3, heading=40, elev=42,
        frame=dict(center=(121.5203, 25.0303), scale=1.05, at=(0.5, 0.56)), fs=1.45, lw=0.9, dscale=1.0, fade=(0.05, 0.16, 0.06),
        cards={"cks": (-263, -162), "gt": (-132, 84), "bus": (-129, -146), "fy": (-114, 48), "store": (-40, -165)}, pin=1.6,
        focus=dict(r0=380, r1=900, s=0.5),
        short=True, labels=["中正紀念堂"], minor_stations=False,
        title=dict(x=24, y=24, rows="short"), legend=None, compass=(-56, 70),
        notes=[dict(text=_UP_NOTE, x=24, y=262, arrow=130, sz=17)]),
    "story": dict(
        desc="直式 9:16｜LINE、IG／FB 限時動態、手機桌布", w=1080, h=1920, ss=3, heading=335, elev=44,
        frame=dict(fit=["store", "古亭站", "中正紀念堂站", "台大醫院站", "台北車站", "婦幼院區", "南門市場"],
                   mx=(0.18, 60), my=(0.05, 60), top=3.2, bottom=1.4),
        fs=1.45, lw=0.9, dscale=1.0, fade=(0.05, 0.14, 0.05),
        cards={"tpe": (-255, -128), "ntuh": (40, -30), "cks": (-348, -124), "fy": (-224, 46),
               "bus": (59, -92), "gt": (77, -4), "store": (55, -95)}, pin=1.4, focus=dict(r0=520, r1=1500, s=0.5),
        short=True, labels=["二二八和平公園"], minor_stations=False,
        title=dict(x=24, y=24, rows="short"), legend=None, compass=(-56, 70), notes=[]),
    "square": dict(
        desc="方形 1:1｜LINE 官方帳號、Google 商家相片、FB 貼文", w=1200, h=1200, ss=3, heading=40, elev=42,
        frame=dict(center=(121.5198, 25.0310), scale=1.0, at=(0.5, 0.55)), fs=1.35, lw=0.9, dscale=1.0, fade=(0.05, 0.16, 0.06),
        cards={"cks": (-217, -147), "fy": (-123, 52), "bus": (-128, -151), "gt": (-118, 87), "store": (-40, -158)}, pin=1.6,
        focus=dict(r0=400, r1=950, s=0.5),
        short=True, labels=["中正紀念堂"], minor_stations=False,
        title=dict(x=24, y=24, rows="short"), legend=None, compass=(-56, 70),
        notes=[dict(text=_UP_NOTE, x=24, y=250, arrow=130, sz=17)]),
    "og": dict(
        desc="分享縮圖 1200×630｜網頁分享到 LINE／FB 時的預覽圖", w=1200, h=630, ss=3, heading=40, elev=42,
        frame=dict(center=(121.5203, 25.0303), scale=0.66, at=(0.60, 0.60)), fs=1.25, lw=0.8, dscale=1.0, fade=(0.04, 0.12, 0.08),
        cards={"cks": (-341, 57), "gt": (-70, 71), "store": (-40, -151)}, pin=1.5, focus=dict(r0=420, r1=1000, s=0.45),
        short=True, labels=[], minor_stations=False, walk_fy=False,
        title=dict(x=24, y=24, rows="tagline"), legend=None, compass=None, credit="bl", notes=[]),
    "print": dict(
        desc="A4 橫式 300dpi（3508×2480）｜傳單、海報、門市張貼", w=3508, h=2480, ss=2, heading=40, elev=42,
        frame=dict(fit=WIDE_FIT, mx=(0.10, 120), my=(0.16, 120), top=1.2, bottom=0.8),
        fs=1.25, lw=1.0, dscale=3508 / 2400,
        cards={"cks": (-500, -60), "gt": (-57, 73), "tpe": (40, -120), "bus": (70, -175), "ntuh": (40, -100),
               "fy": (-121, 50), "hp": (40, -30), "store": (-40, -185)}, pin=1.6, focus=FOCUS_WIDE,
        short=False, labels=[n for n, _, _ in LANDMARKS_ALL], minor_stations=True,
        title=dict(x=40, y=36, rows="full"), legend=dict(x=40, y=-40, items=LEGEND_ALL), compass=(-70, 76), notes=[]),
    "near": dict(
        desc="近景 16:9｜門市周邊怎麼走（出口、公車站、婦幼院區）", w=2400, h=1350, ss=3, heading=40, elev=42,
        frame=dict(center=(121.5202, 25.0304), scale=2.1, at=(0.52, 0.55)), fs=1.25, lw=1.4, dscale=1.0,
        cards={"cks": (20, -200), "gt": (-200, 70), "bus": (60, -150), "fy": (104, -42), "store": (-40, -185)}, pin=1.9, focus=FOCUS_NEAR,
        short=False, labels=NEAR_LANDMARKS, minor_stations=False,
        title=dict(x=40, y=36, rows="full"), legend=dict(x=40, y=-40, items=["mrt", "R", "G", "O", "bus", "walk_fy"]),
        compass=(-70, 76), notes=[dict(text=_UP_NOTE, x=24, y=430, arrow=160, sz=18)]),
})
