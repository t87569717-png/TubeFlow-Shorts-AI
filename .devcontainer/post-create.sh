#!/usr/bin/env bash
set -e
sudo apt-get update
sudo apt-get install -y ffmpeg sqlite3
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

mkdir -p data/models/piper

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

AEGIS_MODEL=data/models/piper/ur_PK-aegis_female-medium.onnx
if [[ ! -f "$AEGIS_MODEL" ]]; then
  curl -fL 'https://huggingface.co/mahwizzzz/piper-voice-ur-aegis-female/resolve/main/ur_PK-aegis_female-medium.onnx' -o "$AEGIS_MODEL"
  curl -fL 'https://huggingface.co/mahwizzzz/piper-voice-ur-aegis-female/resolve/main/ur_PK-aegis_female-medium.onnx.json' -o "$AEGIS_MODEL.json"
  curl -fL 'https://huggingface.co/mahwizzzz/piper-voice-ur-aegis-female/resolve/main/LICENSE' -o data/models/piper/LICENSE
  curl -fL 'https://huggingface.co/mahwizzzz/piper-voice-ur-aegis-female/resolve/main/MODEL_CARD' -o data/models/piper/MODEL_CARD
fi
