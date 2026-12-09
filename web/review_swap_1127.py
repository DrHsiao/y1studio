"""11-27 john「直接改用」：官網好評分享的 AI 人物插圖 → 換成挑好的 A2 無人水彩小物。
- picks.json：{"評論 id": "選用的 png 路徑"}（我逐張放大看過：沒有人、沒有字和數字才放進來）。
- 換之前先備份舊圖（原圖＋卡片圖 c/）和舊的 extra 欄位到 backup/，舊圖檔留在官網 uploads 不刪 → 隨時 --rollback 換回。
- 只換「還是當初那張 AI 圖」的（店員這段時間自己換過圖的跳過）；標記照舊是 AI 生成（cover_src＝ai），模型記成 MODEL。
- 圖片用 y1crm web_admin.save_image（轉 WebP、縮 1600、做 720×480 卡片圖），跟後台上傳同一套。
用法（y1crm venv）：/home/john/y1crm/venv/bin/python -I review_swap_1127.py [--dry] [--rollback] [--ids 100 101]"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/john/y1crm")
import config  # noqa: E402
import pymysql  # noqa: E402
import pymysql.cursors  # noqa: E402
from api import web_admin  # noqa: E402

D = "/mnt/hdd/studio/output/review_batch_1127"
MANIFEST, PICKS, BACKUP = f"{D}/manifest.json", f"{D}/picks.json", f"{D}/backup"
MODEL = "flux3-klein/still-v1"
ACTOR = "Claude（好評插圖換無人水彩）"


def conn():
    return pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor, autocommit=False)


def extra(r):
    x = r["extra"]
    return json.loads(x or "{}") if isinstance(x, (str, bytes)) else (x or {})


def owner(media):
    st = os.stat(media)
    return st.st_uid, st.st_gid


def swap(ids, dry):
    plan = {p["id"]: p for p in json.load(open(MANIFEST))}
    picks = {int(k): v for k, v in json.load(open(PICKS)).items()}
    if ids:
        picks = {k: v for k, v in picks.items() if k in ids}
    media = config.WEB["media_dir"]
    uid, gid = owner(media)
    os.makedirs(f"{BACKUP}/{web_admin.THUMB_DIR}", exist_ok=True)
    bfile = f"{BACKUP}/backup.json"
    back = json.load(open(bfile)) if os.path.exists(bfile) else {}
    done, skipped = 0, []
    db = conn()
    try:
        with db.cursor() as cur:
            for pid, png in sorted(picks.items()):
                cur.execute(f"SELECT id, kind, cover, extra FROM {web_admin.TABLE} WHERE id=%s" + ("" if dry else " FOR UPDATE"), (pid,))
                r = cur.fetchone()
                x = extra(r) if r else {}
                if not r or r["kind"] != "share" or x.get("cover_src") != "ai":
                    skipped.append((pid, "不是 AI 圖的好評轉貼"))
                    continue
                if x.get("cover_model") == MODEL:
                    skipped.append((pid, "已經換過"))
                    continue
                if r["cover"] != plan[pid]["old_cover"]:
                    skipped.append((pid, "圖片跟匯出時不同（可能店員換過），不動"))
                    continue
                if not os.path.isfile(png):
                    skipped.append((pid, f"找不到 {png}"))
                    continue
                old = r["cover"]
                people = "無人物（水彩小物）：" + plan[pid]["zh"]
                if dry:
                    print(f"#{pid} {old} → {os.path.relpath(png, '/mnt/hdd/studio/output')}｜{people}")
                    done += 1
                    continue
                # 備份舊圖和舊標記（只在第一次換時記，免得重跑蓋掉真正的舊資料）
                if str(pid) not in back:
                    for sub in ("", web_admin.THUMB_DIR):
                        src = os.path.join(media, sub, old)
                        if os.path.isfile(src):
                            shutil.copy2(src, os.path.join(BACKUP, sub, old))
                    back[str(pid)] = {"cover": old, **{k: x.get(k) for k in
                                      ("cover_model", "cover_at", "cover_prompt", "cover_people")}}
                    json.dump(back, open(bfile + ".tmp", "w"), ensure_ascii=False, indent=1)
                    os.replace(bfile + ".tmp", bfile)
                name = web_admin.save_image(Path(media), open(png, "rb").read(), thumb=True)
                for sub in ("", web_admin.THUMB_DIR):
                    os.chown(os.path.join(media, sub, name), uid, gid)
                cur.execute(f"UPDATE {web_admin.TABLE} SET cover=%s, updated_by=%s, "
                            "extra=JSON_SET(COALESCE(extra, JSON_OBJECT()), '$.cover_ai', CAST('true' AS JSON), "
                            "'$.cover_src', 'ai', '$.cover_model', %s, '$.cover_at', %s, '$.cover_prompt', %s, "
                            "'$.cover_people', %s, '$.cover_prev', %s) WHERE id=%s AND cover=%s",
                            (name, ACTOR, MODEL, time.strftime("%Y-%m-%d %H:%M"), plan[pid]["prompt"][:300], people,
                             old, pid, old))
                done += cur.rowcount
        if not dry:
            db.commit()
    finally:
        db.close()
    print(("（試跑）" if dry else "") + f"換好 {done} 張；跳過 {len(skipped)}")
    for s in skipped:
        print("  跳過", *s)


def rollback(ids):
    back = json.load(open(f"{BACKUP}/backup.json"))
    media = config.WEB["media_dir"]
    n = 0
    db = conn()
    try:
        with db.cursor() as cur:
            for k, b in back.items():
                if ids and int(k) not in ids:
                    continue
                for sub in ("", web_admin.THUMB_DIR):
                    dst = os.path.join(media, sub, b["cover"])
                    if not os.path.isfile(dst) and os.path.isfile(os.path.join(BACKUP, sub, b["cover"])):
                        shutil.copy2(os.path.join(BACKUP, sub, b["cover"]), dst)
                cur.execute(f"UPDATE {web_admin.TABLE} SET cover=%s, updated_by=%s, "
                            "extra=JSON_REMOVE(JSON_SET(extra, '$.cover_model', %s, '$.cover_at', %s, '$.cover_prompt', %s, "
                            "'$.cover_people', %s), '$.cover_prev') WHERE id=%s AND JSON_EXTRACT(extra, '$.cover_model')=%s",
                            (b["cover"], ACTOR + "換回", b["cover_model"], b["cover_at"], b["cover_prompt"] or "",
                             b["cover_people"] or "", int(k), MODEL))
                n += cur.rowcount
        db.commit()
    finally:
        db.close()
    print(f"換回 {n} 張")


def main():
    a = sys.argv[1:]
    ids = {int(v) for v in a[a.index("--ids") + 1:] if v.isdigit()} if "--ids" in a else set()
    rollback(ids) if "--rollback" in a else swap(ids, "--dry" in a)


if __name__ == "__main__":
    main()
