# Functions that get data from the Sleeper API: https://docs.sleeper.com
# AI citation: this code was written with the help of Claude (Anthropic).

import re
import requests

API = "https://api.sleeper.app/v1"
POSITIONS = ["QB", "RB", "WR", "TE", "K", "DEF"]


def fetch(url, params=None):
    """Return JSON from a URL, or None if anything goes wrong"""
    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        return None


def parse_league_id(url):
    """Get the league ID out of a Sleeper league URL"""
    match = re.match(r"^(https://)?(www\.)?sleeper\.(com|app)/leagues/(\d+)(/|$)",
                     url.strip())
    return match.group(4) if match else None


def get_state():
    """Get the current NFL season and week"""
    return fetch(f"{API}/state/nfl")


def get_user_id(username):
    user = fetch(f"{API}/user/{username}")
    return user["user_id"] if user else None


def get_league(league_id):
    """Get the league's name, season, lineup slots and scoring rules"""
    return fetch(f"{API}/league/{league_id}")


def get_roster(league_id, user_id):
    """Get the player IDs on the user's own team"""
    for roster in fetch(f"{API}/league/{league_id}/rosters") or []:
        if roster["owner_id"] == user_id:
            return roster["players"]
    return None


def get_players(db, ids):
    """Look up players by ID, downloading Sleeper's big list once a day"""
    fresh = db.execute("SELECT id FROM players "
                       "WHERE updated_at > datetime('now', '-1 day') LIMIT 1")
    if not fresh:
        everyone = fetch(f"{API}/players/nfl")
        if everyone:
            db.execute("BEGIN TRANSACTION")
            db.execute("DELETE FROM players")
            for id, p in everyone.items():
                # Skip retired players and positions the app does not use
                if p.get("position") in POSITIONS and (p.get("team") or p.get("active")):
                    db.execute(
                        "INSERT INTO players (id, name, position, team, injury_status) "
                        "VALUES (?, ?, ?, ?, ?)",
                        id, f"{p['first_name']} {p['last_name']}", p["position"],
                        p.get("team"), p.get("injury_status"))
            db.execute("COMMIT")

    return db.execute("SELECT id, name, position, team, injury_status AS injury "
                      "FROM players WHERE id IN (?) ORDER BY name", ids)


def get_projections(season, week, scoring_settings):
    """Return {player ID: projected points}, plus the scoring format used

    Sleeper does not document this URL, so it could change.
    """
    # Choose the projection that matches the league's points per reception
    formats = {0: ("Standard", "pts_std"), 0.5: ("Half-PPR", "pts_half_ppr"),
               1: ("PPR", "pts_ppr")}
    name, field = formats.get(scoring_settings.get("rec"),
                              ("Custom, using half-PPR as an estimate", "pts_half_ppr"))

    projections = {}
    for position in POSITIONS:
        rows = fetch(f"https://api.sleeper.app/projections/nfl/{season}/{week}",
                     {"season_type": "regular", "position[]": position})
        for row in rows or []:
            points = row["stats"].get(field)
            if points is not None:
                projections[row["player_id"]] = points
    if projections:
        projections["format"] = name
    return projections


def get_games(season, week):
    """Return {team: its game this week}. A team that is missing has a bye.

    Sleeper does not document this URL, so it could change.
    """
    games = {}
    for game in fetch(f"https://api.sleeper.com/schedule/nfl/regular/{season}") or []:
        if game["week"] == week:
            home, away, date = game["home"], game["away"], game["date"]
            games[home] = {"opponent": away, "home": home, "date": date}
            games[away] = {"opponent": home, "home": home, "date": date}
    return games


def get_trending():
    """Get the IDs of the 50 players added most in the last day"""
    rows = fetch(f"{API}/players/nfl/trending/add", {"lookback_hours": 24, "limit": 50})
    return [row["player_id"] for row in rows or []]
