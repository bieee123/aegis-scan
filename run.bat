@echo off
rem AegisScan dev runner wrapper around run.ps1.
rem Usage: run.bat [command]  (see run.ps1 help for the command list)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
