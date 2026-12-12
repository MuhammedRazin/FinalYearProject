import dotenv from 'dotenv';
import pg from 'pg';

dotenv.config();

const { Pool } = pg;

/**
 * Shared PostgreSQL connection pool for the Kannur dashboard API.
 * Reads standard PG* environment variables (see .env.example).
 */
export const pool = new Pool({
  host: process.env.PGHOST || 'localhost',
  port: Number(process.env.PGPORT || 5432),
  database: process.env.PGDATABASE || 'kannur',
  user: process.env.PGUSER || 'postgres',
  password: process.env.PGPASSWORD ?? '',
});
