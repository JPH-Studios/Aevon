# Aevon Frontend

React/TypeScript situational awareness dashboard for the Aevon multi-sensor fusion platform.

## Setup

```bash
cd frontend
npm install
```

## Run

```bash
npm run dev
```

Or from project root: `./start.sh`

Dashboard: http://localhost:5173

## Structure

```
src/
├── components/
│   ├── AirMap.tsx              # Tactical air situation display
│   ├── OperatorAssistantPanel.tsx  # AI operator summary
│   ├── SelectedObjectPanel.tsx # Track detail view
│   ├── DemoBanner.tsx          # Value proposition for judges
│   ├── TrackList.tsx           # Threat-ranked track list
│   ├── SensorPanel.tsx         # Active sensor status
│   ├── StatsBar.tsx            # Live operational metrics
│   └── Header.tsx              # Status bar + reset control
├── pages/Dashboard.tsx         # Main layout + polling
├── services/api.ts             # API client
├── types/index.ts              # TypeScript interfaces
└── utils/mapCoords.ts          # Map projection helpers
```

## Features

- Live polling every 2s with abort-safe requests
- Tactical map with GCS, range rings, threat-colored tracks
- Operator assistant panel with situational summary
- Demo reset button for hackathon presentations
- Click-to-select tracks across map, list, and assistant

## Stack

- React 19, TypeScript, Tailwind CSS 4, Vite
