"""從 presets.py 產生 README.md（參數紀錄），改了參數重跑這支就同步。用法：.venv/bin/python make_readme.py"""
import json

import presets as PR
import render as R
from overlay import BLUE, BROWN, GOLD, GOLD_D, GREEN, LINE_W, NAVY, ORANGE, RED, TEAL

hexc = lambda c: "#%02x%02x%02x" % tuple(c[:3])


def frame_txt(fr):
    if "fit" in fr:
        names = [n if isinstance(n, str) else f"({n[0]}, {n[1]})" for n in fr["fit"]]
        return f"fit：{'、'.join(names)}；邊界 mx={fr['mx']} my={fr['my']} 上×{fr.get('top', 1)} 下×{fr.get('bottom', 1)}"
    c = fr["center"]
    return f"center：{c}；{fr['scale']} px/m；中心放在畫面 {fr.get('at', (0.5, 0.5))}"


L = []
w = L.append
w("# 睿聲中正門市 交通位置圖（產生器與參數紀錄）")
w("")
w("由 `make_readme.py` 從 `presets.py` 自動產生，請不要手改這份檔案。要改參數就改 `presets.py`，再跑 `.venv/bin/python make_readme.py`。")
w("")
w("## 由來")
w("- 2026-11-25 john 給 4 張 Google 地圖 3D 截圖（`/home/john/y1web/docs/地圖含／不含標籤1、2.png`），要整合成專業交通示意圖。")
w("- 要突顯：捷運紅線、綠線；中正紀念堂站、古亭站；羅斯福路公車幹線；臺大醫院、聯合醫院婦幼院區、和平院區；台北車站。")
w("- 要處理截圖裡「沒 3D 化的建築」：這裡每棟建築都依 OSM 樓層數拉高，沒寫樓層的給 3～4 層預設，所以整張都是立體的。")
w("- （11-25 曾加「保養完順路逛：南門市場、南昌路商圈」，11-26 john 說商圈都不要了，已拿掉）")
w("- john 11-25：捷運站改用**台北捷運站圖示**（白底圓角牌＋官方藍綠標誌，下面尖角指到車站）。標誌檔 `ref/mrt_mark.png`，來源 Wikimedia Commons「File:Taipei mrt logo.svg」：著作權公眾領域，但是臺北大眾捷運股份有限公司的註冊商標，只拿來標示車站位置，不改圖形、不當本店標誌（`ref/README.txt`）。")
w("- john 11-25：捷運線不能壓到門市的史坦威大樓 → render_base 另畫門市大樓遮罩（被前面建築擋住的部分不算），捷運線、公車道、南昌路色帶在遮罩內變透明，大樓蓋在線上面。其他建築維持線在上面（才看得清楚路線）。")
w("- john 11-25 晚：①紅線、橘線有分叉 → OSM 把上下行兩條隧道分開畫，`metro.centerlines()` 把同一條線的兩軌合成一條中心線（25 m 內取中間、平滑 24 m）；不同線在同一走廊並行（紅＋橘往東門、綠＋橘在古亭）時，`metro.separate()` 在畫面上把後畫的線推到旁邊並排（中心距＝兩線半寬＋1.5 px），不互相蓋住。②捷運線變細：`overlay.LINE_W` 紅綠橘 7、藍 6（原 11／9／8），白邊＋4。③公車道不要顏色 → 拿掉藏青色帶，只留公車圖示和說明卡（圖例改成公車圖示）。④捷運標誌直接標在中正紀念堂 3 號、古亭 6 號出口（`layout.PIN_AT`），站牌右邊加深色出口號碼方塊；原本的出口號碼小方塊拿掉。⑤卡片貼近錨點；引線改成卡片主色＋白邊、接到站牌或圖示最近的邊（重疊時變成水平／垂直線），只有接到點的才畫圓點。")
w(f"- john 11-25 23:1x：「中正門市不要建築物，只要圖示就好」→ `presets.STORE_BUILDING = \"{PR.STORE_BUILDING}\"`：門市大樓不畫（那塊地留空），金色大頭針插在門市地面（`STORE_PIN_Z`），大頭針放大到 1.4 倍。要恢復可改成 \"plain\"（一般灰色大樓、針插樓頂）或 \"gold\"（金色大樓）。大樓不畫時門市遮罩是空的，捷運線照常畫。")
w("- john 11-25 23:3x：「門市圖釘看起來很粗糙、不夠明顯」→ `overlay.O.pin()` 重畫：cairosvg 畫的金色水滴形（漸層＋白邊＋深金外框），頭部白圈放**官網的耳朵標誌**（`ref/store_logo_mark.svg`，取自 y1web/static/img/logo-mark.svg），後面墊白色光暈，地面加金色光圈（透視橢圓＋中心點）標出門市位置；寬 80×pin 倍率（設計稿 px），預設 pin＝1.4、限時動態 1.2、門市近景 1.7、交通簡圖 1.05。")
w("- john 11-26：門市文字方塊「用比較特別的，但也不要太誇張」→ `overlay.O.store_card()`：淡暖白底 #FFFAEC＋2.2 px 金框（官網金 #DCAA10）＋圓角 12＋左邊放官網耳朵標誌（跟大頭針同一個，高度＝文字區 66%），引線深金色；其他卡片維持白底＋左邊色條。交通簡圖的橘線改成往右轉（標「橘線往東門 →」），不再直直往上碰到門市卡片。")
w("- john 11-26 早：「門市圖釘不夠明顯，不採用店的 ICON（金色圖釘）」，要類似 pixtastock 109349972 的地圖圖釘 → `overlay.O.pin()` 改成紅色圓頭（#EE2A1B，比捷運紅線偏橘亮）＋白色圓心＋細長針、白色外框、地面小影子（自己畫，沒用那張圖）；店的耳朵標誌只放在門市文字方塊裡（`store_card`）。寬 56×pin 倍率（預設 1.4、限時動態 1.2、門市近景 1.7、交通簡圖 1.05）。上一版金色圖釘在 overlay.py.bak-v6。")
w("- john 11-26 早：「仍然感覺失焦，把 icon 做到圖釘中，文字方塊都優化一下。商圈都不要了」→ ①圖釘圓頭裡放官網耳朵標誌（紅外圈＋細白圈＋藏青標誌），寬 60×pin（預設 1.6、限時動態 1.4、分享縮圖 1.5、門市近景 1.9、簡圖 1.25）；②焦點 `render.focus()`：門市為中心，地面 r0 公尺內清楚、到 r1 漸淡成底色（`presets.FOCUS_*`、各版本 focus），`_底圖.png` 保留沒淡出的；③文字方塊分三級 `overlay.O.STYLES`：門市＝官網藏青底白字（全圖唯一深色卡，放在圖釘正上方，引線一小段直線）、捷運站／公車＝白底細框＋6 px 色條、醫院／台北車站／和平院區＝小一號淡卡（`presets.CARD_STYLE`）；步行分鐘數用卡片主色加粗放大；④商圈拿掉：南門市場卡片與棕色建築（`MARKET_HIGHLIGHT=False`）、南昌路色帶、南昌路商圈／永康街／榕錦時光地名、圖例那一行；交通簡圖同步。")
w("- john 確認門市在**史坦威大樓**（1 樓）；捷運站步行時間依 john 指示各減 1 分鐘。")
w("- **沒有用 Google 截圖做圖**：Google 地圖條款不准修改截圖或做衍生圖。改用 OpenStreetMap 資料自己畫，圖上必須留「地圖資料 © OpenStreetMap 貢獻者」。")
w("")
w("## 資料")
w(f"- 來源：{R.DATA_NOTE['source']}；授權：{R.DATA_NOTE['license']}")
w(f"- 抽取範圍（extract.py）：{json.dumps(R.DATA_NOTE['bbox'], ensure_ascii=False)} → `osm/area.json`")
w(f"- 特別處理的 OSM 物件：{json.dumps(R.DATA_NOTE['osm_ids'], ensure_ascii=False)}")
w("- 捷運線：OSM 路線 relation（淡水信義線、松山新店線、中和新蘆線、板南線）；公車專用道：道路名稱「羅斯福路公車專用道」；南昌路商圈：南昌路一段＋二段北段。")
w("")
w("## 寫在圖上的數字（presets.FACTS）")
w("| 鍵 | 值 | 說明 |")
w("|---|---|---|")
notes = {"cks3_min": "中正紀念堂站 3 號出口 → 門市（道路網量 279 m；原算 4，john 11-25 改 3）",
         "gt6_min": "古亭站 6 號出口 → 門市（道路網量 451 m；原算 6，john 11-25 改 5）",
         "fy_min": "門市 → 聯合醫院婦幼院區（334 m）", "mk_min": "門市 → 南門市場（336 m）",
         "tpe_stops": "中正紀念堂 → 台北車站（R08→R09→R10）", "ntuh_stops": "中正紀念堂 → 台大醫院", "hp_stops": "中正紀念堂 → 小南門（綠線）",
         "credit": "右下角來源字（OSM 授權要求，不能拿掉）"}
