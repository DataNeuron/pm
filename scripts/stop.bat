@echo off
cd /d "%~dp0.."
docker stop pm-app && docker rm pm-app
echo App stopped.
