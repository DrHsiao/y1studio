#!/usr/bin/env bash
# 工作室（/home/john/studio）災難復原：在新機器上把影片工作室裝回能用的狀態（2026-11-28）。
#   john 11-28：「素材和模型都是可以再下載的，已上傳的影片也不用留存。如果單就要找一台規模相當的機器在短時間恢復即可」
#   → 備份只有程式＋重建清單（code_studio 包裡的 /home/john/studio/dr/snapshot），這支照清單把其他東西重建／重新下載回來。
#   這支不含任何機密；每晚由 dr_backup.sh 一起放到 Google Drive「災難復原備份」最上層（studio_restore.sh）。說明：同一層的 README_工作室還原說明.md
#
# 前提：已經跑過 dr_restore.sh（code_studio 已放回 /home/john/studio，裡面有 dr/snapshot/manifest.json）。
# 用法（root）：
#   bash studio_restore.sh                 全部：資料夾 → ComfyUI 與外掛 → 小檔 → Python 環境 → 在背景下載模型
#   bash studio_restore.sh --models-only   只下載模型（中斷了、或 HF 登入之後補做；已下載完整的會略過）
#   其他：--skip-apt 套件已裝好｜--skip-venv 不重建 Python 環境｜--skip-models 不下載模型｜--foreground 模型下載不放背景
#         --dry 只印出要做什麼｜--root 目錄 全部裝到另一個根目錄（演練用，例如 --root /tmp/drill）
#         --venv 名稱 只重建這一個 Python 環境｜--model 關鍵字 只下載檔名含這個字的模型、不下載語音模型（演練用）
# ⚠ 不會開任何排程；工作室的排程（夜班、衛教影片、19:30 發文）跟著 dr_restore.sh --enable-all 一起打開。
set -euo pipefail

S=/home/john/studio
R=""; DRY=0; SKIP_APT=0; SKIP_VENV=0; SKIP_MODELS=0; MODELS_ONLY=0; FG=0; ONLY_VENV=""; ONLY_MODEL=""
while [ $# -gt 0 ]; do
  case "$1" in
    --root) R="${2%/}"; shift ;;
    --dry) DRY=1 ;;
    --skip-apt) SKIP_APT=1 ;;
    --skip-venv) SKIP_VENV=1 ;;
    --skip-models) SKIP_MODELS=1 ;;
    --models-only) MODELS_ONLY=1 ;;
    --foreground) FG=1 ;;
    --venv) ONLY_VENV="$2"; shift ;;
    --model) ONLY_MODEL="$2"; shift ;;
    *) echo "不認得的參數：$1" >&2; exit 2 ;;
  esac
  shift
done
[ "$(id -u)" = 0 ] || { echo "✘ 請用 root 執行（sudo bash $0）" >&2; exit 2; }
SNAP="$R$S/dr/snapshot"; MAN="$SNAP/manifest.json"
[ -f "$MAN" ] || { echo "✘ 找不到 $MAN：先跑 dr_restore.sh（code_studio 會放回 /home/john/studio）" >&2; exit 1; }
LOG="$R/root/studio_restore.log"; MLOG="$R/root/studio_restore_models.log"
mkdir -p "$(dirname "$LOG")"
log() { printf '%s %s\n' "$(date '+%F %T')" "$*" | tee -a "$LOG"; }
run() { if [ "$DRY" = 1 ]; then echo "  （試算）$*"; else "$@"; fi; }
J() { python3 -c "import json,sys; m=json.load(open('$MAN')); $1"; }
T0=$(date +%s)