for k, v in PR.FACTS.items():
    w(f"| `{k}` | {v} | {notes.get(k, '')} |")
w("")
w("出口選 3 號、6 號：官網服務據點頁寫的，而且兩個都在門市同一側（不用過羅斯福路）。")
w("")
w("## 版本")
w("| 版本 | 尺寸 | 用途 | 方位／俯角 | 取景 | 字級 fs | 線條 lw | 設計稿縮放 |")
w("|---|---|---|---|---|---|---|---|")
for n, p in PR.PRESETS.items():
    w(f"| `{n}` | {p['w']}×{p['h']}（{p['ss']} 倍超取樣） | {p['desc']} | {p['heading']}°／{p['elev']}° | {frame_txt(p['frame'])} | {p['fs']} | {p.get('lw', 1)} | {round(p.get('dscale', 1), 4)} |")
w("")
w("方位＝相機朝向（0 北、90 東）；40° 是往東北看（中正紀念堂在左上、古亭在右）；335° 是往北北西看（限時動態版，羅斯福路變直的）。")
w("")
w("### 各版本的卡片與標籤")
for n, p in PR.PRESETS.items():
    w(f"- `{n}`：卡片 {json.dumps(p['cards'], ensure_ascii=False)}；短版文字 {p['short']}；地標 {'、'.join(p['labels']) or '無'}；"
      f"標題 {p.get('title') and p['title']['rows']}；圖例 {'有' if p.get('legend') else '無'}；指北 {'有' if p.get('compass') else '無'}；"
      f"邊緣註記 {[nt['text'] for nt in p.get('notes', [])] or '無'}")
