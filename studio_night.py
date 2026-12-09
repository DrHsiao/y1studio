#!/usr/bin/env python3
"""電影工作室夜班（2026-11-13）：john「請注意 3 卡溫度，有整晚時間，不求快速，求硬體穩定」。

- 每張工作室卡一個 ComfyUI（CUDA_VISIBLE_DEVICES 用 UUID 認卡），依序吃 /mnt/hdd/studio/queue/*.json。
- 溫度優先：開工前把工作室卡限功耗；每件工作前等卡冷到 RESUME 以下、至少冷卻 COOLDOWN 秒；
  工作中每 5 秒看溫度，過熱就中斷這件（/interrupt），冷卻後降功耗重做一次；
  出現 GPU Xid 錯誤就立刻停用那張卡並通知 john。
- 期限：--deadline＝最晚做完的時間，預估做不完就不開（i2v 逐步預估，停在做得完的那步）；--hard-stop 一到全部收工、恢復功耗上限。
  11-15 john：GPU 時段＝週一～五 04:30～07:55、週六 04:30～08:30、週六 19:00～週一 07:55（--deadline auto 自動算，見 window()）。
  模型改放 NVMe（/home/john/studio/models_nvme）。
- 11-14 起 john 指定 5717（水冷＋冷排風扇）固定做高效能運算；夜間文字模型改放 0002。5717 功耗上限由 watercool_guard 管（300W）。
- 成品：/mnt/hdd/studio/output/<日期>/<工作 id>/（影格＋mp4＋meta.json）；最後發 Telegram 摘要給 john。

用法：venv/bin/python studio_night.py [--cards 0002,573] [--deadline 05:15] [--hard-stop 05:35] [--power 200]
"""
import argparse
import glob
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TPE = ZoneInfo("Asia/Taipei")
ROOT = "/home/john/studio"
COMFY = f"{ROOT}/ComfyUI/main.py"
PY = f"{ROOT}/venv/bin/python"
Q = "/mnt/hdd/studio/queue"
OUT = "/mnt/hdd/studio/output"
INP = "/mnt/hdd/studio/input"
LOGD = "/mnt/hdd/studio/logs"
# 每張卡的設定（11-15 john：「5717固定休息是為什麼？」「573為什麼不畫？」）：
#   cooldown／step_cooldown＝兩件之間／i2v 兩步之間「至少」休息幾秒（另外都還要冷到 RESUME 以下才開工）；
#   風冷卡（0002、573）保留休息；5717 水冷＋冷排風扇，前兩晚最高 61°C／記憶體 64°C，只看溫度、不固定休息。
#   kinds＝這張卡接哪幾種工作：573 風冷，720p 影片曾把記憶體燒到 84°C → 只接分鏡圖（t2i、edit）。
#   power＝功耗上限（None＝用 --power；5717 由 watercool_guard 管 300W）。
CARDS = {"0002": {"uuid": "GPU-3c0a0bc4-4557-3aec-3b6a-59ef7049356e", "serial": "1422019000002", "port": 8188},
         "573": {"uuid": "GPU-81a8a467-94fc-cef7-3d6d-846892c2f864", "serial": "1422019000573", "port": 8189,
                 "kinds": ("t2i", "edit", "edit_full", "edit_klein", "edit_klein3"), "power": 150, "max_clock": 765, "prefer": "light"},
         # ↑ 11-15 john：「573 的風扇很大聲」「讓573半速跑」：V100 功耗最低只能設 150W（設 100W 會被拒絕），
         #   所以另外鎖時脈 765 MHz（最高約 1530 的一半），功耗、溫度、風扇都降下來；收工一定要解除（--reset-clocks）
         "5717": {"uuid": "GPU-e2b4896a-0069-eaa5-3b55-fb17f56d0caf", "serial": "1565019015717", "port": 8190,
                  "cooldown": 0, "step_cooldown": 0, "prefer": "heavy"}}
# prefer（11-15 john：「負載量大的工作放在水冷卡」）：heavy＝先挑最重的（水冷 5717），light＝先挑最輕的（風冷 573）
PAUSE_CORE, PAUSE_MEM = 80, 84          # 工作中超過＝中斷這件
RESUME = 65                             # 開下一件之前要冷到這以下（核心與顯示記憶體都看）
COOLDOWN = 60                           # 兩件之間至少休息幾秒
STEP_COOLDOWN = 20                      # i2v 同一件的步與步之間至少休息幾秒（也要冷到 RESUME 以下）
STOP = threading.Event()                # 收到 systemctl stop（SIGTERM）：停在目前這步、進度存好再收工
# 預估（分鐘）：用 11-15 夜班實測（5717：t2i 0.6、edit 2.2～3.8、480p i2v 一步約 2）再加一點餘裕。
# 一張卡第一次用某類模型要先載入（模型在 NVMe 約 0.5～1 分，以前在 HDD 要 4～5 分）→ LOAD_MIN。
EST_MIN = {"t2i": 1.5, "edit": 4.5, "edit_full": 30, "edit_klein": 4, "edit_klein3": 8, "i2v_ltx": 45, "i2v_ltx25": 45,
           "edit_flux2dev": 20, "edit_qwen21": 15, "edit_h3": 12, "s2v": 25, "music": 6, "sfx": 3}
# 11-17 john「LTX-2.3 也一起下載測試」：模型 A/B 用的新種類（舊程式不認得 → 不會被正在跑的夜班撿走）
# 11-19 john：「想試 FLUX.2 [dev]（FP8）和 Qwen-Image-2.1，用目前的幾張圖、相同的文案看效果」→ 兩個新種類（只做評估）
# 11-21 john：「FLUX.3 Klein 和 H3-Image 都測」→ edit_h3（MiniMax-H3-Image，只做內部測試；公開要標機器生成）
EDIT_KINDS = ("edit", "edit_full", "edit_klein", "edit_klein3", "edit_flux2dev", "edit_qwen21", "edit_h3")
I2V_KINDS = ("i2v", "i2v_ltx", "i2v_ltx25")
ALL_KINDS = ("t2i", "edit", "i2v", "edit_full", "edit_klein", "edit_klein3", "i2v_ltx", "i2v_ltx25", "edit_flux2dev", "edit_qwen21",
             "edit_h3", "s2v", "music", "sfx")
# 11-28 john「配樂和環境音今晚先開始找」：music＝ACE-Step 1.5 turbo 配樂（MIT，可商用）；sfx＝Stable Audio 3 Medium 環境音／音效
#   （stable-audio-community 授權：年營收 < 100 萬美元才可商用）。照 ComfyUI/blueprints 的兩個範本；輸出 f_00001_.flac。
AUDIO_KINDS = ("music", "sfx")
# 11-24 john：「改用 FLUX.3 作業…H3 暫時封存到硬碟」→ 模型搬到 /mnt/hdd/archive/h3_20261124（NVMe 捷徑拿掉），edit_h3 不再接；
#   要恢復：把 edit_h3 加回 ALL_KINDS、ARCHIVED_KINDS 拿掉、照 /mnt/hdd/archive/h3_20261124/README.md 接回捷徑。
# 11-24 19:2x john：「如果 FLUX.3 不能解決助聽器佩戴問題的話，就把 H3 放回 NVMe 載入，專做佩戴助聽器的人」
#   → FLUX.3 耳朵重畫 A／B／C 三版後 hp03、x14、x17、x08 仍不行 → 捷徑接回（檔案仍在 /mnt/hdd/archive/h3_20261124）、edit_h3 恢復；
#   H3 只做長輩耳朵（ear_h3_1124.py），公開時要標機器生成（授權第 12 條）。
# 12-06 john「好」：NVMe 上 5 組沒在用的模型封存到 /mnt/hdd/archive/studio_models_20261206（NVMe 留捷徑）——
#   edit_klein（FLUX.2 klein 4B，11-18 後沒用）、i2v_ltx／i2v_ltx25（LTX-2.3／2.5，11-17 只跑過 A/B）、
#   edit_flux2dev（FLUX.2 [dev]，11-24 改 FLUX.3 klein）、edit_qwen21（Qwen-Image-2.1，11-21 評估後沒用）。
#   排進來的這幾種工作移到 hold/，不從硬碟慢慢載入；要恢復見該資料夾的 README.md。
ARCHIVED_KINDS = ("edit_klein", "i2v_ltx", "i2v_ltx25", "edit_flux2dev", "edit_qwen21")
# 11-23 john「我們的店長做成動態說明影片也可以」→ s2v：Wan 2.2 S2V（照片＋配音 → 開口說話；官方範本 video_wan2_2_14B_s2v，
#   lightx2v 4 步 LoRA、cfg 1）。job：image_paths＝[人物照]、audio_path＝配音 wav、prompt、width／height（16 倍數）、length（4n+1，16fps）。
#   出 f_*.png 影格 → clip.mp4 → 合上配音 clip_audio.mp4。
STEP_EST_MIN = 2.5                      # i2v 每一步（沒有這件自己的紀錄時）
LOAD_MIN = 1.5
KIND_ORDER = {"t2i": 0, "edit": 1, "edit_full": 1, "edit_klein": 1, "edit_klein3": 1, "edit_flux2dev": 1, "edit_qwen21": 1, "edit_h3": 1,
              "i2v": 2, "i2v_ltx": 2, "i2v_ltx25": 2, "s2v": 2}      # 同類排一起、模型只載一次；分鏡圖先做，影片接著用


