@echo off
setlocal DisableDelayedExpansion
ver | "%SystemRoot%\System32\find.exe" "6.1." >nul
if not errorlevel 1 goto legacy
chcp 65001 >nul
title 修改指针大小
echo 请选择当前宠物指针的大小，再按对应数字：
goto choices
:legacy
echo Select a size for the current pet pointer:
:choices
echo   1. 32 px
echo   2. 48 px
echo   3. 64 px
echo   4. 96 px
echo   5. 128 px
echo   0. Cancel
choice /c 123450 /n /m "1-5 / 0: "
if errorlevel 7 exit /b 1
if errorlevel 6 exit /b 0
if not errorlevel 1 exit /b 1
if errorlevel 5 goto resize_128
if errorlevel 4 goto resize_96
if errorlevel 3 goto resize_64
if errorlevel 2 goto resize_48
if errorlevel 1 goto resize_32
:resize_32
call "%~dp0theme\resize-32.cmd"
exit /b %errorlevel%
:resize_48
call "%~dp0theme\resize-48.cmd"
exit /b %errorlevel%
:resize_64
call "%~dp0theme\resize-64.cmd"
exit /b %errorlevel%
:resize_96
call "%~dp0theme\resize-96.cmd"
exit /b %errorlevel%
:resize_128
call "%~dp0theme\resize-128.cmd"
exit /b %errorlevel%
