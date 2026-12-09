"""每日聽力知識影片：畫面＋排時間＋合成＋品質檢查。用法：render_slides.py <資料夾>

v2（2026-11-15，john：「開頭 10 秒純色沒有圖片、後續圖片沒有滿版、語音為 AI 合成的文字不要顯示，
其餘不專業的地方你幫他看一下……以後不要再發生」；「可以把圖換成剛提供的店面和店長照」；「耳機可以用我們的商品照」）
規範寫在 影片規範.md，品質檢查在 qa_video.py；檢查沒過就**不放進成品資料夾**。

畫面規則（每一頁都滿版、都有圖）：
- 第 1 頁（標題）：店長在睿聲櫃檯（assets/brand/mgr_reception.png）
- 中間頁：講到門市／驗配師／檢查 → 店長在櫃檯說明；其他 → 官網商品照（只用 assets/brand/products 看不到品牌字的款）
- 最後一頁（邀請）＝片尾：門市外觀＋店名、電話、地址、營業時間、官網，旁白念完停 2 秒（不放「AI 合成」之類字樣）
- slides.json 某頁有 "visual": "<真實照片路徑>" 就用它（夜班 AI 背景圖不再自動使用）
動態：背景緩慢推近（Ken Burns），文字在半透明深色面板上，頁與頁之間 0.5 秒淡入淡出。
"""
import json
import os
import shutil
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = sys.argv[1]
W, H = 1280, 720
BW, BH = 2560, 1440                      # 背景畫兩倍大，推近時不糊、不抖
FPS = 25
FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = "/home/john/studio/knowledge"
BRAND = f"{ROOT}/assets/brand"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
TC = 3                                   # .ttc 裡繁體中文（TC）的索引
RED = (200, 32, 47)                      # 睿聲招牌紅
WHITE = (255, 255, 255)
SOFT = (236, 236, 236)
PANEL = (16, 18, 20, 168)                # 文字面板：深色、約 66% 不透明
STORE = "睿聲助聽器中正店"                 # john 11-15：片尾用真實店名
STORE_INFO = {"phone": "02-2341-5968", "address": "台北市中正區羅斯福路一段105號",
              "hours": "週一至週六 09:00–18:00", "site": "y1ear.com"}
GAP, PAD_START, PAD_END = 0.35, 0.5, 0.8
XFADE = 0.5
sys.path.insert(0, BRAND)
import make_storefront                   # noqa: E402  片尾門市照：真實照片＋每支換一句宣導跑馬燈（john 11-15「每次都變化吧」）
END_FY = 0.06                            # 直向取上方，招牌完整入鏡
END_SWITCH = 0.5                         # 跑馬燈：前一半時間本業句、後一半宣導句
END_INFO_Y = 546                         # 店家資訊在畫面下方（旁白念完才出現，不和字幕重疊）
END_HOLD = 3.0                           # 最後一頁旁白念完再停幾秒，讓人看清楚店家資訊
SUB_SIZE = 56                            # 字幕字級（libass 依字型上下高度縮放，實際字寬約 39px，長輩看得清楚）
SUB_MAX = 18                             # 字幕每行最多幾個字（台灣電視習慣 15～18 字）
SAFE_X = 56                              # 畫面左右安全邊界
SUB_TOP = H - 150                        # 字幕區（下方 150px）不放其他文字
SPEED = float(os.environ.get("KNOW_SPEED", 1.15))     # john 11-14：「語音速度有點慢」→ 加快 15%（atempo 不變調）
STORE_WORDS = ("門市", "驗配師", "店長", "檢查", "回診", "聽力師", "評估")


def font(path, size):
    return ImageFont.truetype(path, size, index=TC)


def wrap(text, f, width):
    dr = ImageDraw.Draw(Image.new("L", (1, 1)))
    out, line = [], ""
    for ch in text:
        if dr.textlength(line + ch, font=f) > width and line:
            out.append(line)
            line = ch
        else:
            line += ch
    return out + ([line] if line else [])


PUNCT = "，、；：。！？"


