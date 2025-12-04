-- PostGIS initialization for flight safety alert system
-- This script creates schema and tables for flight state persistence

CREATE EXTENSION IF NOT EXISTS postgis;

-- Raw flight states (ingested from OpenSky)
CREATE TABLE IF NOT EXISTS raw_states (
    id SERIAL PRIMARY KEY,
    icao24 VARCHAR(8),
    callsign VARCHAR(16),
    latitude FLOAT,
    longitude FLOAT,
    baro_altitude FLOAT,
    velocity FLOAT,
    heading FLOAT,
    time_position BIGINT,
    ts_received TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_states_icao ON raw_states(icao24);
CREATE INDEX idx_raw_states_ts ON raw_states(ts_received);

-- Enriched flight states (with aircraft info, METAR, etc.)
CREATE TABLE IF NOT EXISTS enriched_states (
    id SERIAL PRIMARY KEY,
    raw_state_id INT REFERENCES raw_states(id),
    icao24 VARCHAR(8),
    callsign VARCHAR(16),
    position geometry(Point, 4326),  -- PostGIS point geometry
    baro_altitude FLOAT,
    velocity FLOAT,
    heading FLOAT,
    aircraft_type VARCHAR(64),
    aircraft_manufacturer VARCHAR(64),
    aircraft_registration VARCHAR(16),
    metar_text TEXT,
    metar_ts TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_enriched_states_icao ON enriched_states(icao24);
CREATE INDEX idx_enriched_states_position ON enriched_states USING GIST(position);
CREATE INDEX idx_enriched_states_ts ON enriched_states(created_at);

-- Conflict alerts / candidate pairs
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    flight_1_id INT REFERENCES enriched_states(id),
    flight_2_id INT REFERENCES enriched_states(id),
    risk_score FLOAT,
    distance_m FLOAT,
    tcpa_s FLOAT,
    cpa_distance_m FLOAT,
    ack BOOLEAN DEFAULT FALSE,
    ack_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_alerts_ack ON alerts(ack);
CREATE INDEX idx_alerts_created ON alerts(created_at);