w("")
w("卡片位置 `(dx, dy)` 是卡片左上角相對錨點的位移（設計稿像素）。錨點在 `presets.ANCHOR`，文字在 `presets.card_rows`。")
w("")
w("### 交通簡圖（schematic.py）")
w("- 1200×1200，捷運路線圖風格的平面示意，不照實際比例；羅斯福路畫成橫的（左＝往中正紀念堂、右＝往古亭），上方是門市這一側，下方是南昌路那側。")
w("- 版面座標在 `schematic.py` 的 `P`（設計稿像素），文字數字跟立體圖共用 `presets.FACTS`／`card_rows`。輸出 `<素材>/schematic/`。")
w("")
w("## 地點（presets.PLACES，經緯度）")
for k, v in PR.PLACES.items():
    w(f"- {k}：{v}")
w("")
w("## 配色")
for name, c in [("門市金（官網 --gold）", GOLD), ("門市金深", GOLD_D), ("官網藏青（公車圖示、公車卡片字）", NAVY), ("淡水信義線", RED), ("松山新店線", GREEN),
                ("中和新蘆線", ORANGE), ("板南線", BLUE), ("醫院", TEAL), ("南門市場／南昌路", BROWN)]:
    w(f"- {name}：`{hexc(c)}`")
for k in ("ground", "road", "roof", "wall_l", "wall_d", "green", "h_roof", "s_roof", "m_roof", "cks_roof"):
    w(f"- 底圖 {k}：`{hexc(R.C[k])}`")
