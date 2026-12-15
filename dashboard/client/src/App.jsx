import { useCallback, useEffect, useMemo, useState } from 'react';
import KannurMap from './components/KannurMap.jsx';
import NdmiChart from './components/NdmiChart.jsx';
import { formatDistance, formatNdmi, STRESS_COLORS } from './constants.js';

const POINT_SERIES_KEYS = [
  { key: 'observed', label: 'Observed NDMI', color: '#0f172a', width: 2.2 },
  { key: 'blend', label: 'Blend (Exploratory)', color: '#2563eb', width: 2, dash: '5 3' },
  { key: 'climatology', label: 'Climatology', color: '#64748b', width: 1.6, dash: '2 3' },
];

const DISTRICT_SERIES_KEYS = [
  { key: 'mean_observed', label: 'Mean Observed', color: '#0f172a', width: 2.2 },
  { key: 'mean_blend', label: 'Mean Blend (Exploratory)', color: '#2563eb', width: 2, dash: '5 3' },
  { key: 'mean_climatology', label: 'Mean Climatology', color: '#64748b', width: 1.6, dash: '2 3' },
];

async function fetchJson(url) {
  const res = await fetch(url);
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

export default function App() {
  const [summary, setSummary] = useState([]);
  const [selectedMonth, setSelectedMonth] = useState('2026-11');
  const [layerMode, setLayerMode] = useState('blend');
  const [holdoutFilter, setHoldoutFilter] = useState('all');
  const [lowConfOnly, setLowConfOnly] = useState(false);

  const [points, setPoints] = useState([]);
  const [selectedPoint, setSelectedPoint] = useState(null);
  const [pointSeries, setPointSeries] = useState([]);
  const [clickedCoords, setClickedCoords] = useState(null);
  const [distanceM, setDistanceM] = useState(null);

  const [latInput, setLatInput] = useState('12.0499');
  const [lonInput, setLonInput] = useState('75.3277');

  const [loadingPoints, setLoadingPoints] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    fetchJson('/api/summary')
      .then((data) => {
        setSummary(data.months || []);
        if (data.months?.length) {
          setSelectedMonth(data.months[data.months.length - 1].month);
        }
      })
      .catch((err) => setErrorMsg(err.message));
  }, []);

  useEffect(() => {
    if (!selectedMonth) return;
    if (holdoutFilter === 'none') {
      setPoints([]);
      setLoadingPoints(false);
      return;
    }
    setLoadingPoints(true);
    fetchJson(`/api/points?month=${encodeURIComponent(selectedMonth)}&holdout=${holdoutFilter}`)
      .then((data) => {
        setPoints(data.points || []);
        setErrorMsg('');
      })
      .catch((err) => setErrorMsg(err.message))
      .finally(() => setLoadingPoints(false));
  }, [selectedMonth, holdoutFilter]);

  const handleSelectPoint = useCallback(async (pointId) => {
    try {
      const data = await fetchJson(`/api/point/${pointId}`);
      setSelectedPoint(data.point);
      setPointSeries(data.series || []);
      setClickedCoords(null);
      setDistanceM(null);
      setLatInput(data.point.lat.toFixed(5));
      setLonInput(data.point.lon.toFixed(5));
      setErrorMsg('');
    } catch (err) {
      setErrorMsg(err.message);
    }
  }, []);

  const handleCoordLookup = useCallback(
    async (lat, lon) => {
      try {
        const data = await fetchJson(
          `/api/nearest?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}&month=${encodeURIComponent(selectedMonth)}`,
        );
        setSelectedPoint(data.point);
        setPointSeries(data.series || []);
        setClickedCoords({ lat, lon });
        setDistanceM(data.point.distance_m);
        setLatInput(lat.toFixed(5));
        setLonInput(lon.toFixed(5));
        setErrorMsg('');
      } catch (err) {
        setErrorMsg(err.message);
      }
    },
    [selectedMonth],
  );

  // Select first available point once initial points arrive
  useEffect(() => {
    if (!selectedPoint && points.length > 0) {
      handleSelectPoint(points[0].point_id);
    }
  }, [points, selectedPoint, handleSelectPoint]);

  const displayedPoints = useMemo(
    () => (lowConfOnly ? points.filter((p) => p.low_confidence) : points),
    [points, lowConfOnly],
  );

  const monthSummary = useMemo(
    () => summary.find((m) => m.month === selectedMonth) || null,
    [summary, selectedMonth],
  );

  const selectedMonthRow = useMemo(
    () => pointSeries.find((r) => r.month === selectedMonth) || null,
    [pointSeries, selectedMonth],
  );

  const activePointRow = selectedMonthRow || (pointSeries.length ? pointSeries[pointSeries.length - 1] : null);

  const allMonths = useMemo(() => {
    if (!summary.length) return [];
    const [sy, sm] = summary[0].month.split('-').map(Number);
    const [ey, em] = summary[summary.length - 1].month.split('-').map(Number);
    const out = [];
    for (let y = sy, m = sm; y < ey || (y === ey && m <= em); ) {
      out.push(`${y}-${String(m).padStart(2, '0')}`);
      m += 1;
      if (m > 12) {
        m = 1;
        y += 1;
      }
    }
    return out;
  }, [summary]);

  function onCoordFormSubmit(e) {
    e.preventDefault();
    const lat = Number(latInput);
    const lon = Number(lonInput);
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
      setErrorMsg('Enter valid numeric latitude and longitude.');
      return;
    }
    handleCoordLookup(lat, lon);
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1>Kannur Crop Moisture Stress Explorer</h1>
          <p className="subtitle">
            1,721 WorldCover cropland points · 2024–2026 out-of-sample (2024-07, 2025-08 &amp; 2026-12 omitted) ·{' '}
            <strong>50/50 Blend is exploratory</strong>
          </p>
        </div>

        <form className="coord-form" onSubmit={onCoordFormSubmit}>
          <label>
            Lat
            <input value={latInput} onChange={(e) => setLatInput(e.target.value)} aria-label="Latitude" />
          </label>
          <label>
            Lon
            <input value={lonInput} onChange={(e) => setLonInput(e.target.value)} aria-label="Longitude" />
          </label>
          <button type="submit">Check Coordinates</button>
        </form>
      </header>

      {errorMsg && (
        <div className="banner banner-error">
          <strong>Error:</strong> {errorMsg}
        </div>
      )}

      <section className="controls-bar">
        <label>
          Forecast / Target Month
          <select value={selectedMonth} onChange={(e) => setSelectedMonth(e.target.value)}>
            {summary.map((m) => (
              <option key={m.month} value={m.month}>
                {m.month} ({m.n_points} pts)
              </option>
            ))}
          </select>
        </label>

        <label>
          Map Colour Layer
          <select value={layerMode} onChange={(e) => setLayerMode(e.target.value)}>
            <option value="blend">Blend Forecast (Exploratory)</option>
            <option value="observed">Observed NDMI</option>
          </select>
        </label>

        <label>
          Spatial Split
          <select value={holdoutFilter} onChange={(e) => setHoldoutFilter(e.target.value)}>
            <option value="all">All points (1,721)</option>
            <option value="seen">Seen training area (1,497)</option>
            <option value="unseen">Unseen hold-out blocks (224)</option>
            <option value="none">None (map only)</option>
          </select>
        </label>

        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={lowConfOnly}
            onChange={(e) => setLowConfOnly(e.target.checked)}
          />
          Show low-confidence points only
        </label>

        <span className="status-pill">
          {loadingPoints ? 'Loading points...' : `${displayedPoints.length.toLocaleString()} points shown`}
        </span>
      </section>

      <main className="main-grid">
        <div className="map-card">
          <div className="card-hint">
            Click any cropland dot or <strong>click anywhere on the map</strong> to snap to the nearest sampled cropland point.
          </div>
          <KannurMap
            points={displayedPoints}
            layerMode={layerMode}
            selectedPoint={selectedPoint}
            clickedCoords={clickedCoords}
            onSelectPoint={handleSelectPoint}
            onMapClick={handleCoordLookup}
          />
        </div>

        <aside className="detail-card">
          {!selectedPoint ? (
            <p className="muted">Select a point or click on the map to inspect stress.</p>
          ) : (
            <>
              <div className="detail-header">
                <div>
                  <h2>Cropland Point #{selectedPoint.point_id}</h2>
                  <p className="muted">
                    {selectedPoint.lat.toFixed(5)}, {selectedPoint.lon.toFixed(5)}
                    {distanceM != null && ` · ${formatDistance(distanceM)} from clicked pin`}
                  </p>
                </div>
                {activePointRow && (
                  <span
                    className="stress-badge"
                    style={{ background: STRESS_COLORS[activePointRow.class_pred] || '#475569' }}
                  >
                    {activePointRow.class_pred} Stress
                  </span>
                )}
              </div>

              {distanceM != null && distanceM > 2000 && (
                <div className="banner banner-warn">
                  Clicked coordinates are <strong>{formatDistance(distanceM)}</strong> from the nearest sampled WorldCover cropland point (area may be forest, built-up, or tree crops).
                </div>
              )}

              {!selectedMonthRow && activePointRow && (
                <div className="banner banner-info">
                  No valid Sentinel-2 observation at this point in <strong>{selectedMonth}</strong> (cloud gap). Showing latest valid month: <strong>{activePointRow.month}</strong>.
                </div>
              )}

              {activePointRow && (
                <>
                  {activePointRow.low_confidence && (
                    <div className="banner banner-warn">
                      <strong>Low confidence ({activePointRow.month}):</strong> target month has &lt;50% satellite coverage or |RF &minus; climatology| &gt; 0.15 NDMI.
                    </div>
                  )}

                  <div className="metric-grid">
                    <div className="metric-box">
                      <span>Observed ({activePointRow.month})</span>
                      <strong>{formatNdmi(activePointRow.observed)}</strong>
                      <small>Class: {activePointRow.class_obs || '—'}</small>
                    </div>
                    <div className="metric-box highlight">
                      <span>Blend (Exploratory)</span>
                      <strong>{formatNdmi(activePointRow.blend)}</strong>
                      <small>Class: {activePointRow.class_pred}</small>
                    </div>
                    <div className="metric-box">
                      <span>Random Forest</span>
                      <strong>{formatNdmi(activePointRow.rf_forecast)}</strong>
                      <small>
                        Split: {activePointRow.split === 'other' ? 'forward (2026)' : activePointRow.split}
                      </small>
                    </div>
                    <div className="metric-box">
                      <span>Climatology</span>
                      <strong>{formatNdmi(activePointRow.climatology)}</strong>
                      <small>{activePointRow.spatial_holdout ? 'Unseen hold-out' : 'Seen area'}</small>
                    </div>
                  </div>
                </>
              )}

              <h3>Point NDMI History (2024–2026)</h3>
              <NdmiChart
                rows={pointSeries}
                months={allMonths}
                seriesKeys={POINT_SERIES_KEYS}
                activeMonth={selectedMonth}
                onSelectMonth={setSelectedMonth}
                note="Line breaks = cloud-covered months at this point"
              />
            </>
          )}
        </aside>
      </main>

      <section className="district-card">
        <div className="district-header">
          <div>
            <h2>District Monthly Summary ({selectedMonth})</h2>
            <p className="muted">
              Aggregated from PostgreSQL view <code>district_monthly</code>. Click any point on the trend chart to switch months.
            </p>
          </div>
          {monthSummary && (
            <div className="district-kpis">
              <div><span>Points</span><strong>{monthSummary.n_points}</strong></div>
              <div><span>Mean Obs</span><strong>{formatNdmi(monthSummary.mean_observed)}</strong></div>
              <div><span>Mean Blend*</span><strong>{formatNdmi(monthSummary.mean_blend)}</strong></div>
              <div><span>Low / Mod / High</span><strong>{monthSummary.n_low} / {monthSummary.n_moderate} / {monthSummary.n_high}</strong></div>
              <div><span>Low Conf</span><strong>{monthSummary.low_conf_pct}%</strong></div>
            </div>
          )}
        </div>

        <NdmiChart
          rows={summary}
          months={allMonths}
          seriesKeys={DISTRICT_SERIES_KEYS}
          activeMonth={selectedMonth}
          onSelectMonth={setSelectedMonth}
        />
      </section>
    </div>
  );
}