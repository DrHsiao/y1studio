"""11-27 john：好評分享改真實照片（「櫃枱你可以從照片中找到，修個圖就好。其他東西都可以去找圖庫。」）。
- 主題沿用 A2 那次的分類（review_batch_1127/manifest.json 的 theme）；place（交通、環境、設備、店面）→ 門市櫃檯照 counter_a.jpg；
  其他主題 → review_stock_1127.py 的照片池，挑「用得最少、且跟前 3 則不同」的，免得相鄰卡片同一張。
- 換之前把每則目前的 cover＋完整 extra 備份到 review_photo_1127/backup.json（舊圖檔留在 uploads 不刪）→ --rollback 原樣換回。
- 標記：圖庫照 cover_src＝stock＋cover_credit（Pexels，不用標作者）；櫃檯照 cover_src＝upload（店家原圖，傳統修圖擦掉海報、沒用 AI）。
  兩種都拿掉 AI 標記（cover_ai 等），官網就不會寫「示意插圖（AI 生成）」。
用法（y1crm venv）：/home/john/y1crm/venv/bin/python -I review_photo_swap_1127.py [--plan] [--dry] [--rollback]"""
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, "/home/john/y1crm")
import config  # noqa: E402
import pymysql  # noqa: E402
import pymysql.cursors  # noqa: E402
from api import web_admin  # noqa: E402

D = "/mnt/hdd/studio/output/review_photo_1127"
MANIFEST = "/mnt/hdd/studio/output/review_batch_1127/manifest.json"
ACTOR = "Claude（好評插圖改真實照片）"
COUNTER = f"{D}/counter_a.jpg"
EXCLUDE_FILE = f"{D}/exclude.json"          # 審圖剔除的照片 id（px-…）


def display_order():
    """官網 /share 的實際順序（y1web content.shares()：發佈時間新到舊、同時間 id 大到小；只有 consent 的會顯示）。
    排版是 CSS columns: 3（先排滿第一欄再第二欄）→ 左右相鄰的卡片在順序裡差約 1/3。"""
    db = conn()
    try:
        with db.cursor() as cur:
            cur.execute(f"SELECT id, publish_at, extra FROM {web_admin.TABLE} WHERE kind='share' AND status='published'")
            rows = cur.fetchall()
    finally:
        db.close()
    vis = []
    for r in rows:
        x = json.loads(r["extra"] or "{}") if isinstance(r["extra"], (str, bytes)) else (r["extra"] or {})
        if x.get("consent") and x.get("format") == "quote":
            vis.append((r["publish_at"].timestamp() if r["publish_at"] else 0, r["id"]))
    return [i for _, i in sorted(vis, reverse=True)]


