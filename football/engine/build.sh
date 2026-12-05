#!/bin/bash
# usage: build.sh NAME  (script in ~/kv/scripts/NAME.json, timing already generated)
set -e
cd /home/claude/knowtomoney-videos/football/engine
python3 audio.py $1 ""
FF_NAME=$1 python3 render.py ff $1 > /dev/null
ls -la ~/kv/out/$1/final.mp4
