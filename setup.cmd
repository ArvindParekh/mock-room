@echo off
rem Double-click this to set up the Mock Room (or run it again to repair or update the setup).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