def balance(text, f, width):
    """斷行不留孤字：先照寬度算要幾行，兩行時挑最平均、優先在標點後斷的位置；更多行就平均切。"""
    lines = wrap(text, f, width)
    if len(lines) <= 1:
        return lines
    dr = ImageDraw.Draw(Image.new("L", (1, 1)))
    if len(lines) == 2:
        best = None
        for k in range(2, len(text) - 1):
            a, b = text[:k], text[k:]
            if dr.textlength(a, font=f) > width or dr.textlength(b, font=f) > width:
                continue
            score = abs(len(a) - len(b)) - (4 if a[-1] in PUNCT else 0)
            if best is None or score < best[0]:
                best = (score, [a, b])
        if best:
            return best[1]
    n = len(lines)
    k = -(-len(text) // n)
    return [text[i:i + k] for i in range(0, len(text), k)]


def tidy(lines):
    """畫面文字斷行後，行尾的「，、」拿掉（台灣字幕、看板習慣）。"""
    return [ln[:-1] if len(lines) > 1 and ln and ln[-1] in "，、" else ln for ln in lines]


def fit_title(text, sizes, width):
    """標題先試著縮小字級放進一行；放不下才平均斷成兩行。回 (行, 字型)。"""
    for sz in sizes:
        f = font(BOLD, sz)
        if len(wrap(text, f, width)) == 1:
            return [text], f
    f = font(BOLD, sizes[-1])
    return balance(text, f, width), f


def cover(img, w, h, fy=0.5):
    """等比放大到蓋滿 w×h 裁切（滿版）；fy＝直向取哪裡（0 頂、0.5 中、1 底）。回 (圖, 放大倍數)。"""
    r = max(w / img.width, h / img.height)
    im = img.resize((round(img.width * r), round(img.height * r)), Image.LANCZOS)
    x, y = (im.width - w) // 2, round((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h)), r * W / w


def cutout(path):
    """白底商品照去背：從四邊往內，把連到邊緣的白色區域變透明（機身上的反光不會被挖掉）。"""
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(int)
    white = (a.min(axis=2) > 190).astype(np.uint8) * 255   # 原圖底下淡灰的陰影也算背景（之後自己畫陰影）
    m = Image.fromarray(white, "L").copy()          # .copy()：fromarray 共用唯讀記憶體，floodfill 會默默沒作用（11-15 白框的原因）
    for xy in [(0, 0), (m.width - 1, 0), (0, m.height - 1), (m.width - 1, m.height - 1),
               (m.width // 2, 0), (m.width // 2, m.height - 1), (0, m.height // 2), (m.width - 1, m.height // 2)]:
        if m.getpixel(xy) == 255:
            ImageDraw.floodfill(m, xy, 128)
    alpha = Image.fromarray(np.where(np.asarray(m) == 128, 0, 255).astype(np.uint8), "L")
    alpha = alpha.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.2))   # 往內收 2px，去掉白邊
    im.putalpha(alpha)
    ratio = float((np.asarray(alpha) < 20).mean())         # 去掉的背景比例（品質檢查要 >0.2，否則就是去背失敗）
    return im.crop(alpha.getbbox()), ratio


def product_bg(prod_path):
    """商品頁背景：門市照片模糊淡化當底，商品放右半邊，加柔和陰影（整張都有畫面，不是純色）。"""
    base, _ = cover(Image.open(f"{BRAND}/store_reception.png").convert("RGB"), BW, BH)
    base = base.filter(ImageFilter.GaussianBlur(28))
    base = Image.blend(base, Image.new("RGB", (BW, BH), (243, 239, 234)), 0.62)
    p, ratio = cutout(prod_path)
    h0 = p.height
    ph = min(int(BH * 0.56), h0 * BH // H)                 # 成品畫面上不超過原圖大小（商品照只有 480px，放大會糊）
    p = p.resize((round(p.width * ph / p.height), ph), Image.LANCZOS)
    if p.width > BW * 0.40:
        p = p.resize((int(BW * 0.40), round(p.height * BW * 0.40 / p.width)), Image.LANCZOS)
    cx, top = int(BW * 0.72), int((BH * 0.86 - p.height) / 2)
    shadow = Image.new("L", (BW, BH), 0)
    ImageDraw.Draw(shadow).ellipse([cx - p.width * 0.55, top + p.height - 40, cx + p.width * 0.55, top + p.height + 50], fill=110)
    shadow = shadow.filter(ImageFilter.GaussianBlur(30))
    base = Image.composite(Image.new("RGB", (BW, BH), (60, 50, 45)), base, shadow)
    base.paste(p, (cx - p.width // 2, top), p)
    return base, round(p.height * W / BW / h0, 2), ratio      # 商品在成品畫面上被放大幾倍、去背比例


def panel(fg, x, y, w, h, radius=22, fill=PANEL):
    lay = Image.new("RGBA", fg.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([x, y, x + w, y + h], radius, fill=fill)
    fg.alpha_composite(lay)


def shade_bottom(fg, top=0.70, alpha=150):
    """下方漸層壓暗，字幕在任何背景上都看得清楚。"""
    g = Image.new("L", (1, H), 0)
    for yy in range(H):
        t = (yy - H * top) / (H * (1 - top))
        g.putpixel((0, yy), int(alpha * max(0.0, min(1.0, t)) ** 1.4))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    lay.putalpha(g.resize((W, H)))
    fg.alpha_composite(lay)


def brand_tag(fg):
    f = font(BOLD, 22)
    dr = ImageDraw.Draw(fg)
    tw = dr.textlength(STORE, font=f)
    x0 = int(W - SAFE_X - tw - 52)                         # 紅點、店名各自留位置，不重疊
    lay = Image.new("RGBA", fg.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([x0, 30, W - SAFE_X, 70], 20, fill=(16, 18, 20, 150))
    fg.alpha_composite(lay)
    dr.ellipse([x0 + 16, 44, x0 + 28, 56], fill=RED)
    dr.text((x0 + 38, 50), STORE, font=f, fill=WHITE, anchor="lm")


def text_block(fg, i, s, title_only=False):
    """左上半透明面板：標題（＋條列）。寬度最多畫面 44%，不進字幕區。"""
    maxw = int(W * 0.44)
    pad = 34
    bf = font(REG, 34)
    tlines, tf = fit_title(s["title"], (64, 60, 56, 52) if i == 0 else (50, 46), maxw - pad * 2)
    lines = []                                                     # (text, font, color, gap_after, bullet)
    if i == 0:
        lines.append(("聽力小知識", font(BOLD, 26), WHITE, 18, "tag"))
    for ln in tidy(tlines):
        lines.append((ln, tf, WHITE, 8, None))
    bullets = [] if title_only else s.get("bullets", [])[:3]
    if not bullets and i > 0 and s.get("last"):
        bullets = ["來電或到門市，驗配師陪您聊聊"]
    if bullets:
        lines[-1] = lines[-1][:3] + (22, None)
    for b in bullets:
        wl = tidy(balance(b, bf, maxw - pad * 2 - 34))
        for k, ln in enumerate(wl):
            lines.append((ln, bf, SOFT, 14 if k == len(wl) - 1 else 4, "dot" if k == 0 else "cont"))
    dr = ImageDraw.Draw(fg)
    heights = [l[1].size + int(l[1].size * 0.28) + l[3] for l in lines]
    widths = [dr.textlength(l[0], font=l[1]) + (34 if l[4] in ("dot", "cont") else 0) + (28 if l[4] == "tag" else 0)
              for l in lines]
    pw, ph = int(max(widths) + pad * 2), int(sum(heights) + pad * 2 - lines[-1][3])
    x0, y0 = SAFE_X, 96
    assert y0 + ph < SUB_TOP, f"第 {i + 1} 頁文字太多，會蓋到字幕區"
    panel(fg, x0, y0, pw, ph)
    dr.rectangle([x0, y0 + 26, x0 + 6, y0 + ph - 26], fill=RED)           # 左邊紅色細條（品牌色）
    y = y0 + pad
    for (t, f, col, gap, kind), hh in zip(lines, heights):
        x = x0 + pad
        if kind == "tag":
            tw = dr.textlength(t, font=f)
            dr.rounded_rectangle([x, y - 4, x + tw + 28, y + f.size + 10], 16, fill=RED)
            dr.text((x + 14, y), t, font=f, fill=WHITE)
        else:
            if kind == "dot":
                r = 7
                cy = y + f.size * 0.62
                dr.ellipse([x + 4, cy - r, x + 4 + 2 * r, cy + r], fill=RED)
            dr.text((x + (34 if kind in ("dot", "cont") else 0), y), t, font=f, fill=col)
        y += hh
    return [l[0] for l in lines if l[4] != "tag"]


def end_card(work, biz, psa):
    """片尾：真實門市照，招牌完整入鏡（john 11-15「店面招牌保留」「店門招牌用原生照片」）。
    跑馬燈先亮本業句、再換宣導句（「宣導接在主語後方，主語還是以本業為主」），整段都看得到；
    店名與聯絡資訊在旁白念完後才從下方淡入（不和字幕重疊）。回 ([本業背景, 宣導背景], 文字層, 資訊層, 放大倍數)。"""
    bgs, up = [], 1.0
    for k, text in enumerate((biz, psa)):
        src = make_storefront.storefront(text, f"{work}/end_src_{k}.png")
        bg, up = cover(Image.open(src).convert("RGB"), BW, BH, fy=END_FY)
        bg = Image.blend(bg, Image.new("RGB", (BW, BH), (10, 10, 12)), 0.22)
        bg.save(f"{work}/bg_end_{k}.png")
        bgs.append(f"{work}/bg_end_{k}.png")
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shade_bottom(base)
    base.save(f"{work}/fg_end.png")
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    name_f, info_f = font(BOLD, 40), font(REG, 27)
    info = [f"電話 {STORE_INFO['phone']}　｜　{STORE_INFO['hours']}",
            f"{STORE_INFO['address']}　｜　官網 {STORE_INFO['site']}"]
    dr = ImageDraw.Draw(fg)
    pw = int(max(dr.textlength(t, font=info_f) for t in info) + 96)
    py0, ph = END_INFO_Y, 156
    assert py0 + ph <= H - 14, "片尾資訊超出畫面"
    panel(fg, (W - pw) // 2, py0, pw, ph, fill=(16, 18, 20, 222))
    dr.rounded_rectangle([(W - pw) // 2 + 30, py0 + 30, (W - pw) // 2 + 36, py0 + 58], 3, fill=RED)
    dr.text((W // 2, py0 + 44), STORE, font=name_f, fill=WHITE, anchor="mm")
    y = py0 + 94
    for t in info:
        dr.text((W // 2, y), t, font=info_f, fill=SOFT, anchor="mm")
        y += 38
    fg.save(f"{work}/panel_end.png")
    return bgs, f"{work}/fg_end.png", f"{work}/panel_end.png", up


def clip_end(bgs, fg_path, panel_path, dur, switch, reveal, out):
    """片尾動態：跑馬燈在 switch 秒從本業句換成宣導句，整體緩慢推近；資訊層在 reveal 秒淡入。"""
    n = max(1, round(dur * FPS))
    fc = (f"[0:v][1:v]overlay=0:0:enable='gte(t,{switch:.2f})'[m];"
          f"[m]zoompan=z='1+0.04*on/{n}':x='(iw-iw/zoom)*0.5':y='(ih-ih/zoom)*0.4':d=1:s={W}x{H}:fps={FPS},setsar=1[b];"
          f"[b][2:v]overlay=0:0:format=auto[c];"
          f"[3:v]format=rgba,fade=t=in:st={reveal:.2f}:d=0.6:alpha=1[p];[c][p]overlay=0:0:format=auto,format=yuv420p[v]")
    loop = ["-loop", "1", "-framerate", str(FPS)]
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + loop + ["-i", bgs[0]] + loop + ["-i", bgs[1]]
                   + loop + ["-i", fg_path] + loop + ["-i", panel_path]
                   + ["-filter_complex", fc, "-map", "[v]", "-frames:v", str(n), "-r", str(FPS),
                      "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", out], check=True)


def store_info():
    """門市電話地址從 y1crm 唯讀讀出（讀不到就用預設值）。"""
    code = ("import sys,json;sys.path.insert(0,'/home/john/y1crm');from api import fb_drafts as fd\n"
            "with fd._conn() as db, db.cursor() as cur:\n cur.execute('SET SESSION TRANSACTION READ ONLY')\n"
            " print(json.dumps(fd.store_info(cur),ensure_ascii=False))")
    try:
        r = subprocess.run(["/home/john/y1crm/venv/bin/python", "-c", code], capture_output=True, text=True, timeout=30)
        s = json.loads(r.stdout.strip().splitlines()[-1])
        STORE_INFO["phone"] = s.get("phone") or STORE_INFO["phone"]
        STORE_INFO["address"] = s.get("address") or STORE_INFO["address"]
        h = s.get("hours") or []
        open_ = [x for x in h if "休" not in x.get("time", "")]
        if open_:
            STORE_INFO["hours"] = "　".join(f"{x['days']} {x['time']}" for x in open_)
    except Exception:  # noqa: BLE001
        pass


def clip(bg_path, fg_path, dur, out, k, panel_path=None, reveal=0.0):
    """背景緩慢推近（單數頁往右上、雙數頁往左下一點點），疊上文字層。"""
    n = max(1, round(dur * FPS))
    z = f"1+0.06*on/{n}"
    px = "0.5" if k % 3 == 0 else ("0.42" if k % 3 == 1 else "0.58")
    x = f"(iw-iw/zoom)*{px}"
    y = "(ih-ih/zoom)*0.5"
    fc = (f"[0:v]zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={FPS},setsar=1[b];"
          f"[b][1:v]overlay=0:0:format=auto[c]")
    extra = []
    if panel_path:                                           # 第二層（片尾資訊）在 reveal 秒淡入
        extra = ["-loop", "1", "-framerate", str(FPS), "-i", panel_path]
        fc += f";[2:v]format=rgba,fade=t=in:st={reveal}:d=0.6:alpha=1[p];[c][p]overlay=0:0:format=auto,format=yuv420p[v]"
    else:
        fc += ";[c]format=yuv420p[v]"
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", bg_path, "-loop", "1", "-framerate", str(FPS),
                    "-i", fg_path] + extra + ["-filter_complex", fc, "-map", "[v]", "-frames:v", str(n), "-r", str(FPS),
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", out], check=True)


def pick_visual(i, n, s, used_products, seed, allow_mgr=True, story=False):
    """回 (種類, 路徑)。種類：mgr／store／product／photo。allow_mgr=False＝AI 內容段（11-23 新順序：店長照只配店長聲音）。
    story＝新順序 AI 內容的第一頁（標題頁的小故事）→ 家人生活照（assets/brand/family，官網 H3 照片），不用商品照。"""
    if s.get("visual") and os.path.exists(s["visual"]):
        return "photo", s["visual"]
    if story:
        fam = sorted(f for f in os.listdir(f"{BRAND}/family") if f.endswith((".png", ".jpg", ".webp")))
        if fam:
            f = fam[seed % len(fam)]
            used_products.add(f)
            return "photo", f"{BRAND}/family/{f}"
    if i == 0 and allow_mgr:
        return "mgr", f"{BRAND}/mgr_reception.png"
    if i == n - 1:
        return "end", f"{BRAND}/store_front.png"            # 最後一頁的邀請直接放在門市資訊卡上
    text = s.get("title", "") + "".join(s.get("bullets", []))
    if allow_mgr and any(w in text for w in STORE_WORDS):
        return "mgr", f"{BRAND}/mgr_counter.png"
    # 11-23 john「m01 可以適時出現…不要浪費了」：講耳機的頁面用原創模特兒 m01（H3 生成；發文時文末要加「（圖片由 AI 生成）」）
    if "耳機" in text + s.get("narration", "") and "m01" not in used_products:
        used_products.add("m01")
        return "photo", f"{BRAND}/m01_earphones.png"
    prods = sorted(f for f in os.listdir(f"{BRAND}/products") if f.endswith((".webp", ".png", ".jpg")))
    for k in range(len(prods)):
        p = prods[(seed + i + k) % len(prods)]
        if p not in used_products:
            used_products.add(p)
            return "product", f"{BRAND}/products/{p}"
    return "product", f"{BRAND}/products/{prods[0]}"


# 11-23 john「衛教影片可以在開頭加上動態的真人影片，後面再大部份用投影片」「兩種混用」「我們的店長做成動態說明影片也可以」：
#   ① 開頭 3 秒：Pexels 真人片段（/mnt/hdd/studio/stock_video/pexels/openers.json，依題材關鍵字配；沒對上就不放）
#   ② 店長開口打招呼（assets/presenter/intro.mp4＋intro.wav＋intro.txt，Wan 2.2 S2V 做好才有；沒有就跳過）
# 11-23 11:0x john：「開頭必須要有標題字幕（FB 和分享連結都用第 1 幀）」「要用台灣人或直接用店長和短劇角色或模特」
#   → Pexels 片段停用；片庫改成我們自己的角色（店長、m01、H3 長輩家人）用 Wan 2.2 做的動態片段；
#     開頭片段從第 1 幀就疊標題面板（跟標題頁同樣式）＋右上店名；片庫沒有對得上的就直接從標題頁開始（標題頁第 1 幀本來就有標題）。
STOCK = "/mnt/hdd/studio/stock_video/own"
PRESENTER = f"{ROOT}/assets/presenter"
OPENER_DUR = 3.0


def pick_opener(sp, slides, seed):
    try:
        ops = json.load(open(f"{STOCK}/openers.json"))
    except Exception:  # noqa: BLE001
        return None
    text = ((sp.get("post") or {}).get("topic") or "") + "".join(s.get("title", "") + s.get("narration", "") for s in slides)
    scored = [(sum(text.count(t) for t in o["tags"]), o) for o in ops if os.path.exists(f"{STOCK}/{o['id']}.mp4")]
    best = max((sc for sc, _ in scored), default=0)
    if best == 0:
        return None
    top = [o for sc, o in scored if sc == best]
    return top[seed % len(top)]


def make_opener(op, dur, out, title_slide=None, work=None):
    """剪 dur 秒、1280×720、25fps、靜音；直式的兩側用自己放大模糊的畫面補滿。
    title_slide：第 1 頁（標題）→ 從第 1 幀就疊標題面板＋店名（11-23 john：FB 縮圖用第 1 幀）。回傳疊上去的文字行。"""
    src = f"{STOCK}/{op['id']}.mp4"
    lines = []
    if title_slide is not None:
        fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shade_bottom(fg)
        lines = text_block(fg, 0, title_slide, title_only=True)
        brand_tag(fg)
        fgp = f"{work}/fg_opener.png"
        fg.save(fgp)
    if op.get("orient") == "v":
        vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3[bg];"
              f"[b]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0,fps={FPS},format=yuv420p")
    else:
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p"
    extra = []
    if title_slide is not None:
        extra = ["-loop", "1", "-framerate", str(FPS), "-i", fgp]
        vf = f"[0:v]{vf}[v0];[v0][1:v]overlay=0:0:shortest=1,format=yuv420p"
    else:
        vf = f"[0:v]{vf}"
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-ss", str(op.get("start", 1.0)), "-t", f"{dur:.2f}", "-i", src]
                   + extra + ["-an", "-filter_complex", vf, "-t", f"{dur:.2f}", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                              "-r", str(FPS), out], check=True)
    return lines


def any_opener(seed):
    try:
        ops = [o for o in json.load(open(f"{STOCK}/openers.json")) if os.path.exists(f"{STOCK}/{o['id']}.mp4")]
    except Exception:  # noqa: BLE001
        return None
    return ops[seed % len(ops)] if ops else None


def make_story(op, fgp, dur, out):
    """故事頁的動態背景：片庫片段（事先做好的慢動作 *_slow.mp4 優先）＋文字面板；片段比頁面短就停在最後一格。"""
    src = f"{STOCK}/{op['id']}_slow.mp4"
    src = src if os.path.exists(src) else f"{STOCK}/{op['id']}.mp4"
    fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},tpad=stop_mode=clone:stop_duration=30[v0];"
          f"[v0][1:v]overlay=0:0:shortest=1,format=yuv420p[vo]")
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-loop", "1", "-framerate", str(FPS), "-i", fgp,
                    "-filter_complex", fc, "-map", "[vo]", "-t", f"{dur:.2f}", "-an", "-c:v", "libx264", "-crf", "16",
                    "-preset", "medium", "-r", str(FPS), out], check=True)
    return src


def make_presenter(dur, out, name="intro", lead=0.2, title_slide=None, work=None):
    """店長開口片段 → 1280×720、25fps、靜音（聲音由字幕旁白那條 wav 放，比畫面晚 lead 秒 → 畫面前面補 lead 秒對嘴）；
    片段比 dur 短就停在最後一格。右上疊店名；title_slide＝影片第一段 → 第 1 幀疊標題面板（FB 縮圖），2.6 秒後淡出。回傳標題文字行。"""
    base = (f"tpad=start_duration={lead}:start_mode=clone:stop_duration=3:stop_mode=clone,"
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}")
    br = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    brand_tag(br)
    brp = f"{work}/fg_brand.png"
    br.save(brp)
    ins = ["-loop", "1", "-framerate", str(FPS), "-i", brp]
    fc = f"[0:v]{base}[v0];[v0][1:v]overlay=0:0:shortest=1[v1]"
    lines = []
    if title_slide is not None:
        tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lines = text_block(tl, 0, title_slide, title_only=True)
        tlp = f"{work}/fg_ptitle.png"
        tl.save(tlp)
        ins += ["-loop", "1", "-framerate", str(FPS), "-i", tlp]
        fc += f";[2:v]format=rgba,fade=t=out:st=2.6:d=0.5:alpha=1[tt];[v1][tt]overlay=0:0:shortest=1[v2]"
        last = "v2"
    else:
        last = "v1"
    fc += f";[{last}]format=yuv420p[vo]"
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", f"{PRESENTER}/{name}.mp4"] + ins +
                   ["-an", "-filter_complex", fc, "-map", "[vo]", "-t", f"{dur:.2f}",
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-r", str(FPS), out], check=True)
    return lines


def wav_dur(p):
    out = subprocess.run([FF, "-hide_banner", "-i", p], capture_output=True, text=True).stderr
    hh, mm, ss = out.split("Duration: ")[1].split(",")[0].split(":")
    return round(int(hh) * 3600 + int(mm) * 60 + float(ss), 2)


def intro_text(sp, slides):
    """店長講大綱的台詞：投影片稿的 intro（11-23 起 make_knowledge_video 會寫）；沒有就用主題組一句。"""
    t = (sp.get("intro") or "").strip()
    if t:
        return t
    topic = (sp.get("post") or {}).get("topic") or slides[0].get("title", "")
    return f"今天想跟大家聊聊「{topic}」，有幾個小地方，家人可以多留意喔。"


def main():
    store_info()
    sp = json.load(open(f"{d}/slides.json"))
    slides = sp["slides"]
    seed = int((sp.get("post") or {}).get("id") or 0)
    tts = json.load(open(f"{d}/tts.json"))
    for page in tts:                                         # 每句先加速，存成 *_x.wav，長度重算
        for ln in page["lines"]:
            fast = ln["wav"].replace(".wav", f"_x{SPEED:.2f}.wav")
            subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", ln["wav"], "-filter:a",
                            f"atempo={SPEED}", fast], check=True)
            out = subprocess.run([FF, "-hide_banner", "-i", fast], capture_output=True, text=True).stderr
            h, m_, sec = out.split("Duration: ")[1].split(",")[0].split(":")
            ln["wav"], ln["dur"] = fast, round(int(h) * 3600 + int(m_) * 60 + float(sec), 2)
    work = f"{d}/v2"
    os.makedirs(work, exist_ok=True)
    shots, lines, manifest, t, used = [], [], [], 0.0, set()
    n = len(slides)
    op = pick_opener(sp, slides, seed)
    has_end = not (slides[-1].get("visual") and os.path.exists(slides[-1]["visual"]))   # 最後一頁＝門市資訊卡（同 pick_visual）
    new_order = all(os.path.exists(f"{PRESENTER}/{k}") for k in ("intro.mp4", "intro.wav", "intro.txt"))

    def slide_shot(i, s, t, idx=None, allow_mgr=True, narrate=True, story=False):
        """一頁投影片（idx＝版面用第幾頁的樣式：0＝標題頁）。回傳新的 t。"""
        idx = i if idx is None else idx
        at = t + PAD_START
        if narrate:
            for ln in tts[i]["lines"]:
                lines.append({"text": ln["text"], "wav": ln["wav"], "at": round(at, 2), "dur": ln["dur"]})
                at += ln["dur"] + GAP
        else:
            at += GAP
        dur = round(at - GAP + PAD_END - t, 2)
        # 11-23：新順序 AI 內容第一頁（故事）→ 自己角色的動態片段（stock_video/own），沒有片庫才用家人照
        op_ = (pick_opener(sp, slides, seed) or any_opener(seed)) if story else None
        if op_:
            fgp = f"{work}/fg_{i:02d}.png"
            fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            shade_bottom(fg)
            text_lines = text_block(fg, idx, {**s, "last": i == n - 1})
            brand_tag(fg)
            fg.save(fgp)
            mp4 = f"{work}/slide_{i:02d}.mp4"
            src = make_story(op_, fgp, dur + XFADE, mp4)
            shots.append(mp4)
            manifest.append({"slide": i, "kind": "own_video", "source": src, "dur": dur, "text_lines": text_lines, "note": op_.get("note", "")})
            return t + dur
        kind, src = pick_visual(idx, n, s, used, seed, allow_mgr, story)
        if kind == "end":
            narr_end = at - GAP - t                              # 這頁旁白念完（相對秒數）
            dur = round(narr_end + PAD_END + END_HOLD, 2)
            month = int(str((sp.get("post") or {}).get("day") or "2026-11")[5:7] or 11)
            biz, psa = make_storefront.pick_biz(seed), make_storefront.pick_led(seed, month)
            bgs, fgp, pnp, up = end_card(work, biz, psa)
            switch = round(dur * END_SWITCH, 2)                  # 本業句先亮，約一半時間後換宣導
            reveal = round(narr_end + 0.4, 2)                    # 最後一句字幕收掉後，資訊才淡入
            clip_end(bgs, fgp, pnp, dur, switch, reveal, f"{work}/slide_end.mp4")
            shots.append(f"{work}/slide_end.mp4")
            manifest.append({"slide": "end", "kind": "store", "source": f"{work}/end_src_0.png",
                             "upscale": round(up, 2), "dur": dur, "text": STORE, "text_lines": [],
                             "led_text": [biz, psa], "led_switch": switch, "info_reveal": reveal})
            return t + dur
        ratio = None
        if kind == "product":
            bg, up, ratio = product_bg(src)
        else:
            bg, up = cover(Image.open(src).convert("RGB"), BW, BH)
        bgp, fgp = f"{work}/bg_{i:02d}.png", f"{work}/fg_{i:02d}.png"
        bg.save(bgp)
        fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shade_bottom(fg)
        text_lines = text_block(fg, idx, {**s, "last": i == n - 1})
        brand_tag(fg)
        fg.save(fgp)
        mp4 = f"{work}/slide_{i:02d}.mp4"
        clip(bgp, fgp, dur + XFADE, mp4, i)                 # 多 XFADE 秒給淡入淡出，時間軸不變
        shots.append(mp4)
        manifest.append({"slide": i, "kind": kind, "source": src, "upscale": round(up, 2), "dur": dur,
                         "text_lines": text_lines, "cutout_ratio": ratio})
        return t + dur

    def presenter(name, t, title_slide=None):
        pw = f"{PRESENTER}/{name}.wav"
        pdur = wav_dur(pw)
        lines.append({"text": open(f"{PRESENTER}/{name}.txt").read().strip(), "wav": pw, "at": round(t + 0.2, 2), "dur": pdur})
        tl = make_presenter(pdur + 0.6 + XFADE, f"{work}/presenter_{name}.mp4", name, title_slide=title_slide, work=work)
        shots.append(f"{work}/presenter_{name}.mp4")
        manifest.append({"slide": f"presenter_{name}", "kind": "mgr_video", "source": f"{PRESENTER}/{name}.mp4",
                         "dur": round(pdur + 0.6, 2), "text_lines": tl, "voice": "mgr"})
        return t + round(pdur + 0.6, 2)

    if new_order:
        # 11-23 20:0x john：「先店長說明（大綱），然後 AI 內容，最後店長再結尾，不要太短的穿插」——開頭罐頭配音接店長配音很突兀。
        # ① 店長打招呼（第 1 幀疊標題）→ ② 店長講這支影片的大綱（店長聲音旁白＋店長照＋大綱面板）
        # → ③ AI 內容（Serena，從標題頁的故事開始，不放店長照）→ ④ 店長結尾 → ⑤ 門市資訊卡（不念旁白）
        t = presenter("intro", t, title_slide=slides[0])
        itext = intro_text(sp, slides)
        mw = f"{d}/mgr_intro.wav"
        env = {**os.environ, "HF_HOME": "/mnt/hdd/models/tts/hf_cache", "HF_HUB_OFFLINE": "1"}
        subprocess.run(["nice", "-n", "10", "/home/john/studio/venv_qwentts/bin/python", f"{ROOT}/mgr_tts.py", mw, itext],
                       check=True, env=env)
        odur = wav_dur(mw)
        lines.append({"text": itext, "wav": mw, "at": round(t + PAD_START, 2), "dur": odur})
        dur = round(PAD_START + odur + PAD_END, 2)
        content = slides[:-1] if has_end else slides
        heads = [x.get("title", "") for x in content[1:]][:3]
        topic = (sp.get("post") or {}).get("topic") or slides[0].get("title", "")
        bg, up = cover(Image.open(f"{BRAND}/mgr_counter.png").convert("RGB"), BW, BH)
        bgp, fgp = f"{work}/bg_outline.png", f"{work}/fg_outline.png"
        bg.save(bgp)
        for k in (3, 2, 1, 0):                                   # 大綱太長蓋到字幕區就少列幾條
            try:
                fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                shade_bottom(fg)
                ol = text_block(fg, 1, {"title": topic, "bullets": heads[:k]})
                break
            except AssertionError:
                continue
        brand_tag(fg)
        fg.save(fgp)
        clip(bgp, fgp, dur + XFADE, f"{work}/slide_outline.mp4", 1)
        shots.append(f"{work}/slide_outline.mp4")
        manifest.append({"slide": "outline", "kind": "mgr", "source": f"{BRAND}/mgr_counter.png", "upscale": round(up, 2),
                         "dur": dur, "text_lines": ol, "voice": "mgr", "intro": itext})
        t += dur
        for i, s in enumerate(content):
            t = slide_shot(i, s, t, idx=max(i, 1), allow_mgr=False, story=i == 0)
        if all(os.path.exists(f"{PRESENTER}/outro.{k}") for k in ("mp4", "wav", "txt")):
            t = presenter("outro", t)
        if has_end:
            t = slide_shot(n - 1, slides[-1], t, narrate=False)
    else:
        if op:
            tl = make_opener(op, OPENER_DUR + XFADE, f"{work}/opener.mp4", title_slide=slides[0], work=work)
            shots.append(f"{work}/opener.mp4")
            manifest.append({"slide": "opener", "kind": "own_video", "source": f"{STOCK}/{op['id']}.mp4", "dur": OPENER_DUR,
                             "note": op.get("note", ""), "text_lines": tl})
            t += OPENER_DUR
        for i, s in enumerate(slides):
            t = slide_shot(i, s, t)
    out = f"{d}/knowledge.mp4"
    spec = {"out": out, "size": [W, H], "fps": FPS, "shots": shots, "lines": lines, "xfade": XFADE,
            "style": {"sub_size": SUB_SIZE, "sub_max": SUB_MAX, "sub_margin_v": 34}}
    json.dump(spec, open(f"{d}/spec.json", "w"), ensure_ascii=False, indent=1)
    json.dump(manifest, open(f"{d}/manifest.json", "w"), ensure_ascii=False, indent=1)
    subprocess.run(["/home/john/studio/venv/bin/python", "/home/john/studio/compose_film.py", f"{d}/spec.json"], check=True)

    # 品質檢查：沒過就不放進成品資料夾（john 11-15：「以後不要再發生」）
    qa = subprocess.run(["/home/john/studio/venv/bin/python", f"{ROOT}/qa_video.py", d], capture_output=True, text=True)
    print(qa.stdout.strip(), flush=True)
    if qa.returncode:
        sys.exit(f"品質檢查沒過，沒有放進成品資料夾：{d}/qa.json")
    import re as _re
    final = "/mnt/hdd/studio/final/knowledge"
    os.makedirs(final, exist_ok=True)
    topic = _re.sub(r'[\\/:*?"<>|\s]+', "", (sp.get("post") or {}).get("topic", ""))[:30]
    dst = f"{final}/{os.path.basename(d.rstrip('/'))}_{topic}.mp4"
    shutil.copyfile(out, dst)
    os.chmod(dst, 0o644)
    try:
        shutil.chown(dst, "john", "john")
    except Exception:  # noqa: BLE001
        pass
    print(f"成品：{dst}", flush=True)


if __name__ == "__main__":
    main()