# ── 模型下載（照 manifest；同一個網址只下載一次，其他位置用硬連結或複製）────────────
models() {
  log "⑥ 模型（清單產生於 $(J "print(m['generated_at'])")；共 $(J "print(m['summary']['models'], '個', m['summary']['models_gb'], 'GB')")）"
  local tok=/root/.cache/huggingface/token
  [ -s "$tok" ] || log "  ⚠ 沒有 HF 登入（$tok）：要權限的模型（FLUX.3 klein、LTX-2.5 等）會失敗。先 sudo $S/venv/bin/hf auth login（用 john 的 HF 帳號，權限是綁帳號的），再 bash $0 --models-only"
  # 1) 語音模型（每日衛教影片要用，先下載）：HF 快取＋whisper
  local hfh; hfh="$R$(J "print(m['tts']['hf_home'])")"
  mkdir -p "$hfh"
  [ -n "$ONLY_MODEL" ] || for repo in $(J "print(' '.join(m['tts']['repos']))"); do
    log "  語音模型 $repo"
    [ "$DRY" = 1 ] && continue
    HF_HOME="$hfh" "$R$S/venv_qwentts/bin/python" -c "import sys; from huggingface_hub import snapshot_download; snapshot_download(sys.argv[1])" "$repo" >>"$MLOG" 2>&1 \
      && log "    ✔" || log "    ✘ 失敗（細節 $MLOG）"
  done
  if [ -z "$ONLY_MODEL" ] && J "sys.exit(0 if 'small.pt' in m['tts']['whisper'] else 1)"; then
    # Whisper small（只用來聽配音有沒有念對；網址是 openai-whisper 套件裡寫的）
    run mkdir -p "$hfh/whisper"
    run curl -sSL -C - --retry 5 -o "$hfh/whisper/small.pt" \
      https://openaipublic.azureedge.net/main/whisper/models/9ecf779972d90ba49c06d968637d720dd632c55bbf19d441fb42bf17a411e794/small.pt \
      && log "  ✔ whisper small" || log "  ✘ whisper small"
  fi
  # 2) ComfyUI 模型
  python3 - "$MAN" "$R" "$DRY" "$tok" "$ONLY_MODEL" <<'PY' 2>&1 | tee -a "$LOG"
import json, os, shutil, subprocess, sys, time
man, root, dry, tok, only = sys.argv[1], sys.argv[2], sys.argv[3] == "1", sys.argv[4], sys.argv[5]
ms = [m for m in json.load(open(man))["models"] if not m.get("archived") and only in os.path.basename(m["dest"])]
by = {}
for m in ms:
    by.setdefault(m["url"], []).append(m)
ok = bad = 0
for url, group in by.items():
    first = root + group[0]["dest"]
    size = group[0]["size"]
    name = os.path.basename(first)
    if not url:
        print(f"  ✘ {name}：清單沒有下載網址"); bad += 1; continue
    if not (os.path.exists(first) and os.path.getsize(first) == size):
        print(f"  ↓ {name}（{size / 1e9:.1f} GB）", flush=True)
        if not dry:
            os.makedirs(os.path.dirname(first), exist_ok=True)
            cmd = ["curl", "-sSL", "-f", "-C", "-", "--retry", "8", "--retry-delay", "15", "-A", "studio-restore/1.0", "-o", first + ".part", url]
            if os.path.exists(tok) and url.startswith("https://huggingface.co/"):
                cmd[1:1] = ["-H", "Authorization: Bearer " + open(tok).read().strip()]   # 權杖只送 huggingface.co（轉址到別的網域 curl 不會帶）
            t = time.time()
            for _ in range(3):
                if subprocess.run(cmd).returncode == 0 and os.path.getsize(first + ".part") == size:
                    break
            if os.path.exists(first + ".part") and os.path.getsize(first + ".part") == size:
                os.replace(first + ".part", first)
                print(f"    ✔ {(time.time() - t) / 60:.0f} 分", flush=True)
            else:
                print(f"    ✘ 下載失敗或大小不對（要權限的模型請先 HF 登入，之後 --models-only 會接著下載）", flush=True); bad += 1; continue
    for m in group[1:]:                                           # 同一個檔放在兩個地方（NVMe 和 HDD 各一份）
        d = root + m["dest"]
        if os.path.exists(d) and os.path.getsize(d) == size:
            continue
        print(f"  ⧉ {os.path.basename(d)} → {os.path.dirname(d)}")
        if not dry:
            os.makedirs(os.path.dirname(d), exist_ok=True)
            try:
                os.link(first, d)
            except OSError:
                shutil.copy2(first, d)
    ok += 1
print(f"  模型：完成 {ok}、失敗 {bad}")
PY
  [ "$DRY" = 1 ] || chown -R john:john "$R$S/models_nvme" "$R/mnt/hdd/models/video" "$hfh" 2>/dev/null || true
}

if [ "$MODELS_ONLY" = 1 ]; then models; log "══ 模型這一步結束，花 $(( $(date +%s)-T0 )) 秒 ══"; exit 0; fi

log "══ 工作室還原開始（根目錄 ${R:-/}）══"

