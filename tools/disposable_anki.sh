#!/usr/bin/env bash
# Start a throwaway, headless Anki desktop profile with AnkiConnect for testing
# scripts/live_import.py. Never touches a personal profile: everything lives in $BASE.
# Usage: ADDON_ZIP=ankiconnect.zip tools/disposable_anki.sh /tmp/some-empty-dir [path/to/anki-venv-python]
# ADDON_ZIP is the AnkiConnect add-on (2055492159) downloaded from AnkiWeb; the Python must have aqt installed.
set -euo pipefail
BASE=${1:?base folder}
PY=${2:-python}
ADDON_ZIP=${ADDON_ZIP:-/tmp/es-ankiconnect/ankiconnect.zip}
mkdir -p "$BASE/addons21/2055492159"
if [ ! -f "$BASE/addons21/2055492159/__init__.py" ]; then
  unzip -q -o "$ADDON_ZIP" -d "$BASE/addons21/2055492159"
fi
if [ ! -f "$BASE/prefs21.db" ]; then
  QT_QPA_PLATFORM=offscreen "$PY" - "$BASE" <<'EOF'
import sys
from pathlib import Path
from aqt.qt import QApplication
from aqt.profiles import ProfileManager
app = QApplication(sys.argv[:1])
pm = ProfileManager(Path(sys.argv[1]))
pm.setupMeta()
pm.setLang('en_US')
pm.create('Test')
EOF
fi
QT_QPA_PLATFORM=offscreen QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox" nohup "$PY" -c \
  "import sys, aqt; sys.argv=['anki','-b','$BASE','-p','Test']; aqt.run()" > "$BASE/anki.log" 2>&1 < /dev/null &
echo $! > "$BASE/anki.pid"
for _ in $(seq 1 60); do
  if curl -s -m 3 http://127.0.0.1:8765 -d '{"action":"version","version":6}' | grep -q '"result": 6'; then
    break
  fi
  sleep 2
done
ac() { curl -s -m 60 http://127.0.0.1:8765 -d "$1"; }
ac '{"action":"createDeck","version":6,"params":{"deck":"Existing Japanese"}}' > /dev/null
ac '{"action":"addNotes","version":6,"params":{"notes":[
  {"deckName":"Existing Japanese","modelName":"Basic","fields":{"Front":"猫","Back":"cat"}},
  {"deckName":"Existing Japanese","modelName":"Basic","fields":{"Front":"犬","Back":"dog"}},
  {"deckName":"Existing Japanese","modelName":"Basic","fields":{"Front":"水","Back":"water"}}]}}' > /dev/null
CARD=$(ac '{"action":"findCards","version":6,"params":{"query":"deck:\"Existing Japanese\""}}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"][0])')
ac "{\"action\":\"answerCards\",\"version\":6,\"params\":{\"answers\":[{\"cardId\":$CARD,\"ease\":3}]}}" > /dev/null
echo "disposable Anki ready (pid $(cat "$BASE/anki.pid")); reviewed card $CARD in 'Existing Japanese'"