w(f"- 捷運線寬（設計稿 px，再乘各版本 lw）：{LINE_W}")
w("- 字型：Noto Sans CJK TC（Bold／Regular，/usr/share/fonts/opentype/noto）")
w("")
w("## 相機公式（要在成品上加東西時用；每張圖的 `*_params.json` 有實際數字和各地點像素位置）")
w("- 以門市為原點：x＝(lon−lon0)×111320×cos(lat0)，y＝(lat−lat0)×110574（公尺）")
w("- 旋轉：xr＝x·cos h − y·sin h，yr＝x·sin h + y·cos h（h＝方位）")
w("- 投影（正交斜視）：px＝xr·k＋ox，py＝−(yr·sin e＋z·cos e)·k＋oy（e＝俯角，z＝高度 m，k＝px/m）")
w("")
w("## 輸出")
w(f"- 全部在 `{R.OUTROOT}/<版本>/`：")
w("  - `<版本>.png／.webp／.jpg`：成品")
w("  - `<版本>_底圖.png`：只有立體街景，沒有任何線條和字（做影片背景、簡報、重新設計用）")
w("  - `<版本>_路線.png`：底圖＋捷運線、南昌路色帶、步行虛線（沒有字）")
w("  - `<版本>_標籤層.png`：透明背景，只有線條、卡片、文字（可疊到別的底圖上）")
w("  - `<版本>_params.json`：這張圖的全部參數、相機、各地點在成品上的像素位置、量到的步行距離")
w("- 成品另外複製一份到 `/home/john/y1web/docs/交通位置圖/`（素材在那邊的「素材」捷徑）。")
w("")
w("## 重跑")
w("```")
w("cd /home/john/studio/web/transit_map")
w(".venv/bin/python render.py                 # 全部版本")
w(".venv/bin/python render.py mobile story    # 指定版本")
w(".venv/bin/python render.py near --draft    # 1 倍快速草稿 → out/draft_near.png")
w(".venv/bin/python render.py near --reuse    # 相機沒變就沿用上次底圖，只重畫標籤")
w(".venv/bin/python extract.py                # 換新的 OSM 資料後重抽（先下載 osm/taiwan-latest.osm.pbf）")
w(".venv/bin/python make_readme.py            # 更新這份說明")
w("```")
w("")
w("## 程式")
w("- `extract.py`：從台灣 OSM 抽範圍內的建築、道路、綠地、捷運、站點、醫院")
w("- `render.py`：相機、立體底圖、輸出各種檔案")
w("- `overlay.py`：捷運線、公車道、南昌路色帶、步行虛線、圖示、卡片元件")
w("- `layout.py`：依版本設定放站點、出口、地標、卡片、標題、圖例、指北、來源")
w("- `presets.py`：**所有參數**")
w("- `metro.py`：捷運線整理（上下行合成一條、不同線並排）")
w("- `walk.py`：道路網最短路（量步行距離）")
w("- `schematic.py`：交通簡圖")
w("- `where.py`：查經緯度在某張圖上的像素位置；`where.py <版本>_params.json x y [dscale]` 反算設計稿像素的經緯度（排 label_at 用）")
open("README.md", "w").write("\n".join(L) + "\n")
print("README.md", len(L), "行")
