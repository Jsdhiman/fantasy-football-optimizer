# Fantasy Football Start/Sit Optimizer
# AI citation: this code was written with the help of Claude (Anthropic).

import json
import os
import sqlite3

from cs50 import SQL
from flask import Flask, redirect, render_template, request

from ai import explain
from scoring import (add_comparisons, build_lineup, score_player,
                     write_overview)
from sleeper import (get_games, get_league, get_players, get_projections,
                     get_roster, get_state, get_trending, get_user_id,
                     parse_league_id)
from weather import get_weather

app = Flask(__name__)

# Create the database the first time the app runs
if not os.path.exists("project.db"):
    connection = sqlite3.connect("project.db")
    with open("schema.sql") as file:
        connection.executescript(file.read())
    connection.close()

db = SQL("sqlite:///project.db")


def apology(message, code=400):
    """Show an error message to the user"""
    return render_template("apology.html", message=message), code


@app.route("/", methods=["GET", "POST"])
def index():
    """Show the form, or build a lineup from it"""
    if request.method == "GET":
        return render_template("index.html")

    # Check what the user typed
    league_id = parse_league_id(request.form.get("league_url", ""))
    username = request.form.get("username", "").strip().lower()
    week = request.form.get("week", "")
    if not league_id:
        return apology("That is not a Sleeper league URL")
    if not username.replace("_", "").isalnum():
        return apology("Enter your Sleeper username")
    if week and week not in [str(n) for n in range(1, 19)]:
        return apology("Choose a week from 1 to 18")

    # Find the user's team
    user_id = get_user_id(username)
    if not user_id:
        return apology(f"Could not find the Sleeper user {username}")
    league = get_league(league_id)
    if not league:
        return apology("Could not find that league")
    roster = get_roster(league_id, user_id)
    if not roster:
        return apology(f"{username} has no players in that league")

    # Use the current week unless the user chose one
    state = get_state()
    if not state:
        return apology("Sleeper is not responding. Try again soon.", 503)
    season = int(league["season"])
    in_season = season == int(state["season"]) and state["season_type"] == "regular"
    if not week:
        if not in_season:
            return apology("This league is not in season. Choose a week.")
        week = state["week"]
    week = int(week)
    current = in_season and week >= state["week"]

    # Get this week's information
    players = get_players(db, roster)
    projections = get_projections(season, week, league["scoring_settings"])
    if not projections:
        return apology("Sleeper has no projections for that week")
    games = get_games(season, week)
    trending = get_trending() if current else []

    # Score every player
    forecasts = {}
    for player in players:
        game = games.get(player["team"]) if games else None
        player["opponent"] = game["opponent"] if game else None
        player["bye"] = bool(games) and not game

        # Look up each stadium only once
        player["weather"] = None
        if game:
            home = game["home"]
            if home not in forecasts:
                forecasts[home] = get_weather(db, home, game["date"])
            player["weather"] = forecasts[home]

        # Today's injuries say nothing about a week that was already played
        if not current:
            player["injury"] = None
        player["trending"] = player["id"] in trending
        player["projection"] = projections.get(player["id"])
        score_player(player)

    starters, bench = build_lineup(league["roster_positions"], players)
    add_comparisons(starters, bench)
    result = {
        "league": league["name"],
        "scoring": projections["format"],
        "starters": starters,
        "bench": bench,
        "total": sum(s["player"]["score"] for s in starters if s["player"]),
        "no_schedule": not games,
        "past": not current,
        "overview": write_overview(starters),
    }
    result["explanation"] = explain(result, week)

    # Save the result, then show it
    id = db.execute(
        "INSERT INTO analyses (league_id, username, season, week, result_json) "
        "VALUES (?, ?, ?, ?, ?)",
        league_id, username, season, week, json.dumps(result))
    return redirect(f"/lineup/{id}")


@app.route("/lineup/<int:id>")
def lineup(id):
    """Show one saved lineup"""
    rows = db.execute("SELECT * FROM analyses WHERE id = ?", id)
    if not rows:
        return apology("Lineup not found", 404)
    return render_template("lineup.html", analysis=rows[0],
                           result=json.loads(rows[0]["result_json"]))


@app.route("/history")
def history():
    """Show every saved lineup"""
    analyses = db.execute("SELECT * FROM analyses ORDER BY id DESC")
    return render_template("history.html", analyses=analyses)
