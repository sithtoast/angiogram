@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
if not exist nvenc.exe (
    echo nvenc.exe isn't here. Please unpack the whole zip file first, and start run.cmd from that folder.
    pause
    exit /b 1
)
> report.txt echo Angiogram's test of NVIDIA's encoder on Windows, made from @MADE@
ver >> report.txt
echo The graphics card, its driver, and how much memory it has: >> report.txt
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader >> report.txt 2>&1
rem Each kind of video by itself: if a driver takes the program down, the others are still tried.
for %%k in (cards versions h264 hevc av1) do (
    .\nvenc.exe %%k
    if not !errorlevel! == 0 >> report.txt echo ^(%%k ended with !errorlevel!^)
)
echo.
echo Done. The report is in report.txt. Please read it, and then send it. Thank you^^!
pause
