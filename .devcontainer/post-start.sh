#!/usr/bin/env bash
set -e

if ! curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  nohup ollama serve >/tmp/tubeflow-ollama.log 2>&1 &
fi
