# Weather forecasts from https://open-meteo.com
# AI citation: this code was written with the help of Claude (Anthropic).

from sleeper import fetch


def get_weather(db, home_team, date):
    """Return {"wind", "rain", "snow"} for an outdoor game, or None"""
    stadiums = db.execute("SELECT * FROM stadiums WHERE team = ?", home_team)
    if not stadiums or stadiums[0]["is_dome"]:
        return None

    data = fetch("https://api.open-meteo.com/v1/forecast", {
        "latitude": stadiums[0]["latitude"],
        "longitude": stadiums[0]["longitude"],
        "hourly": "wind_speed_10m,precipitation,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "auto",
        "start_date": date,
        "end_date": date,
    })

    # Sleeper does not give kickoff times, so use 1 p.m. to 8 p.m. at the stadium
    try:
        hours = data["hourly"]
        wind = hours["wind_speed_10m"][13:20]
        return {
            "wind": round(sum(wind) / len(wind)),
            "rain": round(sum(hours["precipitation"][13:20]), 2),
            "snow": round(sum(hours["snowfall"][13:20]), 1),
        }
    except (KeyError, TypeError, ZeroDivisionError):
        return None
