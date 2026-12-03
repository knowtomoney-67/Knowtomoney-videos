#!/bin/bash
# Installs the medieval video pipeline into ~/kv (voice, fonts, python packages, engine scripts).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p ~/kv/fonts ~/kv/voices ~/kv/out
cp "$HERE"/*.py ~/kv/
[ -d "$HERE/../examples" ] && cp "$HERE"/../examples/*.py ~/kv/ 2>/dev/null || true
python3 -c "import piper" 2>/dev/null || pip install --break-system-packages -q piper-tts
python3 -c "import PIL, numpy" 2>/dev/null || pip install --break-system-packages -q pillow numpy
cd ~/kv/voices
for f in en_US-ryan-high.onnx en_US-ryan-high.onnx.json; do
  [ -s "$f" ] || curl -sSL -o "$f" "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/high/$f"
done
cd ~/kv/fonts
[ -s LilitaOne-Regular.ttf ] || curl -sSL -o LilitaOne-Regular.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/lilitaone/LilitaOne-Regular.ttf"
[ -s Fredoka.ttf ] || curl -sSL -o Fredoka.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/fredoka/Fredoka%5Bwdth%2Cwght%5D.ttf"
which ffmpeg >/dev/null || echo "WARNING: ffmpeg missing"
echo "setup ok -> ~/kv"