def weight(j):
    """工作負載：i2v（720p、81 格）遠大於修圖；修圖參考圖越多、畫面越大越重；t2i 最輕。"""
    if "weight" in j:                    # 11-19：評估用的工作指定權重（例：排在當晚正式工作之後）
        return float(j["weight"])
    px = j.get("width", 1280) * j.get("height", 720) / 1e6
    if j.get("kind") in I2V_KINDS:
        return 100 + px * j.get("length", 81) / 10
    if j.get("kind") in EDIT_KINDS:
        return 10 + 2 * len(j.get("image_paths") or [j.get("image")]) + px
    return 5 + px


RETOUCH = "/home/john/studio/series/drama01/tools/retouch.py"


def outputs_of(job_id, day):
    """某件工作的輸出影格（11-17：夜班跨午夜，劇照在前一天的資料夾 → 當天找不到就找前一天）。"""
    hits = sorted(glob.glob(f"{OUT}/{day}/{job_id}/f_*.png"))
    if not hits:
        prev = (datetime.strptime(day, "%Y%m%d") - timedelta(days=1)).strftime("%Y%m%d")
        hits = sorted(glob.glob(f"{OUT}/{prev}/{job_id}/f_*.png"))
    return hits


def dep_out(p, day):
    """參考圖寫成「@工作id」＝用今天那件工作最新的輸出（11-17：先修定稿參考圖、修好的直接接給後面的分鏡）。"""
    hits = outputs_of(p[1:], day)
    return hits[-1] if hits else None


def downloading(staging="/home/john/studio/models_nvme/.staging", within=600):
    """模型下載（download_evalm_*.py）10 分鐘內還有寫入＝還在下載。"""
    newest = 0
    for root, _, fs in os.walk(staging):
        for f in fs:
            try:
                newest = max(newest, os.path.getmtime(os.path.join(root, f)))
            except OSError:
                pass
    return time.time() - newest < within


def source_ready(j):
    """i2v 要等的劇照、修圖要等的「@工作id」參考圖做好了沒（沒好的先跳過，不要讓卡空等）。"""
    if any(not os.path.exists(p) for p in j.get("requires") or []):   # 11-19：新模型還在下載 → 先跳過
        return False
    if j.get("kind") in EDIT_KINDS or j.get("kind") == "s2v":       # 11-23：s2v 的人物照也可以等「@工作id」
        day = j.get("_day") or now().strftime("%Y%m%d")
        return all(dep_out(p, day) for p in j.get("image_paths") or [] if p.startswith("@"))
    if j.get("kind") not in I2V_KINDS or not j.get("image_from") or j.get("_next") or (j.get("image") and os.path.exists(f"{INP}/{j['image']}")):
        return True
    day = j.get("_day") or now().strftime("%Y%m%d")
    return bool(outputs_of(j["image_from"], day))
NEG = ("色調艷麗，過曝，靜態，細節模糊不清，字幕，風格，作品，畫作，畫面，靜止，整體發灰，最差質量，低質量，JPEG壓縮殘留，醜陋的，"
       "殘缺的，多餘的手指，畫得不好的手部，畫得不好的臉部，畸形的，毀容的，形態畸形的肢體，手指融合，靜止不動的畫面，雜亂的背景，"
       "三條腿，背景人很多，倒著走，cartoon, anime, illustration, 3d render, plastic skin, text, watermark, logo")

log_lock = threading.Lock()


def now():
    return datetime.now(TPE)


def log(msg):
    line = f"{now():%F %T} {msg}"
    with log_lock:
        print(line, flush=True)
        with open(f"{LOGD}/studio_night.log", "a") as f:
            f.write(line + "\n")


def notify(text):
    subprocess.run(["/usr/bin/python3", "/home/john/y1crm/scripts/ops/notify.py", text], capture_output=True)


