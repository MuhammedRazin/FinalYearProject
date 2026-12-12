export const STRESS_COLORS = {
  Low: '#16a34a',
  Moderate: '#d97706',
  High: '#dc2626',
};

export const ALL_MONTHS_2024_2025 = [
  '2024-01', '2024-02', '2024-03', '2024-04', '2024-05', '2024-06',
  '2024-07', '2024-08', '2024-09', '2024-10', '2024-11', '2024-12',
  '2025-01', '2025-02', '2025-03', '2025-04', '2025-05', '2025-06',
  '2025-07', '2025-08', '2025-09', '2025-10', '2025-11', '2025-12',
];

export function formatNdmi(v) {
  return v == null || Number.isNaN(v) ? '—' : Number(v).toFixed(4);
}

export function formatDistance(meters) {
  if (meters == null) return '';
  if (meters < 1000) return `${Math.round(meters)} m`;
  return `${(meters / 1000).toFixed(2)} km`;
}
