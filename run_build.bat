@echo off
echo Starting PyInstaller build for Restaurant POS System...

REM Ensure virtual environment is activated if needed, or use the direct path to pyinstaller
REM D:\python full stock\Backend Practical Evaluation\tkinder-flask\Billing_System\.venv\Scripts\pyinstaller.exe --onefile --noconsole main.py

pyinstaller --onefile --noconsole main.py

echo Build complete! Check the dist/ folder for main.exe.
pause