def smi(fields):
    out = subprocess.run(["nvidia-smi", f"--query-gpu=serial,{fields}", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout
    rows = {}
    for line in out.strip().splitlines():
        p = [x.strip() for x in line.split(",")]
        rows[p[0]] = p[1:]
    return rows


def temps(serial):
    r = smi("temperature.gpu,temperature.memory,power.draw").get(serial)
    def f(x):
        try:
            return float(x)
        except ValueError:
            return -1.0
    return (f(r[0]), f(r[1]), f(r[2])) if r else (-1, -1, -1)


def gpu_index(serial):
    out = subprocess.run(["nvidia-smi", "--query-gpu=index,serial", "--format=csv,noheader"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        i, s = [x.strip() for x in line.split(",")]
        if s == serial:
            return i
    return None


def set_power(serial, watts):
    i = gpu_index(serial)
    if i is not None:
        subprocess.run(["nvidia-smi", "-i", i, "-pl", str(watts)], capture_output=True)


def set_clock(serial, mhz):
    """鎖最高時脈（mhz＝None 解除）。"""
    i = gpu_index(serial)
    if i is not None:
        args = ["-lgc", f"135,{mhz}"] if mhz else ["-rgc"]
        subprocess.run(["nvidia-smi", "-i", i] + args, capture_output=True)


def xid_since(t0):
    out = subprocess.run(["journalctl", "-k", "--since", t0.strftime("%Y-%m-%d %H:%M:%S"), "--no-pager"],
                         capture_output=True, text=True).stdout
    return [l for l in out.splitlines() if "Xid" in l or "fallen off the bus" in l]


# ── ComfyUI ───────────────────────────────────────────────────────────
def api(port, path, body=None, timeout=30):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def start_comfy(card):
    c = CARDS[card]
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": c["uuid"], "PYTHONUNBUFFERED": "1",
           # 11-14：ComfyUI/custom_nodes/studio_thermal 在同一步裡面看溫度、過熱就暫停（見該檔說明）
           "STUDIO_THERMAL": "1", "STUDIO_THERMAL_LOG": f"{LOGD}/thermal_{card}.log"}
    lf = open(f"{LOGD}/comfy_{card}.log", "a")
    p = subprocess.Popen([PY, COMFY, "--listen", "127.0.0.1", "--port", str(c["port"]), "--output-directory", OUT,
                          "--input-directory", INP, "--extra-model-paths-config", f"{ROOT}/extra_model_paths.yaml",
                          "--disable-auto-launch", "--preview-method", "none"], env=env, stdout=lf, stderr=lf, cwd=f"{ROOT}/ComfyUI")
    for _ in range(180):
        try:
            api(c["port"], "/system_stats", timeout=3)
            log(f"ComfyUI（{card}）就緒，埠 {c['port']}")
            return p
        except Exception:
            if p.poll() is not None:
                raise RuntimeError(f"ComfyUI（{card}）啟動失敗，見 {LOGD}/comfy_{card}.log")
            time.sleep(2)
    raise RuntimeError(f"ComfyUI（{card}）6 分鐘內沒起來")


# ── 工作流程（ComfyUI API 格式）─────────────────────────────────────────
def _wan_models(kind, n):
    """回傳節點與（高噪、低噪）模型的節點 id。kind：i2v／t2v。"""
    pre = "I2V" if kind == "i2v" else "T2V"
    lora = ("wan2.2_i2v_lightx2v_4steps_lora_v1_{}_noise.safetensors" if kind == "i2v"
            else "wan2.2_t2v_lightx2v_4steps_lora_v1.1_{}_noise.safetensors")
    g = {}
    for k, name in (("hi", "High"), ("lo", "Low")):
        g[f"{k}_unet"] = {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": f"Wan2.2-{pre}-A14B-{name}Noise-Q8_0.gguf"}}
        g[f"{k}_lora"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": [f"{k}_unet", 0],
                          "lora_name": lora.format(name.lower()), "strength_model": 1.0}}
        g[f"{k}_shift"] = {"class_type": "ModelSamplingSD3", "inputs": {"model": [f"{k}_lora", 0], "shift": 5.0}}
    g["clip"] = {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp16.safetensors", "type": "wan", "device": "default"}}
    g["vae"] = {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}}
    g["pos"] = {"class_type": "CLIPTextEncode", "inputs": {"text": n["prompt"], "clip": ["clip", 0]}}
    g["neg"] = {"class_type": "CLIPTextEncode", "inputs": {"text": n.get("negative") or NEG, "clip": ["clip", 0]}}
    return g


def _two_stage(g, pos, neg, latent, seed, steps=4):
    g["ks1"] = {"class_type": "KSamplerAdvanced", "inputs": {
        "model": ["hi_shift", 0], "add_noise": "enable", "noise_seed": seed, "steps": steps, "cfg": 1.0,
        "sampler_name": "euler", "scheduler": "simple", "positive": pos, "negative": neg, "latent_image": latent,
        "start_at_step": 0, "end_at_step": steps // 2, "return_with_leftover_noise": "enable"}}
    g["ks2"] = {"class_type": "KSamplerAdvanced", "inputs": {
        "model": ["lo_shift", 0], "add_noise": "disable", "noise_seed": seed, "steps": steps, "cfg": 1.0,
        "sampler_name": "euler", "scheduler": "simple", "positive": pos, "negative": neg, "latent_image": ["ks1", 0],
        "start_at_step": steps // 2, "end_at_step": 10000, "return_with_leftover_noise": "disable"}}
    g["dec"] = {"class_type": "VAEDecode", "inputs": {"samples": ["ks2", 0], "vae": ["vae", 0]}}


def build(job):
    w, h = job.get("width", 1280), job.get("height", 720)
    seed = int(job.get("seed", 1))
    prefix = f"{job['_day']}/{job['id']}/f"
    if job["kind"] == "i2v":
        g = _wan_models("i2v", job)
        g["img"] = {"class_type": "LoadImage", "inputs": {"image": job["image"]}}
        g["i2v"] = {"class_type": "WanImageToVideo", "inputs": {"positive": ["pos", 0], "negative": ["neg", 0], "vae": ["vae", 0],
                    "width": w, "height": h, "length": job.get("length", 81), "batch_size": 1, "start_image": ["img", 0]}}
        _two_stage(g, ["i2v", 0], ["i2v", 1], ["i2v", 2], seed)
    elif job["kind"] == "t2i":                      # Wan 2.2 T2V 只產一格＝電影感劇照
        g = _wan_models("t2v", job)
        g["lat"] = {"class_type": "EmptyHunyuanLatentVideo", "inputs": {"width": w, "height": h, "length": 1, "batch_size": 1}}
        _two_stage(g, ["pos", 0], ["neg", 0], ["lat", 0], seed)
    elif job["kind"] == "edit":                     # 11-14 Qwen-Image-Edit-2511：修劇照（例：去掉多出來的手臂），其他保持不變
        g = {"unet": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "qwen-image-edit-2511-Q8_0.gguf"}},
             "lora": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["unet", 0], "strength_model": 1.0,
                      "lora_name": "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors"}},
             "shift": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["lora", 0], "shift": 3.1}},
             "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b.safetensors", "type": "qwen_image", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
             "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}}}
        imgs = job.get("images") or [job["image"]]
        refs = {}
        for k, nm in enumerate(imgs[:3]):
            g[f"img{k}"] = {"class_type": "LoadImage", "inputs": {"image": nm}}
            g[f"scale{k}"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": [f"img{k}", 0],
                              "upscale_method": "lanczos", "megapixels": 1.0, "resolution_steps": 8}}
            refs[f"image{k + 1}"] = [f"scale{k}", 0]
        g["pos"] = {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["clip", 0], "prompt": job["prompt"],
                    "vae": ["vae", 0], **refs}}
        g["neg"] = {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["clip", 0], "prompt": "",
                    "vae": ["vae", 0], **refs}}
        if job.get("width") and job.get("height"):     # 指定輸出尺寸（例：半身橫幅）就從空白畫布生成
            g["lat"] = {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}}
        else:                                           # 沒指定就沿用第一張參考照的構圖與比例
            g["lat"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["scale0", 0], "vae": ["vae", 0]}}
        g["ks"] = {"class_type": "KSampler", "inputs": {"model": ["shift", 0], "seed": seed, "steps": 8, "cfg": 1.0,
                   "sampler_name": "euler", "scheduler": "simple", "positive": ["pos", 0], "negative": ["neg", 0],
                   "latent_image": ["lat", 0], "denoise": 1.0}}
    elif job["kind"] == "edit_full":                # 11-17 A/B：Qwen-Image-Edit-2511 不用 Lightning（步數多、cfg>1，負面提示才有效）
        g = build({**job, "kind": "edit"})
        g.pop("save", None)
        g["shift"]["inputs"]["model"] = ["unet", 0]
        g.pop("lora", None)
        g["neg"]["inputs"]["prompt"] = job.get("negative", "")
        g["ks"]["inputs"].update({"steps": int(job.get("steps", 20)), "cfg": float(job.get("cfg", 4.0))})
    elif job["kind"] == "edit_klein":               # 11-17 A/B：FLUX.2 klein 4B（Apache 2.0；官方範例 image_flux2_klein_image_edit_4b_distilled）
        g = {"unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-4b-fp8.safetensors", "weight_dtype": "default"}},
             "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
             "pos0": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": job["prompt"]}},
             "neg0": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos0", 0]}}}
        pos, neg = ["pos0", 0], ["neg0", 0]
        for k, nm in enumerate((job.get("images") or [job["image"]])[:4]):
            g[f"img{k}"] = {"class_type": "LoadImage", "inputs": {"image": nm}}
            g[f"scale{k}"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": [f"img{k}", 0],
                              "upscale_method": "lanczos", "megapixels": 1.0, "resolution_steps": 1}}
            g[f"enc{k}"] = {"class_type": "VAEEncode", "inputs": {"pixels": [f"scale{k}", 0], "vae": ["vae", 0]}}
            g[f"rp{k}"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": pos, "latent": [f"enc{k}", 0]}}
            g[f"rn{k}"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": neg, "latent": [f"enc{k}", 0]}}
            pos, neg = [f"rp{k}", 0], [f"rn{k}", 0]
        g["lat"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}}
        g["sched"] = {"class_type": "Flux2Scheduler", "inputs": {"steps": int(job.get("steps", 4)), "width": w, "height": h}}
        g["smp"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
        g["noise"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}}
        g["guider"] = {"class_type": "CFGGuider", "inputs": {"model": ["unet", 0], "positive": pos, "negative": neg,
                       "cfg": float(job.get("cfg", 1.0))}}
        g["sca"] = {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["noise", 0], "guider": ["guider", 0],
                    "sampler": ["smp", 0], "sigmas": ["sched", 0], "latent_image": ["lat", 0]}}
        g["dec"] = {"class_type": "VAEDecode", "inputs": {"samples": ["sca", 0], "vae": ["vae", 0]}}
    elif job["kind"] == "i2v_ltx":                  # 11-17 A/B：LTX-2.3 22B distilled（官方範例 video_ltx2_3_i2v：半解析 8 步 → 放大 2 倍 → 3 步）
        ck = "ltx-2.3-22b-distilled-fp8.safetensors"
        n = int(job.get("length", 121))
        fps = float(job.get("fps", 24))
        g = {"ck": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": ck}},
             "te": {"class_type": "LTXAVTextEncoderLoader", "inputs": {"text_encoder": "gemma_3_12B_it_fp8_scaled.safetensors",
                    "ckpt_name": ck, "device": "default"}},
             "avae": {"class_type": "LTXVAudioVAELoader", "inputs": {"ckpt_name": ck}},
             "img": {"class_type": "LoadImage", "inputs": {"image": job["image"]}},
             "prep": {"class_type": "LTXVPreprocess", "inputs": {"image": ["img", 0], "img_compression": 18}},
             "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["te", 0], "text": job["prompt"]}},
             "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["te", 0], "text": job.get("negative",
                     "blurry, low quality, still frame, watermark, overlay, titles, subtitles, deformed face, extra fingers")}},
             "cond": {"class_type": "LTXVConditioning", "inputs": {"positive": ["pos", 0], "negative": ["neg", 0], "frame_rate": fps}},
             "lv": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": w // 2, "height": h // 2, "length": n, "batch_size": 1}},
             "lvi": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["ck", 2], "image": ["prep", 0], "latent": ["lv", 0],
                     "strength": 0.7, "bypass": False}},
             "la": {"class_type": "LTXVEmptyLatentAudio", "inputs": {"audio_vae": ["avae", 0], "frames_number": n,
                    "frame_rate": int(fps), "batch_size": 1}},
             "av1": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["lvi", 0], "audio_latent": ["la", 0]}},
             "g1": {"class_type": "CFGGuider", "inputs": {"model": ["ck", 0], "positive": ["cond", 0], "negative": ["cond", 1], "cfg": 1.0}},
             "smp": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
             "n1": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
             "sg1": {"class_type": "ManualSigmas", "inputs": {"sigmas": "1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"}},
             "s1": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["n1", 0], "guider": ["g1", 0], "sampler": ["smp", 0],
                    "sigmas": ["sg1", 0], "latent_image": ["av1", 0]}},
             "sep1": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["s1", 0]}},
             "upm": {"class_type": "LatentUpscaleModelLoader", "inputs": {"model_name": "ltx-2.3-spatial-upscaler-x2-1.1.safetensors"}},
             "up": {"class_type": "LTXVLatentUpsampler", "inputs": {"samples": ["sep1", 0], "upscale_model": ["upm", 0], "vae": ["ck", 2]}},
             "upi": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["ck", 2], "image": ["prep", 0], "latent": ["up", 0],
                     "strength": 1.0, "bypass": False}},
             "av2": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["upi", 0], "audio_latent": ["sep1", 1]}},
             "crop": {"class_type": "LTXVCropGuides", "inputs": {"positive": ["cond", 0], "negative": ["cond", 1], "latent": ["sep1", 0]}},
             "g2": {"class_type": "CFGGuider", "inputs": {"model": ["ck", 0], "positive": ["crop", 0], "negative": ["crop", 1], "cfg": 1.0}},
             "n2": {"class_type": "RandomNoise", "inputs": {"noise_seed": 42}},
             "sg2": {"class_type": "ManualSigmas", "inputs": {"sigmas": "0.85, 0.7250, 0.4219, 0.0"}},
             "s2": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["n2", 0], "guider": ["g2", 0], "sampler": ["smp", 0],
                    "sigmas": ["sg2", 0], "latent_image": ["av2", 0]}},
             "sep2": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["s2", 0]}},
             "dec": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["sep2", 0], "vae": ["ck", 2], "tile_size": 768,
                     "overlap": 64, "temporal_size": 4096, "temporal_overlap": 4}}}
    elif job["kind"] == "edit_klein3":              # 11-17 A/B：FLUX.3 klein（gated，FLUX Kommunity License；官方範例 image_flux3_klein_distilled_image_edit）
        g = {"unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux3-image-klein-int8-convrot.safetensors", "weight_dtype": "default"}},
             "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_4b_int8_convrot.safetensors", "type": "flux3", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
             "pos0": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": job["prompt"]}},
             "neg0": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos0", 0]}}}
        rml = {"positive": ["pos0", 0], "negative": ["neg0", 0], "vae": ["vae", 0], "resolution": "resize", "resolution.megapixels": 1.0}
        # 11-28：沒有參考圖＝純文字生成（家人照拿參考圖當「風格」，FLUX.3 會整張照抄 → 不給參考圖）
        refs = (job.get("images") or ([job["image"]] if job.get("image") else []))[:4]
        for k, nm in enumerate(refs):
            g[f"img{k}"] = {"class_type": "LoadImage", "inputs": {"image": nm}}
            rml[f"images.image{k}"] = [f"img{k}", 0]
        if refs:
            g["rml"] = {"class_type": "ReferenceMultiLatent", "inputs": rml}
        pos, neg = (["rml", 0], ["rml", 1]) if refs else (["pos0", 0], ["neg0", 0])
        g["lat"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}}
        lat, den = ["lat", 0], 1.0
        if job.get("init_denoise") and refs:       # 11-29：以第一張參考圖為底只重繪一部分（換臉要保住姿勢、位置；整張重畫會跑掉）
            g["enc"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["img0", 0], "vae": ["vae", 0]}}
            lat, den = ["enc", 0], float(job["init_denoise"])
        g["ks"] = {"class_type": "KSampler", "inputs": {"model": ["unet", 0], "seed": seed, "steps": int(job.get("steps", 16)),
                   "cfg": float(job.get("cfg", 1.0)), "sampler_name": "euler", "scheduler": "simple", "positive": pos,
                   "negative": neg, "latent_image": lat, "denoise": den}}
        g["dec"] = {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}}
    elif job["kind"] == "i2v_ltx25":                # 11-17 A/B：LTX-2.5 22B distilled int8（gated；官方範例 video_ltx2_5_i2v）
        n = int(job.get("length", 121))
        fps = float(job.get("fps", 24))
        sig1 = "1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"
        g = {"unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors",
                      "weight_dtype": "default"}},
             "te": {"class_type": "CLIPLoader", "inputs": {"clip_name": "gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors",
                    "type": "ltxv", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "ltx-2.5-video-vae-bf16.safetensors"}},
             "avae": {"class_type": "VAELoader", "inputs": {"vae_name": "ltx-2.5-audio-vae-bf16.safetensors"}},
             "img": {"class_type": "LoadImage", "inputs": {"image": job["image"]}},
             "prep": {"class_type": "LTXVPreprocess", "inputs": {"image": ["img", 0], "img_compression": 18}},
             "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["te", 0], "text": job["prompt"]}},
             "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["te", 0], "text": job.get("negative",
                     "blurry, low quality, still frame, watermark, overlay, titles, subtitles, deformed face, extra fingers")}},
             "cond": {"class_type": "LTXVConditioning", "inputs": {"positive": ["pos", 0], "negative": ["neg", 0], "frame_rate": fps}},
             "lv": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": w // 2, "height": h // 2, "length": n, "batch_size": 1}},
             "lvi": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["vae", 0], "image": ["prep", 0], "latent": ["lv", 0],
                     "strength": 0.7, "bypass": False}},
             "la": {"class_type": "LTXVEmptyLatentAudio", "inputs": {"audio_vae": ["avae", 0], "frames_number": n,
                    "frame_rate": int(fps), "batch_size": 1}},
             "av1": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["lvi", 0], "audio_latent": ["la", 0]}},
             "g1": {"class_type": "LTXVDualCFGGuider", "inputs": {"model": ["unet", 0], "positive": ["cond", 0], "negative": ["cond", 1],
                    "video_cfg": 1.0, "audio_cfg": 1.0}},
             "smp": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
             "n1": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
             "sg1": {"class_type": "ManualSigmas", "inputs": {"sigmas": sig1}},
             "s1": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["n1", 0], "guider": ["g1", 0], "sampler": ["smp", 0],
                    "sigmas": ["sg1", 0], "latent_image": ["av1", 0]}},
             "sep1": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["s1", 0]}},
             "upm": {"class_type": "LatentUpscaleModelLoader", "inputs": {"model_name": "ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors"}},
             "up": {"class_type": "LTXVLatentUpsampler", "inputs": {"samples": ["sep1", 0], "upscale_model": ["upm", 0], "vae": ["vae", 0]}},
             "upi": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["vae", 0], "image": ["prep", 0], "latent": ["up", 0],
                     "strength": 1.0, "bypass": False}},
             "av2": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["upi", 0], "audio_latent": ["sep1", 1]}},
             "g2": {"class_type": "LTXVDualCFGGuider", "inputs": {"model": ["unet", 0], "positive": ["cond", 0], "negative": ["cond", 1],
                    "video_cfg": 1.0, "audio_cfg": 1.0}},
             "n2": {"class_type": "RandomNoise", "inputs": {"noise_seed": 42}},
             "sg2": {"class_type": "ManualSigmas", "inputs": {"sigmas": "0.85, 0.7250, 0.4219, 0.0"}},
             "s2": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["n2", 0], "guider": ["g2", 0], "sampler": ["smp", 0],
                    "sigmas": ["sg2", 0], "latent_image": ["av2", 0]}},
             "sep2": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["s2", 0]}},
             "dec": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["sep2", 0], "vae": ["vae", 0], "tile_size": 512,
                     "overlap": 64, "temporal_size": 64, "temporal_overlap": 16}}}
    elif job["kind"] == "edit_flux2dev":            # 11-19 評估：FLUX.2 [dev] FP8（官方範例 image_flux2_fp8：FluxGuidance 4、參考圖 ReferenceLatent、BasicGuider）
        g = {"unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux2_dev_fp8mixed.safetensors", "weight_dtype": "default"}},
             "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "mistral_3_small_flux2_fp8.safetensors", "type": "flux2", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
             "pos0": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": job["prompt"]}},
             "fg": {"class_type": "FluxGuidance", "inputs": {"conditioning": ["pos0", 0], "guidance": float(job.get("guidance", 4.0))}}}
        cond = ["fg", 0]
        for k, nm in enumerate((job.get("images") or [job["image"]])[:4]):
            g[f"img{k}"] = {"class_type": "LoadImage", "inputs": {"image": nm}}
            g[f"scale{k}"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": [f"img{k}", 0],
                              "upscale_method": "area", "megapixels": 1.0, "resolution_steps": 1}}
            g[f"enc{k}"] = {"class_type": "VAEEncode", "inputs": {"pixels": [f"scale{k}", 0], "vae": ["vae", 0]}}
            g[f"rl{k}"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": cond, "latent": [f"enc{k}", 0]}}
            cond = [f"rl{k}", 0]
        g["guider"] = {"class_type": "BasicGuider", "inputs": {"model": ["unet", 0], "conditioning": cond}}
        g["lat"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}}
        g["sched"] = {"class_type": "Flux2Scheduler", "inputs": {"steps": int(job.get("steps", 28)), "width": w, "height": h}}
        g["smp"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
        g["noise"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}}
        g["sca"] = {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["noise", 0], "guider": ["guider", 0],
                    "sampler": ["smp", 0], "sigmas": ["sched", 0], "latent_image": ["lat", 0]}}
        g["dec"] = {"class_type": "VAEDecode", "inputs": {"samples": ["sca", 0], "vae": ["vae", 0]}}
    elif job["kind"] == "edit_qwen21":              # 11-19 評估：Qwen-Image-2.1 INT8（官方範例 image_qwen_image_2_1_image_edit：25 步、cfg 1、原生 2K）
        g = {"unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_2.1_int8_convrot.safetensors", "weight_dtype": "default"}},
             "cache": {"class_type": "QwenImage21Cache", "inputs": {"model": ["unet", 0], "device": "auto", "dtype": "default"}},
             "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_8b_int8_convrot.safetensors", "type": "qwen_image", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"}}}
        te = {"clip": ["clip", 0], "prompt": job["prompt"], "negative_prompt": job.get("negative", ""), "vae": ["vae", 0],
              "resolution": int(job.get("ref_resolution", 1024))}
        for k, nm in enumerate((job.get("images") or [job["image"]])[:10]):
            g[f"img{k}"] = {"class_type": "LoadImage", "inputs": {"image": nm}}
            te[f"images.image_{k + 1}"] = [f"img{k}", 0]
        g["te"] = {"class_type": "TextEncodeQwenImage21", "inputs": te}
        g["lat"] = {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}}
        g["ks"] = {"class_type": "KSampler", "inputs": {"model": ["cache", 0], "seed": seed, "steps": int(job.get("steps", 25)),
                   "cfg": float(job.get("cfg", 1.0)), "sampler_name": "euler", "scheduler": "simple", "positive": ["te", 0],
                   "negative": ["te", 1], "latent_image": ["lat", 0], "denoise": 1.0}}
        g["dec"] = {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}}
    elif job["kind"] == "edit_h3":                  # 11-21 測試：MiniMax-H3-Image（官方範例 image_minimax_h3_image_edit：6 步、cfg 1、euler／simple、不接負面；
        # 模型在 4～20MP 才好，官方範例先把圖放大到 4MP → 這裡直接給 4MP 畫布 2752×1536；參考圖 Picture n 由節點自己縮放；不接範例裡的提示詞擴寫）
        g = {"unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_image_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
             "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "type": "minimax", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_image_vae_fp16.safetensors"}}}
        cond = {"clip": ["clip", 0], "vae": ["vae", 0], "prompt": job["prompt"], "width": w, "height": h}
        for k, nm in enumerate((job.get("images") or [job["image"]])[:10]):
            g[f"img{k}"] = {"class_type": "LoadImage", "inputs": {"image": nm}}
            cond[f"images.image_{k + 1}"] = [f"img{k}", 0]
        g["cond"] = {"class_type": "MiniMaxH3ImageConditioning", "inputs": cond}
        g["neg"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["cond", 0]}}
        g["ks"] = {"class_type": "KSampler", "inputs": {"model": ["unet", 0], "seed": seed, "steps": int(job.get("steps", 6)),
                   "cfg": float(job.get("cfg", 1.0)), "sampler_name": "euler", "scheduler": "simple", "positive": ["cond", 0],
                   "negative": ["neg", 0], "latent_image": ["cond", 1], "denoise": 1.0}}
        g["dec"] = {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}}
    elif job["kind"] == "s2v":                      # 11-23：Wan 2.2 S2V 對嘴說話（見 ALL_KINDS 註解）
        g = {"unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_s2v_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
             "lora": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["unet", 0],
                      "lora_name": "wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors", "strength_model": 1.0}},
             "ms": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["lora", 0], "shift": 8.0}},
             "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp16.safetensors", "type": "wan", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
             "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": job["prompt"], "clip": ["clip", 0]}},
             "neg": {"class_type": "CLIPTextEncode", "inputs": {"text": job.get("negative") or NEG, "clip": ["clip", 0]}},
             "aenc": {"class_type": "AudioEncoderLoader", "inputs": {"audio_encoder_name": "wav2vec2_large_english_fp16.safetensors"}},
             "audio": {"class_type": "LoadAudio", "inputs": {"audio": job["audio"]}},
             "aout": {"class_type": "AudioEncoderEncode", "inputs": {"audio_encoder": ["aenc", 0], "audio": ["audio", 0]}},
             "img": {"class_type": "LoadImage", "inputs": {"image": (job.get("images") or [job["image"]])[0]}},
             "s2v": {"class_type": "WanSoundImageToVideo", "inputs": {"positive": ["pos", 0], "negative": ["neg", 0], "vae": ["vae", 0],
                     "width": w, "height": h, "length": int(job.get("length", 77)), "batch_size": 1,
                     "audio_encoder_output": ["aout", 0], "ref_image": ["img", 0]}},
             "ks": {"class_type": "KSampler", "inputs": {"model": ["ms", 0], "seed": seed, "steps": int(job.get("steps", 4)),
                    "cfg": float(job.get("cfg", 1.0)), "sampler_name": "uni_pc", "scheduler": "simple", "positive": ["s2v", 0],
                    "negative": ["s2v", 1], "latent_image": ["s2v", 2], "denoise": 1.0}},
             "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}}}
        # 11-23：超過約 5 秒的台詞 → 第一段 77 格，之後用 WanSoundImageToVideoExtend 接續（官方長片做法），latent 在時間軸接起來再解碼
        total = int(job.get("length", 77))
        if total > 81:
            g["s2v"]["inputs"]["length"] = 77
            prev, done, k = "ks", 77, 0
            while done < total:
                k += 1
                n = min(77, total - done)
                n = n + (4 - (n - 1) % 4) % 4                     # 4n+1
                g[f"ext{k}"] = {"class_type": "WanSoundImageToVideoExtend", "inputs": {
                    "positive": ["pos", 0], "negative": ["neg", 0], "vae": ["vae", 0], "length": n, "video_latent": [prev, 0],
                    "audio_encoder_output": ["aout", 0], "ref_image": ["img", 0]}}
                g[f"ks{k}"] = {"class_type": "KSampler", "inputs": {"model": ["ms", 0], "seed": seed + k, "steps": int(job.get("steps", 4)),
                               "cfg": float(job.get("cfg", 1.0)), "sampler_name": "uni_pc", "scheduler": "simple",
                               "positive": [f"ext{k}", 0], "negative": [f"ext{k}", 1], "latent_image": [f"ext{k}", 2], "denoise": 1.0}}
                g[f"cat{k}"] = {"class_type": "LatentConcat", "inputs": {"samples1": [prev if k == 1 else f"cat{k - 1}", 0],
                                                                        "samples2": [f"ks{k}", 0], "dim": "t"}}
                if k == 1:
                    g["cat1"]["inputs"]["samples1"] = ["ks", 0]
                # 下一段接在「到目前為止整段」後面（frame_offset 才對得上聲音）
                prev = f"cat{k}"
                done += n
            g["dec"]["inputs"]["samples"] = [prev, 0]
    elif job["kind"] == "music":                    # 11-28：ACE-Step 1.5 turbo（blueprints/Text to Audio (ACE-Step 1.5)：8 步、cfg 1、euler、shift 3）
        sec = float(job.get("seconds", 60))
        g = {"unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "acestep_v1.5_turbo.safetensors", "weight_dtype": "default"}},
             "ms": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["unet", 0], "shift": float(job.get("shift", 3))}},
             "clip": {"class_type": "DualCLIPLoader", "inputs": {"clip_name1": "qwen_0.6b_ace15.safetensors",
                      "clip_name2": "qwen_4b_ace15.safetensors", "type": "ace", "device": "default"}},
             "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "ace_1.5_vae.safetensors"}},
             "pos": {"class_type": "TextEncodeAceStepAudio1.5", "inputs": {"clip": ["clip", 0], "tags": job["prompt"],
                     "lyrics": job.get("lyrics", "[Instrumental]"), "seed": seed, "bpm": int(job.get("bpm", 90)), "duration": sec,
                     "timesignature": str(job.get("timesignature", "4")), "language": job.get("language", "en"),
                     "keyscale": job.get("keyscale", "C major"), "generate_audio_codes": bool(job.get("audio_codes", True)),
                     "cfg_scale": float(job.get("lm_cfg", 2.0)), "temperature": 0.85, "top_p": 0.9, "top_k": 0, "min_p": 0.0}},
             "neg": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}},
             "lat": {"class_type": "EmptyAceStep1.5LatentAudio", "inputs": {"seconds": sec, "batch_size": 1}},
             "ks": {"class_type": "KSampler", "inputs": {"model": ["ms", 0], "seed": seed, "steps": int(job.get("steps", 8)),
                    "cfg": float(job.get("cfg", 1.0)), "sampler_name": "euler", "scheduler": "simple", "positive": ["pos", 0],
                    "negative": ["neg", 0], "latent_image": ["lat", 0], "denoise": 1.0}},
             "dec": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}}}
    elif job["kind"] == "sfx":                      # 11-28：Stable Audio 3 Medium（blueprints/Audio Generation：8 步、cfg 1、lcm；提示詞自己寫，不用 Qwen 擴寫）
        sec = float(job.get("seconds", 30))
        g = {"ck": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "stable_audio_3_medium.safetensors"}},
             "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "t5gemma_b_b_ul2.safetensors", "type": "stable_audio",
                      "device": "default"}},
             "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": job["prompt"]}},
             "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": job.get("negative", "")}},
             "lat": {"class_type": "EmptyLatentAudio", "inputs": {"seconds": sec, "batch_size": 1}},
             "ks": {"class_type": "KSampler", "inputs": {"model": ["ck", 0], "seed": seed, "steps": int(job.get("steps", 8)),
                    "cfg": float(job.get("cfg", 1.0)), "sampler_name": "lcm", "scheduler": "simple", "positive": ["pos", 0],
                    "negative": ["neg", 0], "latent_image": ["lat", 0], "denoise": 1.0}},
             "dec": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["ks", 0], "vae": ["ck", 2]}}}
    else:
        raise ValueError(f"不支援的工作種類：{job['kind']}")
    if job["kind"] in AUDIO_KINDS:
        g["save"] = {"class_type": "SaveAudio", "inputs": {"audio": ["dec", 0], "filename_prefix": prefix}}
        return g
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": prefix}}
    return g


