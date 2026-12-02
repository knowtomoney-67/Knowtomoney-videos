#!/usr/bin/env bash
# Einmal pro neuer Sitzung: Werkzeuge + Thorsten-Stimme installieren
set -e
python3 -c "import bpy" 2>/dev/null || pip install -q --break-system-packages bpy
python3 -c "import piper" 2>/dev/null || pip install -q --break-system-packages piper-tts
mkdir -p ~/voices && cd ~/voices
B=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/high
for f in de_DE-thorsten-high.onnx de_DE-thorsten-high.onnx.json; do
  [ -s "$f" ] || curl -sSL -o "$f" "$B/$f?download=true"
done
echo "setup ok"
