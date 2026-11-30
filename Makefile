# Convenience targets (Linux / macOS / WSL). On Windows use run_all.bat or the lakewatch commands directly.
PY ?= python
all: download prepare aggregate trends sensitivity export figures verify
doctor:        ; $(PY) -m lakewatch doctor
download:      ; $(PY) -m lakewatch download
prepare:       ; $(PY) -m lakewatch prepare
aggregate:     ; $(PY) -m lakewatch aggregate
trends:        ; $(PY) -m lakewatch trends
sensitivity:   ; $(PY) -m lakewatch sensitivity
export:        ; $(PY) -m lakewatch export
figures:       ; $(PY) -m lakewatch figures
verify:        ; $(PY) -m lakewatch verify-golden
serve:         ; $(PY) -m lakewatch serve
demo:          ; $(PY) -m lakewatch demo
test:          ; $(PY) -m pytest
