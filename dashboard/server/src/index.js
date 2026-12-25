import cors from 'cors';
import express from 'express';
import { pool } from './db.js';

const app = express();
const PORT = Number(process.env.PORT || 4000);

const MONTH_RE = /^\d{4}-(0[1-9]|1[0-2])$/;

/** Return all YYYY-MM strings between startYm and endYm (inclusive) that are missing from presentSet. */
function computeMissingMonths(presentMonths) {
  if (!presentMonths.length) return [];
  const present = new Set(presentMonths);
  const [sy, sm] = presentMonths[0].split('-').map(Number);
  const [ey, em] = presentMonths[presentMonths.length - 1].split('-').map(Number);
  const missing = [];
  for (let y = sy, m = sm; y < ey || (y === ey && m <= em); ) {
    const ym = `${y}-${String(m).padStart(2, '0')}`;
    if (!present.has(ym)) missing.push(ym);
    m += 1;
    if (m > 12) {
      m = 1;
      y += 1;
    }
  }
  return missing;
}

app.use(cors());
app.use(express.json());

/** Fetch all prediction rows for a single point, ordered chronologically. */
async function fetchPointSeries(pointId) {
  const { rows } = await pool.query(
    `SELECT to_char(month, 'YYYY-MM') AS month,
            observed::float8         AS observed,
            rf_forecast::float8      AS rf_forecast,
            climatology::float8      AS climatology,
            blend::float8            AS blend,
            class_pred,
            class_obs,
            low_confidence,
            split,
            spatial_holdout,
            block_id
     FROM   predictions
     WHERE  point_id = $1
     ORDER  BY month ASC`,
    [pointId],
  );
  return rows;
}

app.get('/api/health', async (_req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ ok: true, database: process.env.PGDATABASE || 'kannur' });
  } catch (err) {
    res.status(503).json({
      ok: false,
      error: 'Database connection failed. Check dashboard/server/.env credentials.',
      detail: err.message,
    });
  }
});

app.get('/api/summary', async (_req, res, next) => {
  try {
    const { rows } = await pool.query(
      `SELECT to_char(month, 'YYYY-MM') AS month,
              n_points::int            AS n_points,
              n_observed::int          AS n_observed,
              mean_observed::float8    AS mean_observed,
              mean_rf::float8          AS mean_rf,
              mean_climatology::float8 AS mean_climatology,
              mean_blend::float8       AS mean_blend,
              n_high::int              AS n_high,
              n_moderate::int          AS n_moderate,
              n_low::int               AS n_low,
              n_obs_high::int          AS n_obs_high,
              n_obs_moderate::int      AS n_obs_moderate,
              n_obs_low::int           AS n_obs_low,
              low_conf_pct::float8     AS low_conf_pct
       FROM   district_monthly
       ORDER  BY month ASC`,
    );
    const missingMonths = computeMissingMonths(rows.map((r) => r.month));
    res.json({ months: rows, missingMonths });
  } catch (err) {
    next(err);
  }
});

app.get('/api/points', async (req, res, next) => {
  try {
    let month = req.query.month ? String(req.query.month) : null;
    if (month && !MONTH_RE.test(month)) {
      return res.status(400).json({ error: 'Invalid month format. Expected YYYY-MM.' });
    }
    if (!month) {
      const latestRes = await pool.query("SELECT to_char(max(month), 'YYYY-MM') AS m FROM predictions");
      month = latestRes.rows[0]?.m;
      if (!month) return res.json({ month: null, count: 0, points: [] });
    }

    const holdout = String(req.query.holdout || 'all');
    const params = [month];
    let holdoutClause = '';
    if (holdout === 'seen') {
      holdoutClause = 'AND pr.spatial_holdout = false';
    } else if (holdout === 'unseen') {
      holdoutClause = 'AND pr.spatial_holdout = true';
    }

    const { rows } = await pool.query(
      `SELECT pt.point_id,
              pt.lon,
              pt.lat,
              pr.observed::float8    AS observed,
              pr.rf_forecast::float8 AS rf_forecast,
              pr.climatology::float8 AS climatology,
              pr.blend::float8       AS blend,
              pr.class_pred,
              pr.class_obs,
              pr.low_confidence,
              pr.split,
              pr.spatial_holdout,
              pr.block_id
       FROM   predictions pr
       JOIN   points pt USING (point_id)
       WHERE  pr.month = to_date($1 || '-01', 'YYYY-MM-DD')
              ${holdoutClause}
       ORDER  BY pt.point_id ASC`,
      params,
    );

    res.json({ month, count: rows.length, points: rows });
  } catch (err) {
    next(err);
  }
});

app.get('/api/point/:id', async (req, res, next) => {
  try {
    const pointId = Number(req.params.id);
    if (!Number.isInteger(pointId) || pointId < 0) {
      return res.status(400).json({ error: 'Invalid point_id.' });
    }

    const ptRes = await pool.query(
      `SELECT pt.point_id,
              pt.lon,
              pt.lat,
              coalesce(bool_or(pr.spatial_holdout), false) AS spatial_holdout
       FROM   points pt
       LEFT   JOIN predictions pr USING (point_id)
       WHERE  pt.point_id = $1
       GROUP  BY pt.point_id, pt.lon, pt.lat`,
      [pointId],
    );
    if (ptRes.rows.length === 0) {
      return res.status(404).json({ error: `Point ${pointId} not found.` });
    }

    const series = await fetchPointSeries(pointId);
    res.json({ point: ptRes.rows[0], series });
  } catch (err) {
    next(err);
  }
});

app.get('/api/nearest', async (req, res, next) => {
  try {
    const lat = Number(req.query.lat);
    const lon = Number(req.query.lon);
    if (!Number.isFinite(lat) || !Number.isFinite(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      return res.status(400).json({ error: 'Invalid lat/lon coordinates.' });
    }

    const month = req.query.month ? String(req.query.month) : null;
    if (month && !MONTH_RE.test(month)) {
      return res.status(400).json({ error: 'Invalid month format. Expected YYYY-MM.' });
    }

    const nearestRes = await pool.query(
      `SELECT p.point_id,
              p.lon,
              p.lat,
              coalesce(bool_or(pr.spatial_holdout), false) AS spatial_holdout,
              round((6371000 * 2 * asin(sqrt(
                least(1.0,
                  power(sin(radians((p.lat - $1) / 2.0)), 2) +
                  cos(radians($1)) * cos(radians(p.lat)) *
                  power(sin(radians((p.lon - $2) / 2.0)), 2)
                )
              )))::numeric, 1)::float8 AS distance_m
       FROM   points p
       LEFT   JOIN predictions pr USING (point_id)
       GROUP  BY p.point_id, p.lon, p.lat
       ORDER  BY distance_m ASC
       LIMIT  1`,
      [lat, lon],
    );

    if (nearestRes.rows.length === 0) {
      return res.status(404).json({ error: 'No cropland points found in database.' });
    }

    const point = nearestRes.rows[0];
    const series = await fetchPointSeries(point.point_id);
    const selected = month ? series.find((r) => r.month === month) || null : null;
    const latest = series.length > 0 ? series[series.length - 1] : null;

    res.json({
      query: { lat, lon, month },
      point,
      selected,
      latest,
      series,
    });
  } catch (err) {
    next(err);
  }
});

app.use((err, _req, res, _next) => {
  console.error(err);
  res.status(500).json({ error: 'Internal server error', detail: err.message });
});

app.listen(PORT, () => {
  console.log(`Kannur crop-stress API listening on http://localhost:${PORT}`);
});