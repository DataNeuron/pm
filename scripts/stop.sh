#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
docker stop pm-app && docker rm pm-app
echo "App stopped."
