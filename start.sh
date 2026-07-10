#!/bin/bash
# Aevon — alles mit einem Befehl starten

cd "$(dirname "$0")"

echo "🚀 Starte Aevon..."

# Alte Instanzen stoppen (falls noch vom letzten Mal offen)
lsof -ti:8000 -ti:5173 -ti:5174 2>/dev/null | xargs kill -9 2>/dev/null

# Backend starten (im Hintergrund)
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
cd ..

# Frontend starten (im Hintergrund)
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Aevon läuft!"
echo "   Dashboard:  http://localhost:5173"
echo "   API:        http://localhost:8000/docs"
echo ""
echo "   Zum Beenden: Ctrl+C"

# Beide Prozesse beenden wenn du Ctrl+C drückst
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
