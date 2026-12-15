-- ============================================================================
-- Kannur crop-stress dashboard - Postgres schema
-- ============================================================================
-- The Python pipeline owns the model and emits two CSVs (src/11_export_predictions.py):
--     results/tables/stage11_points.csv       1,721 rows
--     results/tables/stage11_predictions.csv  32,514 rows
-- This schema loads them, constrains them, and exposes one view for the API.
--
-- Load order (from the repo root, with psql):
--     createdb kannur
--     psql -d kannur -f db/schema.sql
--
-- Then in Node, the API only ever reads `predictions`, `points` or `district_monthly`.
-- Nothing downstream needs the pickle or the feature table.
--
-- PostGIS is NOT required. If you have it, see the optional block at the bottom.
-- ============================================================================

BEGIN;

DROP VIEW  IF EXISTS district_monthly;
DROP TABLE IF EXISTS predictions CASCADE;
DROP TABLE IF EXISTS points CASCADE;
DROP TABLE IF EXISTS _stage_predictions CASCADE;
DROP TABLE IF EXISTS _stage_points CASCADE;

-- ---------------------------------------------------------------- dimension
CREATE TABLE points (
    point_id    integer PRIMARY KEY,
    lon         double precision NOT NULL CHECK (lon BETWEEN -180 AND 180),
    lat         double precision NOT NULL CHECK (lat BETWEEN -90  AND 90)
);

COMMENT ON TABLE points IS 'Fixed cropland points sampled from ESA WorldCover class 40.';

-- -------------------------------------------------------------------- fact
CREATE TABLE predictions (
    point_id        integer      NOT NULL REFERENCES points(point_id) ON DELETE CASCADE,
    month           date         NOT NULL,
    observed        numeric(6,4),                 -- real NDMI, NULL where unobserved
    rf_forecast     numeric(6,4),
    climatology     numeric(6,4),
    blend           numeric(6,4),
    class_pred      text         NOT NULL CHECK (class_pred IN ('Low','Moderate','High')),
    class_obs       text         CHECK (class_obs  IN ('Low','Moderate','High')),
    low_confidence  boolean      NOT NULL DEFAULT false,
    split           text         NOT NULL CHECK (split IN ('val','test','other')),
    spatial_holdout boolean      NOT NULL DEFAULT false,
    block_id        text,
    PRIMARY KEY (point_id, month)
);

COMMENT ON TABLE  predictions                IS 'One row per point-month, one month ahead.';
COMMENT ON COLUMN predictions.month          IS 'First day of the month being forecast (t+1).';
COMMENT ON COLUMN predictions.blend          IS 'Mean of rf_forecast and climatology; exploratory.';
COMMENT ON COLUMN predictions.spatial_holdout IS '1 = held out of training, an unseen location.';
COMMENT ON COLUMN predictions.low_confidence IS 'Target month flagged, or |RF - climatology| > 0.15.';

-- Two months in the source data have no rows at all (2024-07, 2025-08).
-- Do not assume a contiguous monthly series in the API or the UI.

-- ------------------------------------------------------------------ load
-- Staging tables take the CSV text as-is, then the INSERT does the typing.
CREATE TABLE _stage_points (
    point_id  text, lon text, lat text
);

CREATE TABLE _stage_predictions (
    point_id         text,
    month            text,          -- 'YYYY-MM' from the CSV
    observed         text,
    rf_forecast      text,
    climatology      text,
    blend            text,
    class_pred       text,
    class_obs        text,
    low_confidence   text,          -- '0' / '1'
    split            text,
    spatial_holdout  text,          -- '0' / '1'
    block_id         text
);

\copy _stage_points      FROM 'results/tables/stage11_points.csv'      WITH (FORMAT csv, HEADER true)
\copy _stage_predictions FROM 'results/tables/stage11_predictions.csv' WITH (FORMAT csv, HEADER true)

INSERT INTO points (point_id, lon, lat)
SELECT point_id::integer, lon::double precision, lat::double precision
FROM   _stage_points;

INSERT INTO predictions (point_id, month, observed, rf_forecast, climatology, blend,
                         class_pred, class_obs, low_confidence, split,
                         spatial_holdout, block_id)
SELECT point_id::integer,
       to_date(month || '-01', 'YYYY-MM-DD'),
       NULLIF(observed,   '')::numeric(6,4),
       NULLIF(rf_forecast,'')::numeric(6,4),
       NULLIF(climatology,'')::numeric(6,4),
       NULLIF(blend,      '')::numeric(6,4),
       class_pred,
       NULLIF(class_obs,  ''),
       (low_confidence   = '1'),
       split,
       (spatial_holdout  = '1'),
       block_id
FROM   _stage_predictions;

DROP TABLE _stage_points;
DROP TABLE _stage_predictions;

-- ---------------------------------------------------------------- indexes
CREATE INDEX predictions_month_idx        ON predictions (month);
CREATE INDEX predictions_point_idx        ON predictions (point_id);
CREATE INDEX predictions_month_class_idx  ON predictions (month, class_pred);
CREATE INDEX predictions_holdout_idx      ON predictions (spatial_holdout) WHERE spatial_holdout;

-- ------------------------------------------------------------------- view
-- What the dashboard's summary panel reads: one row per month, district-wide.
CREATE VIEW district_monthly AS
SELECT month,
       count(*)                                             AS n_points,
       round(avg(observed),    4)                           AS mean_observed,
       round(avg(rf_forecast), 4)                           AS mean_rf,
       round(avg(climatology), 4)                           AS mean_climatology,
       round(avg(blend),       4)                           AS mean_blend,
       sum((class_pred = 'High')::int)                      AS n_high,
       sum((class_pred = 'Moderate')::int)                  AS n_moderate,
       sum((class_pred = 'Low')::int)                       AS n_low,
       round(100.0 * avg(low_confidence::int), 1)           AS low_conf_pct
FROM   predictions
GROUP  BY month
ORDER  BY month;

COMMENT ON VIEW district_monthly IS 'District-mean forecast per month, for the summary panel.';

COMMIT;

-- ----------------------------------------------------------- verification
-- Expect: 1721 | 32514 | 22 | 2024-01-01 | 2025-12-01
SELECT (SELECT count(*) FROM points)            AS points,
       (SELECT count(*) FROM predictions)       AS predictions,
       (SELECT count(*) FROM district_monthly)  AS months,
       (SELECT min(month) FROM predictions)     AS first_month,
       (SELECT max(month) FROM predictions)     AS last_month;

-- Expect no rows: every prediction must join to a point.
SELECT count(*) AS orphan_predictions
FROM   predictions p
LEFT   JOIN points pt USING (point_id)
WHERE  pt.point_id IS NULL;

-- Optional, only if PostGIS is installed:
--   CREATE EXTENSION IF NOT EXISTS postgis;
--   ALTER TABLE points ADD COLUMN geom geometry(Point, 4326);
--   UPDATE points SET geom = ST_SetSRID(ST_MakePoint(lon, lat), 4326);
--   CREATE INDEX points_geom_idx ON points USING GIST (geom);
