# 影片工作室災難復原：使用方式

> 這份說明不含任何機密，每晚由 `dr_backup.sh` 未加密放在 Google Drive「災難復原備份」最上層（檔名 `README_工作室還原說明.md`），和 `studio_restore.sh` 放在一起。
> 整台主機的還原（台股平台、CRM、官網、資料庫、帳密）看同一層的 `README_還原說明.md`，**先做那一份，再做這一份**。

## 一、原則（2026-11-28 john 定的）

> 「素材和模型都是可以再下載的，已上傳的影片也不用留存。如果單就要找一台規模相當的機器在短時間恢復即可。」

所以工作室只備份**程式和重建清單**，其他東西都照清單重新下載或重建。

| 東西 | 備份嗎 | 換機器時 |
|---|---|---|
| 程式（夜班、衛教影片、連續劇工具、官網圖、19:30 發文）、設定、腳本、分鏡與台詞 | ✔ 每天（`code_studio`，約 220 MB，已加密） | `dr_restore.sh` 會放回 `/home/john/studio` |
| 重建清單 `dr/snapshot/manifest.json` | ✔ 每天（跟程式同一包） | `studio_restore.sh` 照它重建 |
| 下載不到的小檔：店長仿聲的參考錄音、自己寫的 ComfyUI 外掛 `studio_thermal`、衛教影片開場片段 `stock_video/own`、自動發文紀錄 `posted_fb.json` | ✔ 每天（放在 `dr/snapshot/extra/`） | `studio_restore.sh` 放回原位 |
| 衛教影片的店長畫面、門市照、商品照（`knowledge/assets`）、原創模特兒 m01 定裝照（`models/m01`） | ✔ 每天（在程式資料夾裡） | 跟程式一起回來 |
| Python 環境（4 個） | ✘ | 照 `pip freeze` 重建（torch 2.10.0+cu128：V100 只能用這版） |
| ComfyUI 本體與 3 個外掛 | ✘ | 照清單裡的 git 版本取回 |
| 模型：ComfyUI 44 個約 400 GB、語音模型 7 個、Whisper small | ✘ | 照清單重新下載（網址 11-28 全部驗過） |
| `/mnt/hdd/studio` 的素材、劇照、成品、已發的影片 | ✘ | 不留（建空資料夾） |
| H3 模型（已封存在 `/mnt/hdd/archive/h3_20261124`） | ✘ | 不用了，不下載 |

## 二、換機器還原（接在整台還原後面）

前提：已經照 `README_還原說明.md` 跑完 `dr_restore.sh`（`/home/john/studio` 已經回來），新機器有 NVIDIA 顯卡和驅動（`nvidia-smi` 看得到卡）。

1. **登入 Hugging Face**（有 9 個模型要先在 HF 網站同意授權：FLUX.3 klein、FLUX.2 klein 4B、LTX-2.5 一系列；權限綁在 john 的 HF 帳號，換機器只要重新登入）：
   ```
   sudo /home/john/studio/venv/bin/hf auth login
   ```
   Python 環境還沒重建時這個指令還不能用：先做第 2 步，模型下載失敗的部分登入後再補（第 3 步）。
2. **執行工作室還原**：
   ```
   sudo bash /home/john/studio/dr/studio_restore.sh
   ```
   依序做：系統套件 → 建資料夾（`/mnt/hdd/studio`、`/mnt/hdd/models`）→ 取回 ComfyUI 與外掛（備份當時的版本）→ 放回下載不到的小檔 → 重建 4 個 Python 環境 → **在背景**下載模型（先下載語音模型，每日衛教影片要用）→ 檢查顯卡。
   進度：`tail -f /root/studio_restore.log /root/studio_restore_models.log`
