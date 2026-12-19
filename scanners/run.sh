#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
if [ -e ./scans ] || [ -e ./.venv ]; then
    echo "Use a fresh extraction of the archive before starting a new run." >&2
    exit 1
fi
sha256sum -c --quiet evidence/seeded-inputs.sha256
sha256sum -c --quiet evidence/real-inputs.sha256
sudo dnf install -y python3.11 python3.11-pip docker
sudo systemctl start docker
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r evidence/freeze.txt
sudo docker pull checkmarx/kics@sha256:3a4b37f6dc3e76b0169130e670f439f6d58e3a297734ff9ce1ceac5430634120
python scan_ec2.py seeded
python scan_ec2.py real
python src/run_scanners.py --parse-only
python src/score_seeded.py
python recheck_run.py
