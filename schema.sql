CREATE TABLE players (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    position TEXT,
    team TEXT,
    injury_status TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE stadiums (
    team TEXT PRIMARY KEY,
    city TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    is_dome INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    league_id TEXT NOT NULL,
    username TEXT NOT NULL,
    season INTEGER NOT NULL,
    week INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    result_json TEXT NOT NULL
);

CREATE INDEX players_team ON players (team);
CREATE INDEX analyses_username ON analyses (username);

-- Retractable roofs count as domes
INSERT INTO stadiums (team, city, latitude, longitude, is_dome) VALUES
('ARI', 'Glendale, AZ', 33.5277, -112.2626, 1),
('ATL', 'Atlanta, GA', 33.7552, -84.4009, 1),
('BAL', 'Baltimore, MD', 39.2780, -76.6228, 0),
('BUF', 'Orchard Park, NY', 42.7737, -78.7870, 0),
('CAR', 'Charlotte, NC', 35.2258, -80.8529, 0),
('CHI', 'Chicago, IL', 41.8623, -87.6167, 0),
('CIN', 'Cincinnati, OH', 39.0954, -84.5160, 0),
('CLE', 'Cleveland, OH', 41.5060, -81.6996, 0),
('DAL', 'Arlington, TX', 32.7478, -97.0928, 1),
('DEN', 'Denver, CO', 39.7439, -105.0201, 0),
('DET', 'Detroit, MI', 42.3400, -83.0456, 1),
('GB', 'Green Bay, WI', 44.5013, -88.0622, 0),
('HOU', 'Houston, TX', 29.6847, -95.4109, 1),
('IND', 'Indianapolis, IN', 39.7601, -86.1638, 1),
('JAX', 'Jacksonville, FL', 30.3239, -81.6374, 0),
('KC', 'Kansas City, MO', 39.0489, -94.4840, 0),
('LAC', 'Inglewood, CA', 33.9530, -118.3390, 1),
('LAR', 'Inglewood, CA', 33.9530, -118.3390, 1),
('LV', 'Las Vegas, NV', 36.0906, -115.1839, 1),
('MIA', 'Miami Gardens, FL', 25.9579, -80.2388, 0),
('MIN', 'Minneapolis, MN', 44.9739, -93.2581, 1),
('NE', 'Foxborough, MA', 42.0909, -71.2643, 0),
('NO', 'New Orleans, LA', 29.9509, -90.0814, 1),
('NYG', 'East Rutherford, NJ', 40.8136, -74.0744, 0),
('NYJ', 'East Rutherford, NJ', 40.8136, -74.0744, 0),
('PHI', 'Philadelphia, PA', 39.9008, -75.1675, 0),
('PIT', 'Pittsburgh, PA', 40.4467, -80.0158, 0),
('SEA', 'Seattle, WA', 47.5952, -122.3316, 0),
('SF', 'Santa Clara, CA', 37.4030, -121.9700, 0),
('TB', 'Tampa, FL', 27.9759, -82.5033, 0),
('TEN', 'Nashville, TN', 36.1664, -86.7713, 0),
('WAS', 'Landover, MD', 38.9077, -76.8645, 0);
