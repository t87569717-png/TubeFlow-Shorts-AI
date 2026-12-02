#!/usr/bin/env bash
set -e
sudo apt-get update
sudo apt-get install -y ffmpeg sqlite3
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