STEPS = 4                                # Lightning LoRA 4 步：前 2 步高噪模型、後 2 步低噪模型
# 12-08 john「好」（測試背景冒陌生人）：i2v 工作加 "hq": true → 前半段高噪模型不掛加速 LoRA、20 步排程的前 10 步、cfg 3.5（負面提示才有效），
#   後半段照舊（4 步排程的第 3、4 步、加速 LoRA、cfg 1）。兩段在同一個 sigma 0.8333（shift 5、simple）交接。共 12 步＋解碼，720p 81 格約 1 小時 53 分。
HQ_HI, HQ_TOTAL, HQ_CFG = 10, 20, 3.5


def nsteps(job):
    return HQ_HI + STEPS - STEPS // 2 if job.get("hq") else STEPS


def build_i2v_step(job, k):
    """11-14 john「每算一步就停下來降溫」：i2v 一次只算第 k 步（0～STEPS-1），結果存成 latent，
    下一步從存檔接著算（同一個 ComfyUI 裡文字編碼、起始圖編碼會快取，不會每步重做）。
    flow 模型的 KSamplerAdvanced 每段開頭乘 (1-σ)、結尾除 (1-σ)，分步與一次算完數學上相同。"""
    w, h = job.get("width", 1280), job.get("height", 720)
    g = _wan_models("i2v", job)
    g["img"] = {"class_type": "LoadImage", "inputs": {"image": job["image"]}}
    g["i2v"] = {"class_type": "WanImageToVideo", "inputs": {"positive": ["pos", 0], "negative": ["neg", 0], "vae": ["vae", 0],
                "width": w, "height": h, "length": job.get("length", 81), "batch_size": 1, "start_image": ["img", 0]}}
    if k > 0:
        g["load"] = {"class_type": "LoadLatent", "inputs": {"latent": job["_latent"]}}
    hi, total, cfg, at = k < STEPS // 2, STEPS, 1.0, k
    if job.get("hq"):
        hi = k < HQ_HI
        if hi:
            total, cfg = HQ_TOTAL, float(job.get("cfg", HQ_CFG))
            g["hi_shift"]["inputs"]["model"] = ["hi_unet", 0]          # 不掛加速 LoRA
            g.pop("hi_lora")
        else:
            at = k - HQ_HI + STEPS // 2
    g["ks"] = {"class_type": "KSamplerAdvanced", "inputs": {
        "model": ["hi_shift" if hi else "lo_shift", 0], "add_noise": "enable" if k == 0 else "disable",
        "noise_seed": int(job.get("seed", 1)), "steps": total, "cfg": cfg, "sampler_name": "euler", "scheduler": "simple",
        "positive": ["i2v", 0], "negative": ["i2v", 1], "latent_image": ["i2v", 2] if k == 0 else ["load", 0],
        "start_at_step": at, "end_at_step": at + 1, "return_with_leftover_noise": "enable" if k < nsteps(job) - 1 else "disable"}}
    g["save"] = {"class_type": "SaveLatent", "inputs": {"samples": ["ks", 0], "filename_prefix": f"{job['_day']}/{job['id']}/step{k}"}}
    return g


