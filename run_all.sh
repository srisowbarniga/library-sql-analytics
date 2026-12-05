#!/usr/bin/env bash
set -e
python3 scripts/01_generate_data.py
python3 scripts/02_build_db.py > /dev/null
python3 scripts/03_analyze.py  > /dev/null
python3 scripts/04_indexing.py > /dev/null
python3 scripts/05_crud_demo.py > /dev/null
echo "Done. See charts/, docs/, output/ and library.db"
