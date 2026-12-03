#!/usr/bin/env bash
# Einmal pro neuer Sitzung: Werkzeuge + Thorsten-Stimme installieren
set -e
python3 -c "import piper" 2>/dev/null || pip install -q --break-system-packages piper-tts
mkdir -p ~/voices && cd ~/voices
B=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/high
for f in de_DE-thorsten-high.onnx de_DE-thorsten-high.onnx.json; do
  [ -s "$f" ] || curl -sSL -o "$f" "$B/$f?download=true"
done
mkdir -p ~/kv/fonts && cd ~/kv/fonts
[ -s LilitaOne-Regular.ttf ] || curl -sSL -o LilitaOne-Regular.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/lilitaone/LilitaOne-Regular.ttf"
[ -s Fredoka.ttf ] || curl -sSL -o Fredoka.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/fredoka/Fredoka%5Bwdth%2Cwght%5D.ttf"
echo "setup ok"
