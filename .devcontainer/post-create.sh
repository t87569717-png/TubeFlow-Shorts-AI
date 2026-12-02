#!/usr/bin/env bash
set -e
sudo apt-get update
sudo apt-get install -y ffmpeg sqlite3
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sh
fi

nohup ollama serve >/tmp/tubeflow-ollama.log 2>&1 &
for i in {1..20}; do
  if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

if ! ollama list 2>/dev/null | grep -q 'qwen2.5:1.5b-instruct'; then
  ollama pull qwen2.5:1.5b-instruct
fi
