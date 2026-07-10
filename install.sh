#!/bin/bash
# Aevon — alles installieren mit einem Befehl

cd "$(dirname "$0")"

echo "📦 Installiere Backend..."
cd backend
python3 -m venv .venv 2>/dev/null || true
source .venv/bin/activate
pip install -r requirements.txt -q
cd ..

echo "📦 Installiere Frontend..."
cd frontend
npm install -q
cd ..

echo ""
echo "✅ Fertig! Starten mit: ./start.sh"
