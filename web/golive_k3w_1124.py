"""11-24 22:5x john：「用這個版本上線，影片也可以上線。」—— 官網 H3 圖換成 FLUX.3 版（finish_k3w_1124.py 的成品）。
- 輪播 17 張（282～307 裡 11-22 換成 H3 的那幾張）＋首頁活動 5 張（309、313、314、315、317）＋其他頁活動輪播 310、311（新 hp02／hp04 裁 16:9）
  ＋「每日聽練」公告（316）封面換新 hp04。只換 cover（UPLOAD_COVER_KEYS 只動 cover_* 鍵，promo／focus／pages 不動）。
- 309、317 照新照片改替代文字（hp01 是阿嬤和女兒、hp05 拍手的是女兒）。
- **頁尾「本站部分圖片由 AI 生成」不撤**：7 張長輩耳朵是 H3 畫的（MiniMax H3 授權第 12 條，公開要標機器生成）→ patches/no_ai_text_1124 不套。
- 舊封面檔不刪；換之前的 cover／title 存到 golive_k3w_1124_rollback.json，要退回就照它改回去。
用法（y1crm venv）：/home/john/y1crm/venv/bin/python golive_k3w_1124.py [--dry]"""
import io
import json
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image

sys.path.insert(0, "/home/john/y1crm")
import pymysql  # noqa: E402

import config  # noqa: E402
from api import web_admin as wa  # noqa: E402

P = Path("/mnt/hdd/studio/web/picks_k3w")
H = Path("/mnt/hdd/studio/web/hero_1124")
MEDIA = Path(config.WEB["media_dir"])
ROLLBACK = Path(__file__).with_name("golive_k3w_1124_rollback.json")

# id → (該有的 slug, 圖檔, 新替代文字或 None)
CAROUSEL = {282: "w01", 283: "i02", 285: "i04", 288: "w03", 289: "w05", 291: "i03", 294: "x03", 295: "x04", 296: "x05",
            297: "x07", 298: "x08", 300: "x10", 302: "x12", 303: "x13", 304: "x14", 305: "x16", 307: "x17"}
ROWS = {pid: (f"{'home' if pid in (282, 283, 285) else 'slide'}-{k}", P / f"{k}.png", None) for pid, k in CAROUSEL.items()}
ROWS.update({
    309: ("promo-p01", H / "hero_hp01.jpg", "阿嬤和女兒在沙發上一起用手機做每日聽練"),
    313: ("promo-hp02", H / "hero_hp02.jpg", None),
    314: ("promo-hp03", H / "hero_hp03.jpg", None),
    315: ("promo-hp04", H / "hero_hp04.jpg", None),
    317: ("promo-hp05", H / "hero_hp05.jpg", "店長在櫃檯把兌換的小紙袋交給阿公，女兒在旁邊拍手"),
    310: ("promo-p02", ("crop169", H / "hero_hp02.jpg"), None),
    311: ("promo-p04", ("crop169", H / "hero_hp04.jpg"), None),
    316: ("2026-daily-practice-points", H / "hero_hp04.jpg", None),
})


def image_bytes(src):
    if isinstance(src, tuple):                       # 首頁活動 3200×1408 → 16:9，靠右裁（人物在右半邊）
        im = Image.open(src[1]).convert("RGB")
        w = round(im.height * 16 / 9)
        im = im.crop((im.width - w, 0, im.width, im.height))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=92)
        return b.getvalue()
    return Path(src).read_bytes()


def main():
    dry = "--dry" in sys.argv
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    con = pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor, autocommit=False)
    old = {}
    try:
        with con.cursor() as cur:
            cur.execute(f"SELECT id, kind, slug, cover, title FROM {wa.TABLE} WHERE id IN ({','.join(map(str, ROWS))})")
            have = {r["id"]: r for r in cur.fetchall()}
            for pid, (slug, src, title) in sorted(ROWS.items()):
                r = have.get(pid)
                assert r and r["slug"] == slug, (pid, slug, r and r["slug"])
                assert (Path(src[1]) if isinstance(src, tuple) else Path(src)).exists(), src
                old[pid] = {"slug": slug, "cover": r["cover"], "title": r["title"]}
                if dry:
                    print("（試算）", pid, slug, r["cover"], "←", src if not isinstance(src, tuple) else f"16:9 {src[1].name}",
                          f"替代文字→{title}" if title else "")
                    continue
                kw = {"thumb": True}
                if r["kind"] == "slide":
                    kw["max_edge"] = wa.SLIDE_MAX_EDGE
                name = wa.save_image(MEDIA, image_bytes(src), **kw)
                cur.execute(f"UPDATE {wa.TABLE} SET cover=%s, {'title=%s, ' if title else ''}updated_by='claude', "
                            f"extra={wa.UPLOAD_COVER_KEYS} WHERE id=%s",
                            (name, title, now, pid) if title else (name, now, pid))
                print(pid, slug, r["cover"], "→", name, f"替代文字→{title}" if title else "")
        if not dry:
            ROLLBACK.write_text(json.dumps({"at": now, "rows": old}, ensure_ascii=False, indent=1))
            con.commit()
            print("已寫入，退回資料：", ROLLBACK)
    finally:
        con.close()


if __name__ == "__main__":
    main()
