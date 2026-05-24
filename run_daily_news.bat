@echo off
REM 每日新闻速览 — 自动运行脚本
cd /d D:\OpenClaw\Mimo\news
python main.py >> D:\OpenClaw\Mimo\news\logs\cron.log 2>&1