3. 模型下載中斷，或 HF 登入之後補下載：`sudo bash /home/john/studio/dr/studio_restore.sh --models-only`（已下載完整的會略過；同一個檔放兩個地方的只下載一次）。
4. **換了顯卡**（序號不是原機的 5717／573／0002）：還原程式最後會列出用序號認卡的檔案，要改成新卡；水冷守衛 `watercool-guard` 控的是原機主機板的風扇接頭（nct6775 SYS_FAN1），新機器沒有同樣的水冷就停用。
5. **試做一支衛教影片**（只用 CPU；要先等 ollama 的 Flash-Next 下載好）：
   ```
   sudo -u john /home/john/studio/venv/bin/python /home/john/studio/knowledge/make_knowledge_video.py --draft-id <草稿編號>
   ```
6. 工作室的排程（夜班、10:30 衛教影片、19:30 發粉專＋YouTube）跟著 `dr_restore.sh --enable-all` 一起打開。**舊機器確定關掉之後才開**：兩台都開會重複發 FB、YouTube。
7. 選用：連續劇配音、Whisper 聽寫檢查用的 docker 映像
   ```
   docker build -t cosyvoice3:local -f /home/john/studio/tts/CosyVoice/Dockerfile.local /home/john/studio/tts/CosyVoice
   docker build -t breezyvoice:fixed -f /home/john/studio/tts/BreezyVoice/Dockerfile.fix /home/john/studio/tts/BreezyVoice
   ```

**要多久**（規模相當的機器）：程式和環境約 30 分鐘；模型約 400 GB，用 11-19 實測的 HF 速度（每秒約 120 MB）約 1～1.5 小時，在背景跑。

其他參數：`--skip-apt`、`--skip-venv`、`--skip-models`、`--foreground`（模型不放背景）、`--dry`（只印出要做什麼）、`--root 目錄`（裝到另一個根目錄做演練）、`--venv 名稱`、`--model 關鍵字`（只做一部分，演練用）。

## 三、解密

備份檔都是 `.gpg`（AES-256 對稱加密），只要一組密碼。密碼存在原機 `/root/.config/twbackup/passphrase`（只有 root 讀得到），**john 另外保管一份**（密碼管理器或紙本）；原機壞了就只剩那一份。

- 整台還原：`sudo bash dr_restore.sh <下載的資料夾>`，畫面會問密碼（或 `--pass-file 密碼檔`）。
- 只想拿出工作室的程式看看：
  ```
  gpg -d code_studio.tar.zst.gpg | zstd -d | tar -tvf -                # 列出內容（會問密碼）
  gpg -d code_studio.tar.zst.gpg | zstd -d | tar -C /tmp/取出 -xvf -    # 解到別的資料夾
  ```
- Windows：裝 Gpg4win 和 zstd，指令一樣。

## 四、主機上的檔案

| 東西 | 位置 |
|---|---|
| 重建清單產生程式（每晚備份前自動跑） | `/home/john/studio/dr/make_manifest.py`（`--check-urls` 逐一確認模型網址還有效） |
| 重建清單 | `/home/john/studio/dr/snapshot/`（`manifest.json`、`pip/`、`extra/`） |
| 還原程式 | `/home/john/studio/dr/studio_restore.sh` |
| 打包與上傳 | `/home/john/TWIII/dr/dr_backup.sh` 的 `code_studio`（排程 `openclaw-dr-backup.timer`，每天 23:30） |

新增模型時：下載腳本裡有 Hugging Face 網址的會自動抓到；沒有的，在 `make_manifest.py` 的 `KNOWN` 補上網址，再跑 `python3 make_manifest.py --check-urls` 確認。

## 五、演練紀錄

- **2026-11-28 局部演練**（同一台主機、裝到另一個根目錄）：照每晚的方式打包並加密 `code_studio`（220 MB）→ 解密解包 → `studio_restore.sh --root`：ComfyUI 與 3 個外掛取回指定版本、4 個小檔放回、重建一個 Python 環境（套件版本和原機完全相同）、下載一個模型（和原機的檔案逐位元相同），共 44 秒。完整重建 4 個環境與 400 GB 模型要在新機器上演練。
