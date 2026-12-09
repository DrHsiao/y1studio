"""11-26 john「先做 A 的兩種樣式給我看」：官網好評分享插圖 A1「主題字卡」試做（不放人物，CPU 就能做）。
卡片下方本來就有評論全文，所以圖上不放評論原句（會重複），改放這則評論的主題＋官網自己的線條圖示（y1web app/icons.py，Feather MIT）。
1248×832（官網卡片裁 3:2）；用 workspace venv 的 Playwright Chromium 把 HTML 轉成圖。
用法：/home/john/workspace/venv/bin/python -I review_card_1126.py <輸出資料夾>"""
import ast
import os
import sys

ICONS = "/home/john/y1web/app/icons.py"

# 每個主題：圖示、底色、字色、短線色。底色都很淡，字色和官網深藍同一個深淺。
PALETTE = {
    "blue":  ("#e8f0fb", "#0853a5", "#2781e2"),
    "green": ("#e4f3ee", "#1d6b55", "#3aa37f"),
    "sand":  ("#fcefe4", "#9a4a1a", "#e08a4a"),
}
SAMPLES = [  # (評論 id, 圖示, 配色, 兩行主題字)
    (99,  "bell",       "blue",  ("定期保養", "主動提醒")),
    (204, "headphones", "green", ("從聽力檢查", "到配戴調整")),
    (178, "users",      "sand",  ("對小朋友", "也很有耐心")),
]


def icon_paths():
    tree = ast.parse(open(ICONS, encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "_PATHS" or \
                isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "_PATHS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("icons.py 裡找不到 _PATHS")


def card_html(icon_svg, palette, lines):
    bg, ink, accent = PALETTE[palette]
    return f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0}}
body{{width:1248px;height:832px;background:{bg};font-family:"Noto Sans CJK TC","Noto Sans TC",sans-serif;
  display:grid;grid-template-columns:auto 1fr;align-items:center;gap:80px;padding:0 120px;box-sizing:border-box;position:relative;overflow:hidden}}
.q{{position:absolute;right:64px;top:-40px;font:700 420px/1 Georgia,serif;color:#fff;opacity:.6}}
.ring{{position:relative;width:320px;height:320px;border-radius:50%;background:#fff;display:grid;place-items:center;
  box-shadow:0 0 0 22px rgba(255,255,255,.5)}}
.ring svg{{width:150px;height:150px;color:{ink}}}
.txt{{position:relative}}
.label{{font-size:30px;letter-spacing:.32em;color:{ink};opacity:.72;font-weight:400;margin:0 0 20px}}
h1{{font-size:94px;line-height:1.22;margin:0;color:{ink};font-weight:700;letter-spacing:.02em}}
.rule{{width:104px;height:9px;border-radius:5px;background:{accent};margin-top:40px}}
</style><div class="q">“</div>
<div class="ring"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{icon_svg}</svg></div>
<div class="txt"><p class="label">顧客好評</p><h1>{lines[0]}<br>{lines[1]}</h1><div class="rule"></div></div>"""


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    paths = icon_paths()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1248, "height": 832})
        for rid, ic, pal, lines in SAMPLES:
            html = f"{out}/card_rv{rid}.html"
            open(html, "w", encoding="utf-8").write(card_html(paths[ic], pal, lines))
            pg.goto(f"file://{html}")
            pg.wait_for_timeout(200)
            pg.screenshot(path=f"{out}/card_rv{rid}.png")
            print("做好", f"{out}/card_rv{rid}.png")
        b.close()


if __name__ == "__main__":
    main()
