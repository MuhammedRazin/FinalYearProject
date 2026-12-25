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

function formatDelta(val) {
  if (val == null || Number.isNaN(val)) return '—';
  const sign = val > 0 ? '+' : '';
  return `${sign}${val.toFixed(4)}`;
}

const MONTH_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function formatMonthShort(ym) {
  if (!ym) return '';
  const m = Number(ym.split('-')[1]);
  return MONTH_SHORT[m - 1] || ym;
}

export default function App() {
  const [summary, setSummary] = useState([]);
  const [missingMonths, setMissingMonths] = useState([]);
  // 'current' (2026-12 satellite detection) | 'forecast' (2027-01 ML+Blend forecast) | 'history'
  const [viewMode, setViewMode] = useState('forecast');
  const [selectedMonth, setSelectedMonth] = useState('2027-01');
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

  const currentObservedMonth = useMemo(() => {
    const withObs = summary.filter((m) => m.mean_observed != null);
    return withObs.length ? withObs[withObs.length - 1].month : '2026-12';
  }, [summary]);

  const futureForecastMonth = useMemo(() => {
    const future = summary.find((m) => m.mean_observed == null);
    if (future) return future.month;
    return summary.length ? summary[summary.length - 1].month : '2027-01';
  }, [summary]);

  const totalPoints = useMemo(() => {
    if (!summary.length) return 1721;
    return Math.max(...summary.map((m) => m.n_points || 0), 0);
  }, [summary]);

  const summarySpan = useMemo(() => {
    if (!summary.length) return '2024–2027';
    return `${summary[0].month.slice(0, 4)}–${summary[summary.length - 1].month.slice(0, 4)}`;
  }, [summary]);

  const observedSpan = useMemo(() => {
    const firstYear = summary[0]?.month.slice(0, 4) || '2024';
    const lastYear = currentObservedMonth.slice(0, 4);
    return `${firstYear}–${lastYear}`;
  }, [summary, currentObservedMonth]);

  useEffect(() => {
    fetchJson('/api/summary')
      .then((data) => {
        const months = data.months || [];
        setSummary(months);
        setMissingMonths(data.missingMonths || []);
        if (months.length) {
          const future = months.find((m) => m.mean_observed == null);
          if (future) {
            setViewMode('forecast');
            setSelectedMonth(future.month);
            setLayerMode('blend');
          } else {
            setViewMode('current');
            setSelectedMonth(months[months.length - 1].month);
            setLayerMode('observed');
          }
        }
      })
      .catch((err) => setErrorMsg(err.message));
  }, []);

  const switchMode = useCallback(
    (mode) => {
      setViewMode(mode);
      if (mode === 'current') {
        setSelectedMonth(currentObservedMonth);
        setLayerMode('observed');
      } else if (mode === 'forecast') {
        setSelectedMonth(futureForecastMonth);
        setLayerMode('blend');
      } else if (mode === 'history' && selectedMonth === futureForecastMonth) {
        setSelectedMonth(currentObservedMonth);
      }
    },
    [currentObservedMonth, futureForecastMonth, selectedMonth],
  );

  const handleChartMonthSelect = useCallback(
    (m) => {
      setSelectedMonth(m);
      if (m === futureForecastMonth) {
        setViewMode('forecast');
        setLayerMode('blend');
      } else if (m === currentObservedMonth) {
        setViewMode('current');
        setLayerMode('observed');
      } else {
        setViewMode('history');
      }
    },
    [currentObservedMonth, futureForecastMonth],
  );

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

  const currentMonthSummary = useMemo(
    () => summary.find((m) => m.month === currentObservedMonth) || null,
    [summary, currentObservedMonth],
  );

  const selectedMonthRow = useMemo(
    () => pointSeries.find((r) => r.month === selectedMonth) || null,
    [pointSeries, selectedMonth],
  );

  const currentObsPointRow = useMemo(
    () => pointSeries.find((r) => r.month === currentObservedMonth) || null,
    [pointSeries, currentObservedMonth],
  );

  const futurePredPointRow = useMemo(
    () => pointSeries.find((r) => r.month === futureForecastMonth) || null,
    [pointSeries, futureForecastMonth],
  );

  const latestObservedRow = useMemo(() => {
    for (let i = pointSeries.length - 1; i >= 0; i -= 1) {
      if (pointSeries[i].observed != null) return pointSeries[i];
    }
    return null;
  }, [pointSeries]);

  const activePointRow =
    selectedMonthRow ||
    (viewMode === 'current'
      ? latestObservedRow
      : pointSeries.length
        ? pointSeries[pointSeries.length - 1]
        : null);

  const pointDeltaNdmi = useMemo(() => {
    if (
      currentObsPointRow?.observed == null ||
      futurePredPointRow?.blend == null
    ) {
      return null;
    }
    return futurePredPointRow.blend - currentObsPointRow.observed;
  }, [currentObsPointRow, futurePredPointRow]);

  const districtDeltaNdmi = useMemo(() => {
    if (
      currentMonthSummary?.mean_observed == null ||
      monthSummary?.mean_blend == null ||
      selectedMonth !== futureForecastMonth
    ) {
      return null;
    }
    return monthSummary.mean_blend - currentMonthSummary.mean_observed;
  }, [currentMonthSummary, monthSummary, selectedMonth, futureForecastMonth]);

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

  const isCurrentMode = viewMode === 'current';
  const isForecastMode = viewMode === 'forecast';

  const activeBadgeClass = isCurrentMode
    ? activePointRow?.class_obs
    : activePointRow?.class_pred;

  const activeBadgePrefix = isCurrentMode ? 'Detected' : isForecastMode ? 'Predicted' : 'Forecast';

  const tabStyle = (active, accent) => ({
    padding: '8px 14px',
    borderRadius: '8px',
    border: active ? `2px solid ${accent}` : '1px solid #cbd5e1',
    background: active ? accent : '#ffffff',
    color: active ? '#ffffff' : '#1e293b',
    fontWeight: 600,
    fontSize: '0.88rem',
    cursor: 'pointer',
  });

  return (
    <div className="app-shell">
      {/* Card 1: Title & System Summary */}
      <div className="topbar" style={{ marginBottom: 0 }}>
        <div>
          <h1>Kannur Crop Moisture Stress Explorer</h1>
          <p className="subtitle">
            {totalPoints.toLocaleString()} WorldCover cropland points · Current detection ({currentObservedMonth}) vs. 1-month forecast ({futureForecastMonth}) ·{' '}
            <strong>50/50 Blend is exploratory</strong>
          </p>
        </div>
      </div>

      {/* Card 2: Dedicated Coordinate Lookup */}
      <div
        className="topbar"
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '16px',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <strong style={{ fontSize: '0.95rem', color: '#0f172a' }}>
              Location Coordinate Lookup
            </strong>
            <span className="muted" style={{ fontSize: '0.82rem' }}>
              — Enter coordinates or click anywhere on the map to snap to the nearest cropland point
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <span className="muted" style={{ fontSize: '0.78rem' }}>Quick jump:</span>
            {[
              { name: 'Taliparamba', lat: 12.04989, lon: 75.32770 },
              { name: 'Payyanur', lat: 12.10450, lon: 75.20550 },
              { name: 'Mattannur', lat: 11.93060, lon: 75.56890 },
              { name: 'Iritty', lat: 11.98180, lon: 75.67520 },
            ].map((loc) => (
              <button
                key={loc.name}
                type="button"
                onClick={() => handleCoordLookup(loc.lat, loc.lon)}
                style={{
                  padding: '3px 9px',
                  fontSize: '0.76rem',
                  borderRadius: '999px',
                  border: '1px solid #cbd5e1',
                  background: '#f8fafc',
                  color: '#334155',
                  cursor: 'pointer',
                }}
              >
                {loc.name}
              </button>
            ))}
          </div>
        </div>

        <form className="coord-form" onSubmit={onCoordFormSubmit} style={{ marginLeft: 'auto' }}>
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
      </div>

      {errorMsg && (
        <div className="banner banner-error">
          <strong>Error:</strong> {errorMsg}
        </div>
      )}

      {/* Operational Mode Switcher: separates Current Detection from Future Prediction */}
      <section
        className="controls-bar"
        style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}
      >
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <button
            type="button"
            style={tabStyle(isCurrentMode, '#0f766e')}
            onClick={() => switchMode('current')}
          >
            1. Current Stress Detection ({currentObservedMonth})
          </button>
          <button
            type="button"
            style={tabStyle(isForecastMode, '#1d4ed8')}
            onClick={() => switchMode('forecast')}
          >
            2. Future Stress Prediction ({futureForecastMonth})
          </button>
          <button
            type="button"
            style={tabStyle(viewMode === 'history', '#475569')}
            onClick={() => switchMode('history')}
          >
            3. Historical Evaluation ({observedSpan})
          </button>
        </div>

        <span className="status-pill">
          {isCurrentMode
            ? `Satellite Detection · Sentinel-2 Observed NDMI (${currentObservedMonth})`
            : isForecastMode
              ? `1-Month Ahead Forecast · RF + Climatology Blend (${futureForecastMonth})`
              : `Backtest Evaluation · ${selectedMonth}`}
        </span>
      </section>

      <section className="controls-bar">
        <label>
          Target Month
          <select value={selectedMonth} onChange={(e) => handleChartMonthSelect(e.target.value)}>
            {summary.map((m) => (
              <option key={m.month} value={m.month}>
                {m.month}
                {m.month === futureForecastMonth
                  ? ` (Forecast · ${m.n_points} pts)`
                  : m.month === currentObservedMonth
                    ? ` (Current · ${m.n_observed} obs)`
                    : ` (${m.n_points} pts)`}
              </option>
            ))}
          </select>
        </label>

        <label>
          Map Colour Layer
          <select value={layerMode} onChange={(e) => setLayerMode(e.target.value)}>
            <option value="blend">Blend Forecast (Exploratory)</option>
            <option value="observed" disabled={selectedMonth === futureForecastMonth}>
              Observed NDMI (Satellite Detection)
            </option>
          </select>
        </label>

        <label>
          Spatial Split
          <select value={holdoutFilter} onChange={(e) => setHoldoutFilter(e.target.value)}>
            <option value="all">All points ({totalPoints.toLocaleString()})</option>
            <option value="seen">Seen training area</option>
            <option value="unseen">Unseen hold-out blocks</option>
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
            {isCurrentMode ? (
              <>
                Showing <strong>direct Sentinel-2 satellite detection ({currentObservedMonth})</strong>. Click any point to compare current moisture against next month&apos;s forecast.
              </>
            ) : isForecastMode ? (
              <>
                Showing <strong>1-month-ahead predicted crop stress ({futureForecastMonth})</strong>. Click any point to inspect expected moisture change from {currentObservedMonth}.
              </>
            ) : (
              <>
                Click any cropland dot or <strong>click anywhere on the map</strong> to snap to the nearest sampled cropland point.
              </>
            )}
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
                {activePointRow && activeBadgeClass && (
                  <span
                    className="stress-badge"
                    style={{ background: STRESS_COLORS[activeBadgeClass] || '#475569' }}
                  >
                    {activeBadgePrefix}: {activeBadgeClass} Stress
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

              {/* Early-warning trajectory comparison when inspecting Current or Future mode */}
              {(isCurrentMode || isForecastMode) && currentObsPointRow && futurePredPointRow && (
                <div
                  className={
                    currentObsPointRow.class_obs !== 'High' && futurePredPointRow.class_pred === 'High'
                      ? 'banner banner-warn'
                      : 'banner banner-info'
                  }
                >
                  {currentObsPointRow.class_obs !== 'High' && futurePredPointRow.class_pred === 'High' ? (
                    <>
                      <strong>Early Warning:</strong> Projected escalation from{' '}
                      <strong>{currentObsPointRow.class_obs}</strong> ({currentObservedMonth}) to{' '}
                      <strong>High Stress</strong> in {futureForecastMonth} (Δ NDMI{' '}
                      <strong>{formatDelta(pointDeltaNdmi)}</strong>).
                    </>
                  ) : (
                    <>
                      <strong>1-Month Trajectory ({currentObservedMonth} → {futureForecastMonth}):</strong>{' '}
                      {currentObsPointRow.class_obs || '—'} ({formatNdmi(currentObsPointRow.observed)}) →{' '}
                      <strong>{futurePredPointRow.class_pred}</strong> ({formatNdmi(futurePredPointRow.blend)}) ·{' '}
                      Δ NDMI <strong>{formatDelta(pointDeltaNdmi)}</strong>{' '}
                      {pointDeltaNdmi != null && (pointDeltaNdmi < -0.02 ? '(drying)' : pointDeltaNdmi > 0.02 ? '(wetting)' : '(stable)')}
                    </>
                  )}
                </div>
              )}

              {activePointRow && (
                <>
                  {activePointRow.low_confidence && !isCurrentMode && (
                    <div className="banner banner-warn">
                      <strong>Low confidence ({activePointRow.month}):</strong> provisional weather lag input, &lt;50% satellite coverage, or |RF &minus; climatology| &gt; 0.15 NDMI.
                    </div>
                  )}

                  {isCurrentMode || isForecastMode ? (
                    <div className="metric-grid">
                      <div className={`metric-box ${isCurrentMode ? 'highlight' : ''}`}>
                        <span>Current Detected ({currentObservedMonth})</span>
                        <strong>{formatNdmi(currentObsPointRow?.observed)}</strong>
                        <small>Detected: {currentObsPointRow?.class_obs || 'Cloud gap'}</small>
                      </div>
                      <div className={`metric-box ${isForecastMode ? 'highlight' : ''}`}>
                        <span>Future Forecast ({futureForecastMonth})</span>
                        <strong>{formatNdmi(futurePredPointRow?.blend)}</strong>
                        <small>Predicted: {futurePredPointRow?.class_pred || '—'}</small>
                      </div>
                      <div className="metric-box">
                        <span>RF Model ({futureForecastMonth})</span>
                        <strong>{formatNdmi(futurePredPointRow?.rf_forecast)}</strong>
                        <small>Δ vs {currentObservedMonth}: {formatDelta(pointDeltaNdmi)}</small>
                      </div>
                      <div className="metric-box">
                        <span>{formatMonthShort(futureForecastMonth)} Climatology</span>
                        <strong>{formatNdmi(futurePredPointRow?.climatology)}</strong>
                        <small>{(selectedPoint.spatial_holdout ?? pointSeries[0]?.spatial_holdout) ? 'Unseen hold-out' : 'Seen area'}</small>
                      </div>
                    </div>
                  ) : (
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
                          Split: {activePointRow.split === 'other' ? 'forward (2026+)' : activePointRow.split}
                        </small>
                      </div>
                      <div className="metric-box">
                        <span>Climatology</span>
                        <strong>{formatNdmi(activePointRow.climatology)}</strong>
                        <small>{activePointRow.spatial_holdout ? 'Unseen hold-out' : 'Seen area'}</small>
                      </div>
                    </div>
                  )}
                </>
              )}

              <h3>Point NDMI Trajectory ({summarySpan})</h3>
              <NdmiChart
                rows={pointSeries}
                months={allMonths}
                seriesKeys={POINT_SERIES_KEYS}
                activeMonth={selectedMonth}
                onSelectMonth={handleChartMonthSelect}
                note={`Observed ends at ${currentObservedMonth}; Blend & Clim extend to ${futureForecastMonth}`}
              />
            </>
          )}
        </aside>
      </main>

      <section className="district-card">
        <div className="district-header">
          <div>
            <h2>
              {isCurrentMode
                ? `District Current Stress Detection (${selectedMonth})`
                : isForecastMode
                  ? `District 1-Month Future Stress Forecast (${selectedMonth})`
                  : `District Monthly Summary (${selectedMonth})`}
            </h2>
            <p className="muted">
              {isCurrentMode
                ? 'Direct Sentinel-2 satellite detection across clear cropland pixels in Kannur.'
                : isForecastMode
                  ? '1-month-ahead forecast (50% Random Forest + 50% Climatology) before satellite observation.'
                  : 'Aggregated from PostgreSQL view district_monthly. Click any point on the trend chart to switch months.'}
            </p>
          </div>
          {monthSummary && (
            <div className="district-kpis">
              {isCurrentMode ? (
                <>
                  <div>
                    <span>Clear Points</span>
                    <strong>{monthSummary.n_observed} / {totalPoints}</strong>
                  </div>
                  <div>
                    <span>Mean Observed</span>
                    <strong>{formatNdmi(monthSummary.mean_observed)}</strong>
                  </div>
                  <div>
                    <span>Detected Low / Mod / High</span>
                    <strong>
                      {monthSummary.n_obs_low} / {monthSummary.n_obs_moderate} / {monthSummary.n_obs_high}
                    </strong>
                  </div>
                  <div>
                    <span>Cloud-Masked</span>
                    <strong>{Math.max(0, totalPoints - monthSummary.n_observed)} pts</strong>
                  </div>
                </>
              ) : isForecastMode ? (
                <>
                  <div>
                    <span>Forecast Points</span>
                    <strong>{monthSummary.n_points}</strong>
                  </div>
                  <div>
                    <span>Predicted Mean NDMI</span>
                    <strong>{formatNdmi(monthSummary.mean_blend)}</strong>
                  </div>
                  <div>
                    <span>Shift vs {currentObservedMonth}</span>
                    <strong>{formatDelta(districtDeltaNdmi)}</strong>
                  </div>
                  <div>
                    <span>Predicted Low / Mod / High</span>
                    <strong>
                      {monthSummary.n_low} / {monthSummary.n_moderate} / {monthSummary.n_high}
                    </strong>
                  </div>
                  <div>
                    <span>Low Conf</span>
                    <strong>{monthSummary.low_conf_pct}%</strong>
                  </div>
                </>
              ) : (
                <>
                  <div>
                    <span>Points</span>
                    <strong>{monthSummary.n_points}</strong>
                  </div>
                  <div>
                    <span>Mean Obs</span>
                    <strong>{formatNdmi(monthSummary.mean_observed)}</strong>
                  </div>
                  <div>
                    <span>Mean Blend*</span>
                    <strong>{formatNdmi(monthSummary.mean_blend)}</strong>
                  </div>
                  <div>
                    <span>Low / Mod / High</span>
                    <strong>
                      {monthSummary.n_low} / {monthSummary.n_moderate} / {monthSummary.n_high}
                    </strong>
                  </div>
                  <div>
                    <span>Low Conf</span>
                    <strong>{monthSummary.low_conf_pct}%</strong>
                  </div>
                </>
              )}
            </div>
          )}
        </div>

        <NdmiChart
          rows={summary}
          months={allMonths}
          seriesKeys={DISTRICT_SERIES_KEYS}
          activeMonth={selectedMonth}
          onSelectMonth={handleChartMonthSelect}
          note={
            missingMonths.length
              ? `Gaps at ${missingMonths.join(' & ')} = no cloud-free data · ${futureForecastMonth} = unobserved forecast`
              : `${futureForecastMonth} = unobserved forecast`
          }
        />
      </section>
    </div>
  );
}