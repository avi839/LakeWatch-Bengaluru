#!/usr/bin/env bash
# One command for the whole real-data pipeline. Usage: ./run_all.sh
set -e
python -m lakewatch doctor
python -m lakewatch download
python -m lakewatch all
echo "Done. Figures: outputs/figures   Data products: data/processed   Start the API with: python -m lakewatch serve"
