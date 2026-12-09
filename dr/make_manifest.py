#!/usr/bin/env python3
"""工作室災難復原的重建清單（2026-11-28 john：「素材和模型都是可以再下載的，已上傳的影片也不用留存。
如果單就要找一台規模相當的機器在短時間恢復即可」）。

每晚 dr_backup.sh 打包 code_studio 之前先跑這支（root、系統 python3、只用標準函式庫），產生 /home/john/studio/dr/snapshot/：
- manifest.json：ComfyUI 與外掛的 git 版本、各 venv 的 Python 版本、模型清單（放哪、多大、下載網址、要不要 HF 權限）、
  語音模型（HF 快取的 repo）、自己做的 docker 映像檔、下面 extra/ 放回去的位置。
- pip/<venv>.txt：各 venv 的 pip freeze。
- extra/：下載不到、但每日流程要用的小檔（只在有變動時才複製）：
  店長仿聲的參考錄音（knowledge/assets/presenter/voice.json 指的那一個檔）、ComfyUI 自己寫的外掛 studio_thermal、
  衛教影片開場片段 /mnt/hdd/studio/stock_video/own、自動發文紀錄 posted_fb.json。
還原：/home/john/studio/dr/studio_restore.sh（說明 README.md）。
用法：python3 make_manifest.py [--check-urls]   （--check-urls：逐一對 huggingface.co 送 HEAD 確認網址還有效，平常不用）"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

S = "/home/john/studio"
OUT = f"{S}/dr/snapshot"
HF = "https://huggingface.co"
MODEL_DIRS = [f"{S}/models_nvme", "/mnt/hdd/models/video"]          # ComfyUI 的模型（extra_model_paths.yaml）
HF_CACHE = "/mnt/hdd/models/tts/hf_cache"                               # 語音模型（Qwen3-TTS 等，HF_HOME）
VENVS = ["venv", "venv_qwentts", "venv_audio", "web/transit_map/.venv"]
DL_FILES = sorted(glob.glob(f"{S}/download*.sh") + glob.glob(f"{S}/download*.py") + [f"{S}/remaining_models.json"])
# 下載腳本裡沒寫網址的（11-28 從記憶和過去的對話紀錄找出處；qwen_3_4b 兩個 repo 檔案大小相同，用 flux2-klein-4B）
CO = f"{HF}/Comfy-Org"
KNOWN = {
    "flux-2-klein-4b-fp8.safetensors": f"{HF}/black-forest-labs/FLUX.2-klein-4b-fp8/resolve/main/flux-2-klein-4b-fp8.safetensors",
    "flux2_dev_fp8mixed.safetensors": f"{CO}/flux2-dev/resolve/main/split_files/diffusion_models/flux2_dev_fp8mixed.safetensors",
    "mistral_3_small_flux2_fp8.safetensors": f"{CO}/flux2-dev/resolve/main/split_files/text_encoders/mistral_3_small_flux2_fp8.safetensors",
    "qwen_3_4b.safetensors": f"{CO}/flux2-klein-4B/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors",
    "qwen_image_2.1_int8_convrot.safetensors": f"{CO}/Qwen-Image-2.1/resolve/main/diffusion_models/qwen_image_2.1_int8_convrot.safetensors",
    "qwen3vl_8b_int8_convrot.safetensors": f"{CO}/Qwen-Image-2.1/resolve/main/text_encoders/qwen3vl_8b_int8_convrot.safetensors",
    "qwen_image_2.1_vae_bf16.safetensors": f"{CO}/Qwen-Image-2.1/resolve/main/vae/qwen_image_2.1_vae_bf16.safetensors",
}
ARCHIVED = ("/mnt/hdd/archive/",)                                       # H3 已封存不用（11-24），不必下載
EXTRA = [  # (原本位置, extra/ 底下的名字)
    (None, "voice_ref"),                                                # 由 voice.json 決定
    (f"{S}/ComfyUI/custom_nodes/studio_thermal", "comfy_studio_thermal"),
    ("/mnt/hdd/studio/stock_video/own", "stock_video_own"),
    ("/mnt/hdd/studio/knowledge/posted_fb.json", "posted_fb.json"),
]
MODEL_EXT = (".safetensors", ".gguf", ".pth", ".pt", ".ckpt", ".bin", ".onnx")


def sh(*cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=300)
    return r.stdout.strip() if r.returncode == 0 else ""


def expand(text):
    """把下載腳本裡 VAR=值 的簡單變數展開（$H/xxx、${R}/xxx），網址才找得出來。"""
    env = {}
    for m in re.finditer(r"(?:^|;)\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=([^\s;]+)", text, re.M):   # 一行可能有好幾個 a=1; b=2
        env[m.group(1)] = m.group(2).strip("\"'")
    for _ in range(5):
        for k, v in env.items():
            env[k] = re.sub(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", lambda x: env.get(x.group(1), x.group(0)), v)
    return re.sub(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", lambda x: env.get(x.group(1), x.group(0)), text), env


def sources():
    """檔名 → (網址, 要不要 HF 權限)。從下載腳本、remaining_models.json 找。"""
    found = {}
    for f in DL_FILES:
        if not os.path.exists(f):
            continue
        raw = open(f, encoding="utf-8", errors="ignore").read()
        gated = "Authorization: Bearer" in raw
        if f.endswith(".json"):
            for it in json.load(open(f)):
                found.setdefault(os.path.basename(it["path"]), (f"{HF}/{it['repo']}/resolve/main/{it['path']}", gated))
            continue
        text, env = expand(raw)
        for m in re.finditer(r"https://huggingface\.co/[^\s\"'()]+/resolve/main/[^\s\"'()]+", text):
            found.setdefault(os.path.basename(m.group(0)), (m.group(0), gated))
        for m in re.finditer(r"^\s*dl\s+(\S+)\s+(\S+)\s+\S+", raw, re.M):      # dl repo 檔案 子資料夾
            found.setdefault(os.path.basename(m.group(2)), (f"{HF}/{m.group(1)}/resolve/main/{m.group(2)}", gated))
        base = env.get("R", "")                                              # download_s2v：清單是「路徑 目的 大小 sha」
        if base.startswith(HF):
            for m in re.finditer(r"^(\S+)\s+(/\S+)\s+(\d+)\s+([0-9a-f]{40,})$", raw, re.M):
                found.setdefault(os.path.basename(m.group(1)), (f"{base}/{m.group(1)}", gated))
    for k, v in KNOWN.items():
        found.setdefault(k, (v, "/black-forest-labs/" in v))          # 只有 BFL 的要先在 HF 同意授權
    return found


def models(src):
    out, seen = [], set()
    for root in MODEL_DIRS:
        for dp, dns, fns in os.walk(root, followlinks=True):
            dns[:] = [d for d in dns if not d.startswith(".")]                # .hf 下載暫存
            for fn in fns:
                p = os.path.join(dp, fn)
                if not fn.endswith(MODEL_EXT) or os.path.getsize(p) < 10_000_000:
                    continue
                real = os.path.realpath(p)
                if real in seen:
                    continue
                seen.add(real)
                url, gated = src.get(fn, (None, False))
                e = {"dest": p, "size": os.path.getsize(p), "url": url, "gated": gated}
                if real.startswith(ARCHIVED):
                    e["archived"] = True                                     # 封存不用：連結留著、不下載
                    e["link_to"] = real
                out.append(e)
    return sorted(out, key=lambda e: e["dest"])


def hf_repos():
    hub = f"{HF_CACHE}/hub"
    repos = [d[len("models--"):].replace("--", "/") for d in sorted(os.listdir(hub)) if d.startswith("models--")] \
        if os.path.isdir(hub) else []
    whisper = sorted(os.path.basename(p) for p in glob.glob(f"{HF_CACHE}/whisper/*.pt"))
    return {"hf_home": HF_CACHE, "repos": repos, "whisper": whisper}


def comfy():
    c = f"{S}/ComfyUI"
    nodes = []
    for d in sorted(glob.glob(f"{c}/custom_nodes/*/")):
        n = os.path.basename(d.rstrip("/"))
        if n == "__pycache__":
            continue
        top = sh("git", "-C", d, "rev-parse", "--show-toplevel")
        own = os.path.realpath(top or "") != os.path.realpath(d)               # 沒有自己的 git＝自己寫的
        nodes.append({"name": n, "own": own} if own else
                     {"name": n, "remote": sh("git", "-C", d, "remote", "get-url", "origin"),
                      "commit": sh("git", "-C", d, "rev-parse", "HEAD")})
    return {"remote": sh("git", "-C", c, "remote", "get-url", "origin"), "commit": sh("git", "-C", c, "rev-parse", "HEAD"),
            "custom_nodes": nodes}


def venvs():
    os.makedirs(f"{OUT}/pip", exist_ok=True)
    info = {}
    for v in VENVS:
        py = f"{S}/{v}/bin/python"
        if not os.path.exists(py):
            continue
        name = v.replace("/", "__")
        freeze = sh(py, "-m", "pip", "freeze")
        if freeze:
            open(f"{OUT}/pip/{name}.txt", "w").write(freeze + "\n")
        info[v] = {"python": sh(py, "-c", "import platform;print(platform.python_version())"), "freeze": f"pip/{name}.txt",
                   "packages": len(freeze.splitlines())}
    return info


def docker_images():
    out = []
    for tag, df in (("cosyvoice3:local", "tts/CosyVoice/Dockerfile.local"), ("breezyvoice:fixed", "tts/BreezyVoice/Dockerfile.fix")):
        if sh("docker", "image", "inspect", "--format", "{{.Id}}", tag):
            out.append({"tag": tag, "dockerfile": f"{S}/{df}", "context": os.path.dirname(f"{S}/{df}")})
    return out


def sync(src, dst):
    """有變動才複製（大小或修改時間不同）。"""
    if os.path.isdir(src):
        for dp, dns, fns in os.walk(src):
            dns[:] = [d for d in dns if d != "__pycache__"]
            for fn in fns:
                s = os.path.join(dp, fn)
                sync(s, os.path.join(dst, os.path.relpath(s, src)))
        return
    if os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src) and int(os.path.getmtime(dst)) == int(os.path.getmtime(src)):
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def extras():
    out = []
    voice = json.load(open(f"{S}/knowledge/assets/presenter/voice.json")).get("ref_wav")
    for orig, name in EXTRA:
        orig = orig or voice
        if not orig or not os.path.exists(orig):
            print(f"⚠ 找不到 {orig}，略過", file=sys.stderr)
            continue
        dst = f"{OUT}/extra/{name}"
        if name == "voice_ref":
            dst = f"{OUT}/extra/voice_ref/{os.path.basename(orig)}"
        sync(orig, dst)
        out.append({"from": os.path.relpath(dst, OUT), "to": orig, "dir": os.path.isdir(orig)})
    return out


def check_urls(ms):
    tok = open("/root/.cache/huggingface/token").read().strip() if os.path.exists("/root/.cache/huggingface/token") else ""
    bad = 0
    for m in ms:
        if not m["url"] or m.get("archived"):
            continue
        req = urllib.request.Request(m["url"], method="HEAD", headers={"User-Agent": "studio-dr-check/1.0"})
        if tok and m["url"].startswith(HF + "/"):                          # 權杖只送 huggingface.co
            req.add_header("Authorization", f"Bearer {tok}")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                code = r.status
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception as e:                                               # noqa: BLE001
            code = str(e)[:40]
        ok = code in (200, 302)
        bad += not ok
        print(f"{'✔' if ok else '✘'} {code} {os.path.basename(m['dest'])}")
    return bad


def main():
    t = time.time()
    os.makedirs(OUT, exist_ok=True)
    ms = models(sources())
    man = {"generated_at": time.strftime("%F %T"), "comfyui": comfy(), "venvs": venvs(), "models": ms,
           "tts": hf_repos(), "docker": docker_images(), "extra": extras(),
           "note": "還原：sudo bash /home/john/studio/dr/studio_restore.sh（見 README.md）"}
    need = [m for m in ms if not m.get("archived")]
    man["summary"] = {"models": len(need), "models_gb": round(sum(m["size"] for m in need) / 1e9, 1),
                      "no_url": [os.path.basename(m["dest"]) for m in need if not m["url"]]}
    tmp = f"{OUT}/manifest.json.tmp"
    json.dump(man, open(tmp, "w"), ensure_ascii=False, indent=1)
    os.replace(tmp, f"{OUT}/manifest.json")
    s = man["summary"]
    print(f"工作室重建清單：模型 {s['models']} 個 {s['models_gb']} GB、沒網址 {s['no_url'] or '無'}、"
          f"venv {len(man['venvs'])} 個、語音模型 {len(man['tts']['repos'])} 個、花 {time.time() - t:.0f} 秒")
    if "--check-urls" in sys.argv:
        sys.exit(1 if check_urls(ms) else 0)


if __name__ == "__main__":
    main()
