#!/bin/bash
set -eu
app="$HOME/Applications/EDITH.app/Contents/MacOS/EDITH"
test -x "$app" || { echo "Install EDITH.app first."; exit 1; }
if pgrep -x EDITH >/dev/null; then echo "Quit EDITH with Command-Q first."; exit 1; fi
read -rs -p 'OpenAI API key for this session (hidden): ' EDITH_OPENAI_API_KEY
echo
test -n "$EDITH_OPENAI_API_KEY" || exit 1
export EDITH_OPENAI_API_KEY
exec "$app"