def build_decode(job):
    """最後一步存好的 latent → 解碼成影格。"""
    return {"vae": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
            "load": {"class_type": "LoadLatent", "inputs": {"latent": job["_latent"]}},
            "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["load", 0], "vae": ["vae", 0]}},
            "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": f"{job['_day']}/{job['id']}/f"}}}


def to_mp4(frame_dir, fps=16):
    import imageio_ffmpeg
    frames = sorted(glob.glob(f"{frame_dir}/f_*.png"))
    if len(frames) < 2:
        return None
    out = f"{frame_dir}/clip.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps),
                    "-pattern_type", "glob", "-i", f"{frame_dir}/f_*.png", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "16", "-movflags", "+faststart", out], check=True)
    return out


# ── 主迴圈 ────────────────────────────────────────────────────────────
class Card:
    def __init__(self, name, power):
        self.name, self.c, self.power = name, CARDS[name], power
        self.proc, self.disabled, self.done = None, False, []
        self.loaded = set()                             # 這張卡已經載入過的模型種類（第一次要多算載入時間）


def wait_cool(card, stop_at, cooldown=None):
    if cooldown is None:
        cooldown = card.c.get("cooldown", COOLDOWN)
    t0 = time.time()
    while True:
        core, mem, _ = temps(card.c["serial"])
        if (core <= RESUME and mem <= RESUME + 5 and time.time() - t0 >= cooldown) or now() >= stop_at or STOP.is_set():
            return core, mem
        time.sleep(5 if cooldown < COOLDOWN else 10)


