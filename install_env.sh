#!/bin/bash
# 工作室環境：torch 釘 2.10.0+cu128（2.11 起不支援 V100 sm_70），ComfyUI 與外掛的套件都用 constraints 鎖住 torch
set -e
cd /home/john/studio
P=./venv/bin/pip
$P install -q torch==2.10.0+cu128 torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
$P install -q -c constraints.txt --extra-index-url https://download.pytorch.org/whl/cu128 -r ComfyUI/requirements.txt
$P install -q -c constraints.txt --extra-index-url https://download.pytorch.org/whl/cu128 gguf "imageio[ffmpeg]" opencv-python-headless
for n in ComfyUI-GGUF ComfyUI-VideoHelperSuite ComfyUI-Frame-Interpolation; do
  [ -f ComfyUI/custom_nodes/$n/requirements.txt ] && $P install -q -c constraints.txt --extra-index-url https://download.pytorch.org/whl/cu128 -r ComfyUI/custom_nodes/$n/requirements.txt || true
done
./venv/bin/python -c "import torch;print('torch',torch.__version__,'cuda',torch.version.cuda,'可用',torch.cuda.is_available(),'卡數',torch.cuda.device_count(),'sm',[torch.cuda.get_device_capability(i) for i in range(torch.cuda.device_count())])"
echo "環境安裝完成 $(date +%T)"