# ── ① 系統套件 ──
if [ "$SKIP_APT" = 0 ] && [ -z "$R" ]; then
  log "① 系統套件"
  run apt-get install -y -q python3-venv python3-pip python3-dev git curl build-essential >>"$LOG" 2>&1
fi

# ── ② 資料夾（素材、成品都不備份：建空的就好）──
log "② 資料夾"
for d in mnt/hdd/studio/queue/done mnt/hdd/studio/queue/hold mnt/hdd/studio/output mnt/hdd/studio/input mnt/hdd/studio/logs \
         mnt/hdd/studio/knowledge mnt/hdd/studio/final/knowledge mnt/hdd/studio/web mnt/hdd/studio/stock_video \
         mnt/hdd/studio/series/drama01 mnt/hdd/studio/voice mnt/hdd/models/video mnt/hdd/models/tts/hf_cache; do
  run mkdir -p "$R/$d"
done
run chown -R john:john "$R/mnt/hdd/studio" "$R/mnt/hdd/models"
mountpoint -q /mnt/hdd 2>/dev/null || log "  ⚠ /mnt/hdd 不是另一顆硬碟：模型約 $(J "print(m['summary']['models_gb'])") GB 會放在系統碟，空間要夠"

# ── ③ ComfyUI 與外掛（照備份當時的版本）──
log "③ ComfyUI $(J "print(m['comfyui']['commit'][:7])")"
C="$R$S/ComfyUI"
if [ ! -d "$C/.git" ]; then
  run git clone -q "$(J "print(m['comfyui']['remote'])")" "$C"
fi
run git -C "$C" checkout -q "$(J "print(m['comfyui']['commit'])")"
while IFS=$'\t' read -r name remote commit; do
  [ -d "$C/custom_nodes/$name/.git" ] || run git clone -q "$remote" "$C/custom_nodes/$name"
  run git -C "$C/custom_nodes/$name" checkout -q "$commit"
  log "  ✔ 外掛 $name ${commit:0:7}"
done < <(J "[print(n['name'], n['remote'], n['commit'], sep='\t') for n in m['comfyui']['custom_nodes'] if not n.get('own')]")

# ── ④ 下載不到的小檔（店長仿聲參考錄音、自己寫的外掛、衛教開場片段、發文紀錄）──
log "④ 放回小檔"
python3 - "$MAN" "$SNAP" "$R" "$DRY" <<'PY' | tee -a "$LOG"
import json, os, shutil, sys
man, snap, root, dry = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == "1"
for e in json.load(open(man))["extra"]:
    src, dst = os.path.join(snap, e["from"]), root + e["to"]
    if not os.path.exists(src):
        print(f"  ✘ 備份裡沒有 {e['from']}"); continue
    print(f"  ✔ {e['from']} → {e['to']}")
    if dry:
        continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if e["dir"]:
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)
PY
run chown -R john:john "$R$S/ComfyUI" "$R/mnt/hdd/studio"

# ── ⑤ Python 環境（照 pip freeze；torch 要 CUDA 12.8 版，V100 只能用 torch 2.10）──
if [ "$SKIP_VENV" = 0 ]; then
  log "⑤ Python 環境"
  CU=https://download.pytorch.org/whl/cu128; CPU=https://download.pytorch.org/whl/cpu
  while IFS=$'\t' read -r v freeze; do
    V="$R$S/$v"; F="$SNAP/$freeze"
    log "  $v（$(wc -l <"$F") 個套件）"
    [ "$DRY" = 1 ] && continue
    [ -x "$V/bin/python" ] || python3 -m venv "$V"
    "$V/bin/python" -m pip install -q -U pip >>"$LOG" 2>&1
    # torch 一家要從 PyTorch 的套件庫裝（版本號後面有 +cu128／+cpu）
    TL=$(grep -E '^(torch|torchvision|torchaudio)==' "$F" | tr '\n' ' ' || true)
    if [ -n "$TL" ]; then
      IDX=$CU; grep -q '+cpu' <<<"$TL" && IDX=$CPU
      "$V/bin/python" -m pip install -q $TL --index-url "$IDX" >>"$LOG" 2>&1 || log "    ✘ torch 沒裝成（$TL）"
    fi
    REST="$LOG.$$.req"; grep -v -E '^(torch|torchvision|torchaudio)==|^-e |@ file:' "$F" >"$REST" || true
    if ! "$V/bin/python" -m pip install -q -r "$REST" --extra-index-url "$CU" >>"$LOG" 2>&1; then
      log "    · 一次裝不起來，改一個一個裝"
      while read -r p; do
        "$V/bin/python" -m pip install -q "$p" --extra-index-url "$CU" >>"$LOG" 2>&1 || log "    ✘ $p"
      done <"$REST"
    fi
    rm -f "$REST"
    log "    ✔ $v"
  done < <(J "[print(k, v['freeze'], sep='\t') for k, v in m['venvs'].items() if k == '$ONLY_VENV' or not '$ONLY_VENV']")
  [ "$DRY" = 1 ] || { chown -R john:john "$R$S/venv" "$R$S/venv_qwentts" "$R$S/web/transit_map/.venv" 2>/dev/null || true; }
  [ "$DRY" = 1 ] || [ ! -x "$R$S/venv/bin/python" ] || "$R$S/venv/bin/python" -c "import torch; print('torch', torch.__version__, 'CUDA 可用', torch.cuda.is_available(), '卡數', torch.cuda.device_count())" 2>&1 | tee -a "$LOG" || true
