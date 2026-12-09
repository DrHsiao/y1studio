"""11-27 好評插圖：挑好的圖逐張請看圖模型（y1crm config.OCR，11434）找字、數字、商標（半尺寸總覽會漏掉小假字，例 #227 a 乾燥盒上的假品牌字）。
num_ctx 固定 8192（共用 ollama，換值會逼整顆模型重載）；不思考、一張一張來，不搶客服。
輸出 review_batch_1127/ocr_check.json：{id: {"text": bool, "where": "..."}}；有字的我再放大看。
用法：/home/john/y1crm/venv/bin/python -I review_ocr_check_1127.py"""
import base64
import glob
import io
import json
import sys
import time
import urllib.request

sys.path.insert(0, "/home/john/y1crm")
import config  # noqa: E402
from PIL import Image  # noqa: E402

O = "/mnt/hdd/studio/output"
D = f"{O}/review_batch_1127"
PROMPT = ("Look very carefully at this watercolor illustration, including small details on objects (cases, cups, headphones, "
          "boxes, bags, lamps, paper). Is there ANY text, letters, numbers, writing, logo or brand-like marking anywhere? "
          "Abstract doodle lines and grid lines do not count. Reply only JSON: "
          '{"text": true or false, "where": "short description of where, or empty"}')


def ask(png):
    im = Image.open(png).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=92)
    payload = {"model": config.OCR["model"], "stream": False, "think": False, "format": "json", "keep_alive": -1,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 200},
               "messages": [{"role": "user", "content": PROMPT, "images": [base64.b64encode(buf.getvalue()).decode()]}]}
    req = urllib.request.Request(config.OCR["ollama_url"].rstrip("/") + "/api/chat", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(json.loads(r.read())["message"]["content"])


def main():
    picks = json.load(open(f"{D}/picks_draft.json"))
    out = {}
    t0 = time.time()
    for k, png in picks.items():
        try:
            out[k] = ask(png)
        except Exception as e:  # noqa: BLE001
            out[k] = {"text": None, "where": f"錯誤：{e}"[:200]}
        if out[k].get("text") is not False:
            print(k, out[k], flush=True)
    json.dump(out, open(f"{D}/ocr_check.json", "w"), ensure_ascii=False, indent=1)
    print(f"完成 {len(out)} 張，{time.time() - t0:.0f} 秒；有字或錯誤 {sum(1 for v in out.values() if v.get('text') is not False)} 張")


if __name__ == "__main__":
    main()
