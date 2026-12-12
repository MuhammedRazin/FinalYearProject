import { ALL_MONTHS_2024_2025 } from '../constants.js';

const W = 680;
const H = 220;
const PAD = { top: 14, right: 16, bottom: 28, left: 42 };
const Y_MIN = -0.35;
const Y_MAX = 0.55;

function xPos(idx) {
  const innerW = W - PAD.left - PAD.right;
  return PAD.left + (idx / (ALL_MONTHS_2024_2025.length - 1)) * innerW;
}

function yPos(val) {
  const innerH = H - PAD.top - PAD.bottom;
  const clamped = Math.max(Y_MIN, Math.min(Y_MAX, val));
  return PAD.top + ((Y_MAX - clamped) / (Y_MAX - Y_MIN)) * innerH;
}

/** Build SVG path segments without connecting across missing months. */
function buildPath(rowsByMonth, key) {
  let d = '';
  let penDown = false;
  ALL_MONTHS_2024_2025.forEach((m, idx) => {
    const row = rowsByMonth.get(m);
    const v = row ? row[key] : null;
    if (v == null || Number.isNaN(v)) {
      penDown = false;
      return;
    }
    const x = xPos(idx).toFixed(1);
    const y = yPos(v).toFixed(1);
    d += penDown ? ` L ${x} ${y}` : ` M ${x} ${y}`;
    penDown = true;
  });
  return d;
}

/**
 * Reusable 24-month NDMI chart showing observed, blend (exploratory), and climatology
 * series against stress-class threshold bands. Breaks lines cleanly on cloud-empty months.
 */
export default function NdmiChart({
  rows,
  seriesKeys,
  activeMonth,
  onSelectMonth,
}) {
  const byMonth = new Map(rows.map((r) => [r.month, r]));
  const activeIdx = ALL_MONTHS_2024_2025.indexOf(activeMonth);
  const yZero = yPos(0);
  const yMod = yPos(0.2);

  return (
    <div className="chart-box">
      <svg viewBox={`0 0 ${W} ${H}`} className="ndmi-svg" role="img" aria-label="NDMI monthly series">
        {/* Stress-zone shading */}
        <rect
          x={PAD.left}
          y={PAD.top}
          width={W - PAD.left - PAD.right}
          height={yMod - PAD.top}
          fill="#dcfce7"
          opacity="0.45"
        />
        <rect
          x={PAD.left}
          y={yMod}
          width={W - PAD.left - PAD.right}
          height={yZero - yMod}
          fill="#fef3c7"
          opacity="0.45"
        />
        <rect
          x={PAD.left}
          y={yZero}
          width={W - PAD.left - PAD.right}
          height={H - PAD.bottom - yZero}
          fill="#fee2e2"
          opacity="0.45"
        />

        {/* Threshold guide lines */}
        {[-0.2, 0, 0.2, 0.4].map((tick) => (
          <g key={tick}>
            <line
              x1={PAD.left}
              x2={W - PAD.right}
              y1={yPos(tick)}
              y2={yPos(tick)}
              stroke={tick === 0 || tick === 0.2 ? '#94a3b8' : '#e2e8f0'}
              strokeDasharray={tick === 0 || tick === 0.2 ? '3 3' : undefined}
              strokeWidth="1"
            />
            <text
              x={PAD.left - 6}
              y={yPos(tick) + 3}
              textAnchor="end"
              fontSize="10"
              fill="#475569"
            >
              {tick.toFixed(1)}
            </text>
          </g>
        ))}

        {/* Active month marker */}
        {activeIdx >= 0 && (
          <line
            x1={xPos(activeIdx)}
            x2={xPos(activeIdx)}
            y1={PAD.top}
            y2={H - PAD.bottom}
            stroke="#1d4ed8"
            strokeWidth="1.5"
            opacity="0.5"
          />
        )}

        {/* Data lines */}
        {seriesKeys.map((s) => (
          <path
            key={s.key}
            d={buildPath(byMonth, s.key)}
            fill="none"
            stroke={s.color}
            strokeWidth={s.width || 2}
            strokeDasharray={s.dash}
          />
        ))}

        {/* Month ticks & clickable hit areas */}
        {ALL_MONTHS_2024_2025.map((m, idx) => {
          const x = xPos(idx);
          const hasData = byMonth.has(m);
          const showLabel = idx % 3 === 0 || m === '2025-12';
          return (
            <g key={m}>
              {showLabel && (
                <text x={x} y={H - 8} textAnchor="middle" fontSize="9.5" fill="#475569">
                  {m}
                </text>
              )}
              {hasData && onSelectMonth && (
                <circle
                  cx={x}
                  cy={yPos(byMonth.get(m)[seriesKeys[0].key] ?? 0)}
                  r="5"
                  fill="transparent"
                  style={{ cursor: 'pointer' }}
                  onClick={() => onSelectMonth(m)}
                >
                  <title>{m}</title>
                </circle>
              )}
            </g>
          );
        })}
      </svg>

      <div className="chart-legend">
        {seriesKeys.map((s) => (
          <span key={s.key} className="chart-legend-item">
            <span className="legend-swatch" style={{ background: s.color }} />
            {s.label}
          </span>
        ))}
        <span className="chart-legend-note">Gaps at 2024-07 &amp; 2025-08 = no cloud-free data</span>
      </div>
    </div>
  );
}
