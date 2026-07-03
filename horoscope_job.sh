#!/bin/bash
# Thin wrapper for cron. Cron runs with a minimal environment, so we call the
# venv's python interpreter directly by full path rather than relying on
# whatever's on the calling shell's PATH.
#
# Adjust the venv path and script args below to match your actual setup —
# these paths reflect where Hermes's install placed its virtualenv in this
# project (see docs/SETUP_GUIDE.md, section 5).

/home/hermes/.hermes/hermes-agent/venv/bin/python3 \
  /home/hermes/horoscope/horoscope.py \
  --birthday 1995-08-21 \
  --to aadiftw@gmail.com
