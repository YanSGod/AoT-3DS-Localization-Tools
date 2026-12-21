@echo off
python -B "%~dp0launcher.py" %*
if errorlevel 1 pause
