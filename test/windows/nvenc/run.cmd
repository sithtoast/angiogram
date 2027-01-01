@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
if not exist nvenc.exe (
    echo nvenc.exe isn't here. Please unpack the whole zip file first, and start run.cmd from that folder.
    pause
    exit /b 1
)
> report.txt echo Angiogram's test of NVIDIA's video chips on Windows, made from @MADE@
ver >> report.txt
echo The graphics card, its driver, and how much memory it has: >> report.txt
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader >> report.txt 2>&1
rem Each by itself: if a driver takes the program down, the others are still tried.
for %%k in (cards both h264 hevc av1 "decode h264" "decode hevc" "decode av1") do (
    .\nvenc.exe %%~k
    if not !errorlevel! == 0 >> report.txt echo ^(%%~k ended with !errorlevel!^)
)
rem The same for each film.
for /f %%n in ('.\nvenc.exe numbers') do (
    echo.
    echo Decoding films with card %%n ...
    >> report.txt echo.
    >> report.txt echo Films with card %%n
    for %%f in (films\*.ivf) do call :film %%n "" "%%f"
    for %%f in (films\deep\*.ivf) do call :film %%n deep "%%f"
)
echo.
echo Done. The report is in report.txt. Please read it, and then send it. Thank you^^!
pause
exit /b 0

:film
echo     %~nx3
.\films.exe %1 %~2 "%~3" 2>> report.txt
if not %errorlevel% == 0 >> report.txt echo ^(%~nx3 ended with %errorlevel%^)
exit /b 0
