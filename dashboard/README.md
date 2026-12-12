# Kannur Crop Moisture Stress Dashboard

Lightweight Node + React dashboard reading the frozen Stage 11 tables from PostgreSQL (`kannur`).

## 1. Configure Postgres credentials

Copy `dashboard/server/.env.example` to `dashboard/server/.env` and set your PostgreSQL password (`PGPASSWORD`).

## 2. Start the Node API (`http://localhost:4000`)

```powershell
cd dashboard/server
npm install
npm start
```

## 3. Start the React UI (`http://localhost:5173`)

In a second terminal:

```powershell
cd dashboard/client
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Click any cropland point—or click anywhere on the map / enter `lat, lon` coordinates—to inspect observed NDMI, the exploratory 50/50 blend, climatology, and `low_confidence` flags.
