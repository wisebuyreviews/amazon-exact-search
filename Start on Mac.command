#!/bin/bash
# Amazon Exact Search - Mac starter. Double-click this file.
# (First time only: right-click it -> Open -> Open, because it was downloaded from the internet.)
cd "$(dirname "$0")"
PY=""
for p in /Library/Frameworks/Python.framework/Versions/Current/bin/python3 /usr/local/bin/python3 /opt/homebrew/bin/python3 python3; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c "import tkinter" >/dev/null 2>&1; then PY="$p"; break; fi
done
if [ -z "$PY" ]; then
  echo "Python is not installed yet."
  echo "Get it free from https://www.python.org/downloads/ , install it, then double-click this file again."
  open "https://www.python.org/downloads/"
  read -p "Press Return to close."
  exit 1
fi
echo "Amazon Exact Search is running. Keep this window open (you can minimize it)."
"$PY" amazon_exact_search.pyw
