#!/bin/bash
# Double-click this file to (re)build the postcard list.
cd "$(dirname "$0")" || exit 1
echo "QUADRAT gallery — building postcard list..."
echo
/usr/bin/python3 build-manifest.py
echo
echo "-------------------------------------------------"
echo "Done. You can close this window."