def thermal_pauses(card, since_size):
    """這件工作期間 ComfyUI 溫控暫停了幾次、共幾秒（讀 thermal_<卡>.log 新增的行）。"""
    p = f"{LOGD}/thermal_{card.name}.log"
    try:
        with open(p) as f:
            f.seek(since_size)
            lines = [l for l in f.read().splitlines() if "暫停" in l]
    except OSError:
        return 0, 0
    sec = 0
    for l in lines:
        try:
            sec += int(l.split("→ 等 ")[1].split(" 秒")[0])
        except (IndexError, ValueError):
            pass
    return len(lines), sec


def log_size(card):
    try:
        return os.path.getsize(f"{LOGD}/thermal_{card.name}.log")
    except OSError:
        return 0


def run_i2v(card, job, jf, deadline, hard_stop):
    """一步一步算，每步做完就存 latent、把進度寫回工作檔（_next、_latent）。
    中途過熱、到期限或程式被停，都從存好的那一步接著做（今晚或明晚），不用從頭來。"""
    outdir = f"{OUT}/{job['_day']}/{job['id']}"
    os.makedirs(outdir, exist_ok=True)
    n = nsteps(job)
    mx, t0, aborts = [0.0, 0.0, 0.0], time.time(), 0
    while job.get("_next", 0) <= n and not STOP.is_set():
        k = job.get("_next", 0)
        what = f"第 {k + 1}／{n} 步" if k < n else "解碼"
        hist = job.get("_step_sec") or []
        step_est = timedelta(minutes=(sum(hist) / len(hist) / 60 * 1.2) if hist else STEP_EST_MIN)
        if now() + step_est > deadline:                  # 這一步預估做不完：停在這步之前（進度已存，下次接著做）
            return {"status": "paused", "sec": round(time.time() - t0), "max": mx, "msg": f"期限到，停在{what}之前"}
        core, mem = wait_cool(card, hard_stop, None if k == job.get("_first", k) else card.c.get("step_cooldown", STEP_COOLDOWN))
        job.setdefault("_first", k)
        log(f"[{card.name}] {job['id']} {what}開始（{core:.0f}°C／記憶體 {mem:.0f}°C）")
        try:
            r = run_job(card, build_i2v_step(job, k) if k < n else build_decode(job), hard_stop)
        except Exception as e:
            r = {"status": "stopped" if STOP.is_set() else "error", "msg": str(e)[:300], "sec": 0, "max": [0, 0, 0]}
        mx = [max(a, b) for a, b in zip(mx, r["max"])]
        if r["status"] == "ok":
            if k < n:
                src = sorted(glob.glob(f"{outdir}/step{k}_*.latent"), key=os.path.getmtime)
                if not src:
                    return {"status": "error", "sec": round(time.time() - t0), "max": mx, "msg": f"{what}做完但找不到 latent 檔"}
                name = f"{job['id']}_step{k}.latent"
                shutil.copy(src[-1], f"{INP}/{name}")
                job["_latent"] = name
            job["_next"] = k + 1
            job.setdefault("_step_sec", []).append(r["sec"])
            json.dump(job, open(jf, "w"), ensure_ascii=False)
            log(f"[{card.name}] {job['id']} {what}完成 {r['sec'] / 60:.1f} 分，最高 {r['max'][0]:.0f}°C／記憶體 {r['max'][1]:.0f}°C／{r['max'][2]:.0f}W")
            continue
        if r["status"] == "stopped":
            return {**r, "status": "paused", "sec": round(time.time() - t0), "max": mx, "msg": "程式被停止"}
        if r["status"] == "thermal_abort" and aborts == 0:
            aborts += 1
            log(f"[{card.name}] ⚠ {job['id']} {what}過熱中斷（{r['max'][0]:.0f}°C／記憶體 {r['max'][1]:.0f}°C），前 {k} 步已存檔，冷卻後重做這一步")
            continue
        return {**r, "sec": round(time.time() - t0), "max": mx}
    if job.get("_next", 0) <= n:
        return {"status": "paused", "sec": round(time.time() - t0), "max": mx, "msg": "程式停止"}
    return {"status": "ok", "sec": round(time.time() - t0), "max": mx, "msg": ""}


def run_job(card, job_or_graph, hard_stop):
    port = card.c["port"]
    g = job_or_graph if "kind" not in job_or_graph else build(job_or_graph)
    pid = api(port, "/prompt", {"prompt": g, "client_id": "studio_night"})["prompt_id"]
    mx = [0.0, 0.0, 0.0]
    t0 = time.time()
    while True:
        time.sleep(5)
        core, mem, pw = temps(card.c["serial"])
        mx = [max(mx[0], core), max(mx[1], mem), max(mx[2], pw)]
        if core >= PAUSE_CORE or mem >= PAUSE_MEM:
            api(port, "/interrupt", {})
            return {"status": "thermal_abort", "sec": round(time.time() - t0), "max": mx}
        if now() >= hard_stop:
            api(port, "/interrupt", {})
            return {"status": "deadline_abort", "sec": round(time.time() - t0), "max": mx}
        if STOP.is_set():
            api(port, "/interrupt", {})
            return {"status": "stopped", "sec": round(time.time() - t0), "max": mx}
        h = api(port, f"/history/{pid}")
        if pid in h:
            st = h[pid].get("status", {})
            ok = st.get("status_str") == "success"
            return {"status": "ok" if ok else "error", "sec": round(time.time() - t0), "max": mx,
                    "msg": "" if ok else json.dumps(st.get("messages", ""))[-500:]}


