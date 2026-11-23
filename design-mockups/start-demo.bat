@echo off
REM Starts a small local web server so the admin panel and the app screens share data.
REM Close this window to stop the server.
cd /d "%~dp0"
echo Starting Praana demo at http://localhost:8080 ...
start "" http://localhost:8080/admin.html
start "" http://localhost:8080/home.html
python -m http.server 8080
