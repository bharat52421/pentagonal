Packaging to a single-file Windows executable

Overview

This repository's app.py is a single-file Flask SPA. To distribute as a single Windows executable (.exe) that runs without pre-installed Python, use PyInstaller on a Windows machine.

Quick steps (Windows PowerShell)

1. Open PowerShell on a Windows 10/11 machine.
2. Clone this repo and cd into it.
3. Create & activate a venv:
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
4. Install dependencies and PyInstaller:
   pip install --upgrade pip
   pip install -r requirements.txt pyinstaller
5. Build the exe (console visible):
   pyinstaller --onefile --name HospitalBilling app.py
   # OR hide console:
   # pyinstaller --onefile --noconsole --name HospitalBilling app.py
6. After build, the executable will be at:
   dist\HospitalBilling.exe

Caveats & notes

- Building a Windows executable on Linux/macOS is not reliable without cross-compilation (Wine or mingw). Perform the build on Windows for best results.
- app.py uses an embedded SQLite file (data.db) created at runtime. When run, the .exe will extract to a temporary folder; data.db will be created next to the running process's working directory. For persistent storage, run the exe from a writable folder or modify the app to use a specific user-writable path.
- If you add external static/template files later, include them with PyInstaller using --add-data "path;destination".
- To create an installer (MSI/EXE installer), use Inno Setup or WiX to wrap the generated exe.

Automated build script

A PowerShell script build_windows.ps1 is included that runs the commands above. Run it in PowerShell on Windows.

Example: build on Windows (summary)

git clone <repo>
cd repo
powershell -ExecutionPolicy Bypass -File build_windows.ps1

If you want, I can try producing a Linux single-file binary here (not a Windows .exe) to test packaging, or prepare an Inno Setup script. Which would you prefer?