def plan():
    """11-27 第二版：照官網顯示順序分配。同一張照片在順序裡至少隔 GAP 張，左右欄對應位置（±1/3、±2/3）附近也不重複；
    主題池都衝突時改用通用池（warm：茶、花、植物，配哪則評論都合適）。櫃檯照（place）也要照同樣的間隔，衝突就改用通用池。"""
    stock = json.load(open(f"{D}/stock.json"))
    excl = set(json.load(open(EXCLUDE_FILE))) if os.path.exists(EXCLUDE_FILE) else set()
    pools = {k: [f"px-{i}" for i in v if f"px-{i}" not in excl] for k, v in stock["pools"].items()}
    theme = {p["id"]: p["theme"] for p in json.load(open(MANIFEST))}
    order = [i for i in display_order() if i in theme]
    order += sorted(i for i in theme if i not in order)          # 沒顯示的（沒勾同意）排最後
    N, GAP = len(order), 20
    pos_of, used, out = {}, Counter(), {}

    def ok(key, i):
        for j in pos_of.get(key, []):
            d = abs(i - j)
            if d < GAP or any(abs(d - k * N // 3) <= 3 for k in (1, 2)):
                return False
        return True

    for i, pid in enumerate(order):
        t = theme[pid]
        first = ["counter_a"] if t == "place" else pools[t] or []
        pick = None
        for pool in (first, pools["warm"]):
            cand = [k for k in pool if ok(k, i)]
            if cand:
                pick = min(cand, key=lambda k: (used[k], pool.index(k)))
                break
        if pick is None:                                         # 理論上不會發生：通用池 30 張
            pick = min(pools["warm"], key=lambda k: used[k])
        used[pick] += 1
        pos_of.setdefault(pick, []).append(i)
        out[pid] = pick
    used.pop("counter_a", None)
    return out, stock["credits"], used


def conn():
    return pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor, autocommit=False)


def swap(dry):
    picks, credits, used = plan()
    media = Path(config.WEB["media_dir"])
    st = os.stat(media)
    bfile = f"{D}/backup.json"
    back = json.load(open(bfile)) if os.path.exists(bfile) else {}
    now = time.strftime("%Y-%m-%d %H:%M")
    names, n = {}, 0
    db = conn()
    try:
        with db.cursor() as cur:
            for pid, key in sorted(picks.items()):
                cur.execute(f"SELECT id, kind, cover, extra FROM {web_admin.TABLE} WHERE id=%s" + ("" if dry else " FOR UPDATE"),
                            (pid,))
                r = cur.fetchone()
                if not r or r["kind"] != "share":
                    print("跳過", pid, "不是好評轉貼")
                    continue
                x = json.loads(r["extra"] or "{}") if isinstance(r["extra"], (str, bytes)) else (r["extra"] or {})
                if x.get("cover_src") not in ("ai", "stock", "upload") and not x.get("cover_ai"):
                    print("跳過", pid, "目前不是 AI 圖（可能已換過或店員自己放的）")
                    continue
                if x.get("cover_src") in ("stock", "upload") and str(pid) not in back:
                    print("跳過", pid, "是店員自己放的照片（不在這次的備份裡），不動")
                    continue
                if dry:
                    n += 1
                    continue
                if str(pid) not in back:
                    back[str(pid)] = {"cover": r["cover"], "extra": x}
                    json.dump(back, open(bfile + ".tmp", "w"), ensure_ascii=False, indent=1)
                    os.replace(bfile + ".tmp", bfile)
                if key not in names:
                    src = COUNTER if key == "counter_a" else f"{D}/{key}.jpg"
                    names[key] = web_admin.save_image(media, open(src, "rb").read(), thumb=True)
                    for sub in ("", web_admin.THUMB_DIR):
                        os.chown(media / sub / names[key], st.st_uid, st.st_gid)
                if key == "counter_a":
                    cur.execute(f"UPDATE {web_admin.TABLE} SET cover=%s, updated_by=%s, extra=JSON_SET({web_admin.CLEAR_COVER_KEYS}, "
                                "'$.cover_src', 'upload', '$.cover_at', %s, '$.cover_note', %s, '$.cover_prev', %s) WHERE id=%s",
                                (names[key], ACTOR, now, "門市櫃檯照（john 11-15 提供），擦掉 Phonak 海報、裁掉壁畫人物；傳統修圖，沒用 AI",
                                 r["cover"], pid))
                else:
                    cur.execute(f"UPDATE {web_admin.TABLE} SET cover=%s, updated_by=%s, extra=JSON_SET({web_admin.CLEAR_COVER_KEYS}, "
                                "'$.cover_src', 'stock', '$.cover_at', %s, '$.cover_credit', CAST(%s AS JSON), '$.cover_prev', %s) "
                                "WHERE id=%s",
                                (names[key], ACTOR, now, json.dumps(credits[key[3:]], ensure_ascii=False), r["cover"], pid))
                n += cur.rowcount
        if not dry:
            db.commit()
    finally:
        db.close()
    print(("（試跑）" if dry else "") + f"換好 {n} 則；用到 {len(used) + 1} 張照片，最多重複 {max(used.values())} 次")


def rollback():
    back = json.load(open(f"{D}/backup.json"))
    db = conn()
    n = 0
    try:
        with db.cursor() as cur:
            for k, b in back.items():
                cur.execute(f"UPDATE {web_admin.TABLE} SET cover=%s, updated_by=%s, extra=%s WHERE id=%s",
                            (b["cover"], ACTOR + "換回", json.dumps(b["extra"], ensure_ascii=False), int(k)))
                n += cur.rowcount
        db.commit()
    finally:
        db.close()
    print(f"換回 {n} 則")


def main():
    a = sys.argv[1:]
    if "--plan" in a:
        picks, _, used = plan()
        print(json.dumps({str(k): v for k, v in picks.items()}, ensure_ascii=False))
        print("使用次數", used.most_common())
        return
    rollback() if "--rollback" in a else swap("--dry" in a)


if __name__ == "__main__":
    main()
