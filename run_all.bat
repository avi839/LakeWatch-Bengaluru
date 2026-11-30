@echo off
REM One command for the whole real-data pipeline on Windows. Usage: run_all.bat
python -m lakewatch doctor || exit /b 1
python -m lakewatch download || exit /b 1
python -m lakewatch all || exit /b 1
echo Done. Figures: outputs\figures   Data products: data\processed   Start the API with: python -m lakewatch serve
