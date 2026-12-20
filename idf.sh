#!/bin/bash
set -e
export IDF_TOOLS_PATH="${IDF_TOOLS_PATH:-$HOME/esp/tools}"
source "${IDF_PATH:-$HOME/esp/esp-idf}/export.sh" >/dev/null
exec idf.py -DIDF_TARGET=esp32c6 "$@"
