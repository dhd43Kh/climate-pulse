@echo off
cd /d "%~dp0"
echo Zapuskayu ClimatePulse...
python -m streamlit run app.py
pause

