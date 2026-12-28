@echo off
cd /d "%~dp0"
py -3 -m venv envstudio && envstudio\Scripts\python.exe -m pip install Pillow imageio-ffmpeg && envstudio\Scripts\python.exe studio.py
pause