def worker(card, jobs_lock, deadline, hard_stop, summary, t_start):
    skip = set()                                         # 今晚這張卡不再挑的（例：做到一半暫停的）
    while not card.disabled and not STOP.is_set():
        with jobs_lock:
            loaded = []
            for f in glob.glob(f"{Q}/*.json"):
                try:
                    j0 = json.load(open(f))
                except Exception:
                    continue
                if j0.get("kind") in ARCHIVED_KINDS:     # 11-24 john：H3 暫時封存 → 排進來的 H3 工作移到 hold/，不做
                    os.makedirs(f"{Q}/hold", exist_ok=True)
                    os.rename(f, f"{Q}/hold/{os.path.basename(f)}")
                    log(f"[{card.name}] {j0.get('id')} 是 {j0.get('kind')}（已封存的模型）→ 移到 hold/，不做")
                    continue
                loaded.append((f, j0))
            # 有 i2v 在等的劇照最優先（不管哪張卡），水冷卡才能早點開始拍最重的影片
            needed = {j.get("image_from") for _, j in loaded if j.get("kind") in I2V_KINDS and not source_ready(j)}
            needed |= {p[1:] for _, j in loaded if j.get("kind") == "edit" and not source_ready(j)
                       for p in j.get("image_paths") or [] if p.startswith("@")}
            files = []
            for f, j in loaded:
                w = weight(j)
                # 水冷卡先挑最重、風冷卡先挑最輕；沒設的照種類排（同類一起、模型只載一次）
                key = {"heavy": -w, "light": w}.get(card.c.get("prefer"), KIND_ORDER.get(j.get("kind"), 9))
                files.append((key - 10000 if j.get("id") in needed else key, f, j))
            job_file = None
            # 同類連著做（11-15 john：「3 卡的工作有最佳化嗎？」）：水冷卡在影片與修圖之間每切一次要重載模型（多 1.5～2 分），
            # 所以還有影片在等劇照、而這張卡也還有修圖可做時，先不開影片；等劇照都齊了再一次連拍全部影片。
            edits_left = any(j.get("kind") in ("t2i",) + EDIT_KINDS and j.get("card", "any") in ("any", card.name)
                             and j.get("kind") in card.c.get("kinds", ALL_KINDS) for _, j in loaded)
            for _, f, j in sorted(files, key=lambda x: (x[0], x[1])):
                if j.get("kind") in I2V_KINDS and needed and edits_left and not j.get("_next"):
                    continue
                if (j.get("card", "any") in ("any", card.name) and j.get("id") not in skip
                        and j.get("kind") in card.c.get("kinds", ALL_KINDS) and source_ready(j)):
                    job_file = f
                    os.rename(f, f + f".running-{card.name}")
                    break
        if not job_file:
            # 剩下的都在等別件工作的輸出、而那件還在佇列或正在做 → 等一下再挑；等的那件已經不在了（失敗）就收工
            alive = set()
            for f in glob.glob(f"{Q}/*.json*"):
                try:
                    alive.add(json.load(open(f)).get("id"))
                except Exception:
                    continue
            if needed & alive:
                time.sleep(20)
                continue
            # 11-19：還有工作在等新模型下載（requires），而且下載還在進行（10 分鐘內有寫入）→ 等下載，不收工
            if any(any(not os.path.exists(p) for p in j.get("requires") or []) for _, j in loaded) and downloading():
                time.sleep(60)
                continue
            return
        jf = job_file + f".running-{card.name}"
        job = json.load(open(jf))
        job["_day"] = job.get("_day") or now().strftime("%Y%m%d")   # 接著做的工作沿用第一次的日期資料夾
        est = timedelta(minutes=EST_MIN.get(job["kind"], 30) + (LOAD_MIN if job["kind"] not in card.loaded else 0))
        # 「截止」＝最晚做完的時間（11-15 john：07:55 前收完，08:00 要載入白天模型）：預估做不完就不開；
        # i2v 每步都存檔，在 run_i2v 裡逐步預估，做不完就停在那一步
        if now() >= deadline or (job["kind"] != "i2v" and now() + est > deadline):
            os.rename(jf, job_file)                      # 放回去，明晚再做
            log(f"[{card.name}] 期限到了，{job['id']} 留到下次")
            return
        if job.get("image_paths"):                      # 11-14：修圖可放多張參考照（例：店長的真人照片），最多 3 張
            names = []
            # 11-23：H3 一次最多 10 張參考圖（build 裡各模型自己再截：FLUX.2 4 張、H3 10 張）；原本固定 3 張會把第 4 張以後丟掉、提示詞的 <Picture 4> 對不到
            # 11-24：FLUX.3 klein（ReferenceMultiLatent）也吃 4 張——原本截成 3 張，k3m 櫃檯測試的第 4 張門市照沒進去
            for k, pth in enumerate(job["image_paths"][:{"edit_h3": 10, "edit_klein3": 4, "edit_flux2dev": 4}.get(job.get("kind"), 3)]):
                pth = dep_out(pth, job["_day"]) if pth.startswith("@") else pth
                nm = f"{job['id']}_ref{k}{os.path.splitext(pth)[1]}"
                shutil.copy(pth, f"{INP}/{nm}")
                names.append(nm)
            job["images"] = names
        elif job.get("image") and os.path.exists(f"{INP}/{job['image']}"):
            pass                                         # 接著做的：起始圖已經在 input 了
        elif job.get("image_from"):                      # 接續今晚做好的劇照（例：s1 劇照 → s1 影片）
            src = outputs_of(job["image_from"], job["_day"])
            if not src:
                os.rename(jf, job_file)
                log(f"[{card.name}] {job['id']} 等的劇照 {job['image_from']} 還沒好（或失敗），先跳過")
                time.sleep(30)
                if not any(json.load(open(f)).get("kind") in ("t2i",) + EDIT_KINDS for f in glob.glob(f"{Q}/*.json*")):
                    return                               # 劇照都做完了還沒有 → 這件今晚做不了
                continue
            shutil.copy(src[-1], f"{INP}/{job['id']}_start.png")   # 最新那張（同一天同 id 重拍時 [0] 會拿到舊的）
            job["image"] = f"{job['id']}_start.png"
        if job.get("audio_path"):                       # 11-23 s2v：配音檔也放進 input
            an = f"{job['id']}_audio{os.path.splitext(job['audio_path'])[1]}"
            shutil.copy(job["audio_path"], f"{INP}/{an}")
            job["audio"] = an
        size0 = log_size(card)
        if job["kind"] == "i2v":
            nxt = job.get("_next", 0)
            log(f"[{card.name}] 開始 {job['id']}（i2v {job.get('width', 1280)}×{job.get('height', 720)}、{job.get('length', 81)} 格，"
                f"{'從第 ' + str(nxt + 1) + ' 步接著做' if nxt else '一步一步算、每步存檔'}）")
            r = run_i2v(card, job, jf, deadline, hard_stop)
            card.loaded.add("i2v")
            r["thermal_pauses"], r["thermal_pause_sec"] = thermal_pauses(card, size0)
            if r["status"] in ("paused", "thermal_abort", "deadline_abort") and job.get("_next", 0) <= nsteps(job):
                job.pop("_first", None)
                json.dump(job, open(jf, "w"), ensure_ascii=False)
                os.rename(jf, job_file)                  # 進度在工作檔裡，下次從 _next 那步接著做
                skip.add(job["id"])
                summary.append({**job, **r})
                log(f"[{card.name}] ⏸ {job['id']} 做完 {job.get('_next', 0)}／{nsteps(job)} 步、進度已存，下次接著做（{r['status']}，"
                    f"最高 {r['max'][0]:.0f}°C／記憶體 {r['max'][1]:.0f}°C，溫控暫停 {r['thermal_pauses']} 次）")
                continue
        else:
            core, mem = wait_cool(card, hard_stop)
            log(f"[{card.name}] 開始 {job['id']}（{job['kind']}，開工前 {core:.0f}°C／記憶體 {mem:.0f}°C）")
            try:
                r = run_job(card, job, hard_stop)
            except Exception as e:
                r = {"status": "error", "msg": str(e)[:300], "sec": 0, "max": [0, 0, 0]}
            card.loaded.add(job["kind"])
            r["thermal_pauses"], r["thermal_pause_sec"] = thermal_pauses(card, size0)
            if r["status"] == "stopped":                 # 11-17：被停（緊急任務讓卡、收工）→ 放回佇列，之後重畫（原本會被當成做完移走）
                os.rename(jf, job_file)
                log(f"[{card.name}] ⏸ {job['id']} 被停止，放回佇列")
                continue
        if r["status"] == "thermal_abort" and job["kind"] != "i2v" and not job.get("_retried"):
            log(f"[{card.name}] ⚠ {job['id']} 過熱中斷（最高 {r['max'][0]:.0f}°C／記憶體 {r['max'][1]:.0f}°C），降到 {min(card.power, 150)}W 冷卻後重做一次")
            card.power = min(card.power, 150)           # 只往下調（573 半速 100W 不會被調回 150W）
            set_power(card.c["serial"], card.power)
            job["_retried"] = True
            json.dump(job, open(jf, "w"), ensure_ascii=False)
            os.rename(jf, job_file)
            continue
        outdir = f"{OUT}/{job['_day']}/{job['id']}"
        os.makedirs(outdir, exist_ok=True)
        mp4 = None
        if r["status"] == "ok" and job["kind"] in EDIT_KINDS and job.get("retouch"):
            # 11-17 john：店長不該有斑和皺紋 → 出圖後自動修膚（原圖留 raw_f_*.png，不會被 f_*.png 撿到）
            try:
                newest = sorted(glob.glob(f"{outdir}/f_*.png"))[-1]
                rt = subprocess.run([sys.executable, RETOUCH, newest, "--keep-raw", "--strength", str(job["retouch"])],
                                    capture_output=True, text=True, timeout=120)
                r["msg"] = (r.get("msg", "") + " 修膚：" + (rt.stdout.strip().splitlines() or ["?"])[-1]).strip()
            except Exception as e:
                r["msg"] = (r.get("msg", "") + f" 修膚失敗：{e}").strip()
        if r["status"] == "ok" and (job["kind"] in I2V_KINDS or job["kind"] == "s2v"):
            try:
                mp4 = to_mp4(outdir, fps=job.get("fps", 16))
                if job["kind"] == "s2v" and mp4 and job.get("audio_path"):   # 合上配音（影格長度以影片為準）
                    import imageio_ffmpeg
                    mux = f"{outdir}/clip_audio.mp4"
                    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", "-i", mp4,
                                    "-i", job["audio_path"], "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                                    "-b:a", "160k", "-shortest", mux], check=True)
                    mp4 = mux
            except Exception as e:
                r["msg"] = f"轉 mp4 失敗：{e}"
        meta = {**job, **r, "card": card.name, "power_limit": card.power, "mp4": mp4, "finished": now().isoformat(timespec="seconds")}
        json.dump(meta, open(f"{outdir}/meta.json", "w"), ensure_ascii=False, indent=1)
        os.makedirs(f"{Q}/done", exist_ok=True)
        shutil.move(jf, f"{Q}/done/{os.path.basename(job_file)}")
        summary.append(meta)
        log(f"[{card.name}] {'✅' if r['status'] == 'ok' else '❌'} {job['id']} {r['status']} {r['sec'] / 60:.1f} 分，"
            f"最高 {r['max'][0]:.0f}°C／記憶體 {r['max'][1]:.0f}°C／{r['max'][2]:.0f}W，"
            f"溫控暫停 {r.get('thermal_pauses', 0)} 次共 {r.get('thermal_pause_sec', 0) / 60:.1f} 分 {r.get('msg', '')[:120]}")
        bad = xid_since(t_start)
        if bad:
            card.disabled = True
            log(f"[{card.name}] ❌ 偵測到 GPU 錯誤，停用這張卡：{bad[-1][:200]}")
            notify(f"⚠️ 電影工作室：偵測到 GPU 錯誤（{card.name}），已停用該卡\n{bad[-1][:300]}")


