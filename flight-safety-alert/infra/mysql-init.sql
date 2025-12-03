-- MySQL initialization script for Flight Safety Alert system

CREATE DATABASE IF NOT EXISTS flight_db;
USE flight_db;

-- Flights table
CREATE TABLE IF NOT EXISTS flights (
    id INT AUTO_INCREMENT PRIMARY KEY,
    flight_id VARCHAR(50) NOT NULL INDEX idx_flight_id,
    timestamp_iso DATETIME NOT NULL INDEX idx_timestamp,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    altitude_m INT NOT NULL,
    speed_m_s FLOAT NOT NULL,
    heading FLOAT NOT NULL,
    origin VARCHAR(10),
    destination VARCHAR(10),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_coords (latitude, longitude),
    INDEX idx_flight_timestamp (flight_id, timestamp_iso)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Flight pairs table (for storing predictions)
CREATE TABLE IF NOT EXISTS flight_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    flight_id_1 VARCHAR(50) NOT NULL,
    flight_id_2 VARCHAR(50) NOT NULL,
    timestamp_iso DATETIME NOT NULL,
    risk_probability FLOAT NOT NULL,
    recommended_action VARCHAR(50),
    distance_km FLOAT,
    altitude_diff_m INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_timestamp (timestamp_iso),
    INDEX idx_flights (flight_id_1, flight_id_2)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Events table (for alerts)
CREATE TABLE IF NOT EXISTS alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    flight_id_1 VARCHAR(50) NOT NULL,
    flight_id_2 VARCHAR(50) NOT NULL,
    alert_level VARCHAR(20),
    message TEXT,
    acknowledged BOOLEAN DEFAULT FALSE,
    timestamp_iso DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_flight_pair (flight_id_1, flight_id_2),
    INDEX idx_timestamp (timestamp_iso)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Create user and grant privileges
CREATE USER IF NOT EXISTS 'flightuser'@'%' IDENTIFIED BY 'flightpass';
GRANT ALL PRIVILEGES ON flight_db.* TO 'flightuser'@'%';
FLUSH PRIVILEGES;