fi

# ── ⑥ 模型（在背景下載，網頁、CRM 不用等）──
if [ "$SKIP_MODELS" = 0 ]; then
  if [ "$FG" = 1 ] || [ "$DRY" = 1 ] || [ -n "$R" ] || ! command -v systemd-run >/dev/null; then
    models
  else
    systemd-run --unit="studio-restore-models-$(date +%s)" -p StandardOutput=append:"$MLOG" -p StandardError=append:"$MLOG" \
      /bin/bash "$(readlink -f "$0")" --models-only >/dev/null
    log "⑥ 模型：在背景下載（約 $(J "print(m['summary']['models_gb'])") GB；進度 tail -f $LOG $MLOG）"
  fi
fi

# ── ⑦ 換了顯卡要改的地方 ──
log "⑦ 檢查顯卡"
OLD="1565019015717 1422019000573 1422019000002"
NOW=$(nvidia-smi --query-gpu=serial --format=csv,noheader 2>/dev/null | tr '\n' ' ' || true)
if [ -z "$NOW" ]; then
  log "  ⚠ 還沒有顯卡驅動（nvidia-smi 不能用）：先裝驅動，工作室和客服 AI 都要顯卡"
elif [ "$(echo $NOW | tr ' ' '\n' | sort | tr '\n' ' ')" != "$(echo $OLD | tr ' ' '\n' | sort | tr '\n' ' ')" ]; then
  log "  ⚠ 顯卡序號和原機不同（原機 5717／573／0002；現在 $NOW）。下列檔案用序號認卡，要改成新卡："
  grep -rlE '1565019015717|1422019000573|1422019000002|\b5717\b' "$R$S"/*.py "$R$S"/*.sh "$R/home/john/y1crm/scripts/gpu" "$R/etc/systemd/system" 2>/dev/null \
    | sed 's/^/      /' | tee -a "$LOG" || true
  log "  ⚠ 水冷守衛 watercool-guard 是控原機主機板風扇的（nct6775 SYS_FAN1）：新機器沒有同樣的水冷就停用它"
fi

log "══ 工作室還原結束，花 $(( $(date +%s)-T0 )) 秒 ══"
cat <<EOF | tee -a "$LOG"

接下來：
  1. 模型下載完再開工作室（進度 tail -f $MLOG）。要權限的模型失敗時：sudo $S/venv/bin/hf auth login，再 sudo bash $0 --models-only。
  2. 試做一支衛教影片（只用 CPU）：sudo -u john $S/venv/bin/python $S/knowledge/make_knowledge_video.py --draft-id <草稿編號>
     （第一次要用 Flash-Next：ollama 模型由 dr_restore.sh 在背景下載）
  3. 連續劇配音、Whisper 檢查用的 docker 映像（選用）：
     docker build -t cosyvoice3:local -f $S/tts/CosyVoice/Dockerfile.local $S/tts/CosyVoice
     docker build -t breezyvoice:fixed -f $S/tts/BreezyVoice/Dockerfile.fix $S/tts/BreezyVoice
  4. 工作室的排程跟著 dr_restore.sh --enable-all 一起打開（舊機確定關掉之後；兩台都開會重複發 FB／YouTube）。
紀錄：$LOG
EOF
