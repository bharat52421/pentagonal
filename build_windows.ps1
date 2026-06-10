# PowerShell script to build a single-file Windows executable using PyInstaller
# Run this on a Windows machine with Python installed.

# 1) Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2) Install dependencies
pip install --upgrade pip
pip install -r requirements.txt pyinstaller

# 3) Build single-file executable
# Use --noconsole to hide the console window (optional)
pyinstaller --onefile --name HospitalBilling app.py

# 4) Result: .\dist\HospitalBilling.exe
Write-Output "Build finished. Find .\dist\HospitalBilling.exe"

# Notes:
# - If your app uses additional data files, include them with --add-data "path;dest" (Windows path separator is ';').
# - To create an installer, use Inno Setup or WiX to wrap the exe.
