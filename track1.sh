#!/bin/sh
# ./track1.sh check   read one test case, to see that the key works
# ./track1.sh run     read all 16 test cases, then print the results table
# ./track1.sh score   print the results table from the saved readings; needs no key
set -e
cd "$(dirname "$0")"
if [ ! -x .venv-track1/bin/python ]; then
  python3 -m venv .venv-track1
  .venv-track1/bin/pip install -q -r requirements-track1.txt
fi
py=.venv-track1/bin/python
case "$1" in
  check) $py -m scripts.track1_cases run --only 01; $py -m scripts.track1_cases score ;;
  run) $py -m scripts.track1_cases run; $py -m scripts.track1_cases score ;;
  score) $py -m scripts.track1_cases score ;;
  *) sed -n '2,4p' "$0" ;;
esac
