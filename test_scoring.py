# AI citation: this code was written with the help of Claude (Anthropic).

from scoring import add_comparisons, build_lineup, score_player
from sleeper import parse_league_id


def make(name="A", position="WR", projection=10, injury=None, bye=False,
         weather=None, trending=False):
    player = {"name": name, "position": position, "projection": projection,
              "injury": injury, "bye": bye, "weather": weather, "trending": trending}
    score_player(player)
    return player


def test_league_url():
    assert parse_league_id("https://sleeper.com/leagues/123456/team") == "123456"
    assert parse_league_id("https://espn.com/leagues/123456") is None


def test_injuries():
    assert make(injury="Questionable")["score"] == 8.5
    assert make(injury="Out", trending=True)["score"] == 0


def test_bye_and_missing_projection():
    assert make(bye=True)["score"] == 0
    assert make(projection=None)["score"] is None


def test_weather():
    storm = {"wind": 20, "rain": 1, "snow": 0}
    assert round(make(weather=storm)["score"], 2) == 8.84
    assert make(position="RB", weather=storm)["score"] == 10.3
    assert make(position="K", weather=storm)["score"] == 8.5


def test_trending():
    assert make(trending=True)["score"] == 10.5


def test_lineup():
    players = [make("A", "RB", 9), make("B", "RB", 20), make("C", "WR", 15),
               make("D", "TE", 12), make("E", "QB", None)]
    starters, bench = build_lineup(["FLEX", "RB", "WR", "QB", "BN"], players)
    names = [s["player"]["name"] if s["player"] else None for s in starters]
    assert names == ["D", "B", "C", None]
    assert [p["name"] for p in bench] == ["A", "E"]


def test_tie():
    players = [make("B"), make("A")]
    assert build_lineup(["WR"], players)[0][0]["player"]["name"] == "A"


def test_comparisons():
    starters, bench = build_lineup(["WR"], [make("A"), make("B", projection=9.5)])
    add_comparisons(starters, bench)
    assert starters[0]["player"]["why"] == "0.5 points ahead of B"
    assert starters[0]["player"]["close"]
    assert bench[0]["why"] == "0.5 points behind A"