def window(t):
    """GPU 可以給工作室的時段（台北）。回 (最晚做完, 硬停)；不在時段內回 None。最晚做完＝硬停前 5 分鐘。
    11-17 john 起：**每晚 21:00～隔天 07:55**（週五晚上到週六 08:30）；週六 19:00 一路到週一 07:55。
      理由：IG 停用後夜裡沒有要用 Flash-Next 的工作；台股平台只有平日 16:20～約 20:40 的 AI 批次（openclaw-twv-sbox，
      要趕 21:00 晚報，--check 會等它做完）；08:10 粉專預製要 Flash-Next。時段內 LINE 客服、OCR 由夜間 qwen 27b 負責。
    （11-15 原本：平日 04:30～07:55、週六 04:30～08:30、週六 19:00～週一 07:55）"""
    wd, hm = t.weekday(), (t.hour, t.minute)            # weekday：0＝週一 … 5＝週六、6＝週日

    def at(days, hh, mm):
        end = (t + timedelta(days=days)).replace(hour=hh, minute=mm, second=0, microsecond=0)
        return end - timedelta(minutes=5), end
    if (wd == 5 and hm >= (19, 0)) or wd == 6 or (wd == 0 and hm < (7, 55)):
        return at((7 - wd) % 7, 7, 55)                  # 週末：一路到這個週一 07:55
    if wd <= 3 and hm >= (21, 0):
        return at(1, 7, 55)                              # 週一～四晚上 → 隔天 07:55
    if wd == 4 and hm >= (21, 0):
        return at(1, 8, 30)                              # 週五晚上 → 週六 08:30
    if 1 <= wd <= 4 and hm < (7, 55):
        return at(0, 7, 55)                              # 週二～五清晨（前一晚的延續）
    if wd == 5 and hm < (8, 30):
        return at(0, 8, 30)                              # 週六清晨
    return None


URGENT = "/run/studio_urgent"                            # studio_urgent.sh start 寫的「讓卡到幾點」（epoch 秒）
BUSY_UNITS = ("openclaw-twv-sbox.service",)              # 台股 AI 批次（要 Flash-Next）還在跑就先不開工


def hold_reason():
    """不該開工的原因（緊急任務讓卡中、台股 AI 批次還沒做完）；沒有回空字串。"""
    try:
        until = float(open(URGENT).read().strip())
        if time.time() < until:
            return f"緊急任務讓卡到 {datetime.fromtimestamp(until):%H:%M}"
        os.remove(URGENT)                                # 過期就當作做完了
    except (OSError, ValueError):
        pass
    for u in BUSY_UNITS:
        if subprocess.run(["systemctl", "is-active", "--quiet", u]).returncode == 0:
            return f"{u} 還在跑"
    return ""


def main():
    if "--reset-clocks" in sys.argv:                     # systemd ExecStopPost：收工後一定解除時脈鎖（白天 Flash-Next 要全速）
        for c in CARDS.values():
            if c.get("max_clock"):
                set_clock(c["serial"], None)
        sys.exit(0)
    if "--check" in sys.argv:                            # systemd ExecCondition：在時段內、佇列有工作才換模型開工
        w = window(now())                                # 離最晚做完不到 10 分鐘就不開了（免得白白換一次模型）
        ok = w is not None and now() < w[0] - timedelta(minutes=10) and bool(glob.glob(f"{Q}/*.json"))
        why = hold_reason() if ok else ""
        if why:
            log(f"── 時段內、佇列有工作，但{why} → 這次不開工")
        sys.exit(0 if ok and not why else 1)
    ap = argparse.ArgumentParser()
    ap.add_argument("--cards", default="5717")
    ap.add_argument("--deadline", default="05:15")
    ap.add_argument("--hard-stop", default="05:35")
    ap.add_argument("--power", type=int, default=200)
    a = ap.parse_args()
    for d in (Q, OUT, INP, LOGD):
        os.makedirs(d, exist_ok=True)
    t_start = now()
    signal.signal(signal.SIGTERM, lambda *_: STOP.set())
    for f in glob.glob(f"{Q}/*.json.running-*"):    # 上次被硬殺留下的，放回佇列（進度在檔案裡）
        os.rename(f, f.split(".running-")[0])

    def at(hhmm):
        h, m = map(int, hhmm.split(":"))
        t = t_start.replace(hour=h, minute=m, second=0, microsecond=0)
        return t if t > t_start else t + timedelta(days=1)
    if a.deadline == "auto":                             # 依 window() 的時段自動算
        w = window(t_start)
        if not w:
            log("── 現在不在工作室時段（每晚 21:00～隔天 07:55、週五晚到週六 08:30、週六 19:00～週一 07:55），不開工")
            return
        deadline, hard_stop = w
    else:
        deadline, hard_stop = at(a.deadline), at(a.hard_stop)
    cards = [Card(n, CARDS[n].get("power") or a.power) for n in a.cards.split(",") if n in CARDS]
    old_limit = {c.name: smi("power.limit").get(c.c["serial"], ["300"])[0] for c in cards}
    log(f"── 工作室開工：卡 {','.join(f'{c.name}（{c.power}W）' for c in cards)}、最晚做完 {deadline:%H:%M}、硬停 {hard_stop:%H:%M}")
    summary = []
    try:
        for c in cards:
            set_power(c.c["serial"], c.power)
            if c.c.get("max_clock"):
                set_clock(c.c["serial"], c.c["max_clock"])
            c.proc = start_comfy(c.name)
        lock = threading.Lock()
        th = [threading.Thread(target=worker, args=(c, lock, deadline, hard_stop, summary, t_start)) for c in cards]
        [t.start() for t in th]
        [t.join() for t in th]
    except Exception as e:
        log(f"❌ 工作室錯誤：{e}")
        notify(f"⚠️ 電影工作室錯誤：{e}")
    finally:
        for c in cards:
            if c.proc and c.proc.poll() is None:
                c.proc.send_signal(signal.SIGINT)
                try:
                    c.proc.wait(30)
                except Exception:
                    c.proc.kill()
            set_power(c.c["serial"], int(float(old_limit.get(c.name, 300))))
            if c.c.get("max_clock"):
                set_clock(c.c["serial"], None)
        ok = [m for m in summary if m["status"] == "ok"]
        mx = max([m["max"][0] for m in summary] or [0]), max([m["max"][1] for m in summary] or [0])
        left = len(glob.glob(f"{Q}/*.json"))
        msg = (f"🎬 電影工作室夜班結束：完成 {len(ok)}／{len(summary)} 件（剩 {left} 件排隊），"
               f"最高 {mx[0]:.0f}°C／記憶體 {mx[1]:.0f}°C；成品在 {OUT}/{t_start:%Y%m%d}/")
        log(msg)
        notify(msg)


if __name__ == "__main__":
    main()
