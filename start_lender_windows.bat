@echo off
cd /d "%~dp0"
set CHECK=-c "import sys; sys.exit(sys.version_info < (3, 11))"
if exist .venv\Scripts\python.exe .venv\Scripts\python.exe %CHECK% && goto run
py -3 %CHECK% 2>nul && py -3 -m venv --clear .venv && goto run
python %CHECK% 2>nul && python -m venv --clear .venv && goto run
echo Python 3.11 or newer was not found. Install it from https://www.python.org/downloads/ and tick "Add Python to PATH".
pause
exit /b 1
:run
.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check -r requirements.txt
.venv\Scripts\python.exe -m streamlit run lender_app.py
pause
