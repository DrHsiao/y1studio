"""不佔 GPU 的檢查：ComfyUI 以 CPU 模式起在 8190 → 抓 /object_info → 用 studio_night.build() 組今晚佇列的工作流程，
逐節點比對：節點型別存在、下拉選單（模型檔名）在清單內。"""
import glob, json, sys, urllib.request
sys.path.insert(0, "/home/john/studio")
import studio_night as sn

info = json.load(urllib.request.urlopen("http://127.0.0.1:8190/object_info", timeout=60))
bad = 0
for f in sorted(glob.glob("/mnt/hdd/studio/queue/*.json")):
    job = json.load(open(f)); job["_day"] = "check"
    if job["kind"] == "i2v":
        job["image"] = "example.png"
    if job["kind"] == "edit":
        job["images"] = ["example.png"] * len(job.get("image_paths", [1]))
        job["image"] = "example.png"
    g = sn.build(job)
    probs = []
    for nid, node in g.items():
        ct = node["class_type"]
        if ct not in info:
            probs.append(f"{nid}: 沒有節點 {ct}"); continue
        req = info[ct]["input"].get("required", {}) | info[ct]["input"].get("optional", {})
        for k, v in node["inputs"].items():
            if isinstance(v, list):          # 連線
                continue
            spec = req.get(k)
            if spec is None:
                probs.append(f"{nid}.{k}: {ct} 沒有這個輸入"); continue
            opts = spec[0]
            if isinstance(opts, list) and opts and k != "image" and v not in opts:
                probs.append(f"{nid}.{k}={v!r} 不在選單（共 {len(opts)} 項）")
    bad += bool(probs)
    print(("✗ " if probs else "✓ ") + f.split("/")[-1] + f"（{job['kind']}，{len(g)} 節點）")
    for p in probs:
        print("    " + p)
print("結果：", "全部通過" if not bad else f"{bad} 個工作有問題")
