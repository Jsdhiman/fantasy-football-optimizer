# The scoring formula and the lineup builder
# AI citation: this code was written with the help of Claude (Anthropic).

# Change these numbers to change how the app thinks
INJURIES = {"Out": 0, "IR": 0, "PUP": 0, "Sus": 0, "Doubtful": 0.30, "Questionable": 0.85}
WINDY_MPH = 15
WIND = {"QB": 0.93, "WR": 0.93, "TE": 0.93, "K": 0.85}
HEAVY_RAIN_INCHES = 0.5
HEAVY_SNOW_INCHES = 1
RAIN_OR_SNOW = {"WR": 0.95, "TE": 0.95, "RB": 1.03}
TRENDING_BONUS = 0.5
CLOSE_CALL = 1  # Highlight decisions closer than this many points

# Which positions can fill each lineup slot
SLOTS = {
    "QB": ["QB"], "RB": ["RB"], "WR": ["WR"], "TE": ["TE"], "K": ["K"], "DEF": ["DEF"],
    "WRRB_FLEX": ["WR", "RB"],
    "REC_FLEX": ["WR", "TE"],
    "FLEX": ["RB", "WR", "TE"],
    "SUPER_FLEX": ["QB", "RB", "WR", "TE"],
}


def score_player(player):
    """Add a score, and the reasons for it, to a player

    The score is None if there is no projection: unknown is not the same as 0.
    """
    reasons = []
    position = player["position"]
    weather = player["weather"]
    score = player["projection"]

    if player["bye"]:
        score = 0
        reasons.append("Bye week or no team")
    elif player["injury"] in INJURIES and INJURIES[player["injury"]] == 0:
        score = 0
        reasons.append(f"{player['injury']}: cannot play")
    elif score is None:
        reasons.append("No projection")
    else:
        if player["injury"] in INJURIES:
            score *= INJURIES[player["injury"]]
            reasons.append(f"{player['injury']} × {INJURIES[player['injury']]}")

        if weather and weather["wind"] >= WINDY_MPH and position in WIND:
            score *= WIND[position]
            reasons.append(f"Windy × {WIND[position]}")

        if (weather and position in RAIN_OR_SNOW
                and (weather["rain"] >= HEAVY_RAIN_INCHES
                     or weather["snow"] >= HEAVY_SNOW_INCHES)):
            score *= RAIN_OR_SNOW[position]
            reasons.append(f"Heavy rain or snow × {RAIN_OR_SNOW[position]}")

        if player["trending"] and score > 0:
            score += TRENDING_BONUS
            reasons.append(f"Trending + {TRENDING_BONUS}")

    player["score"] = score
    player["reasons"] = reasons


def build_lineup(roster_positions, players):
    """Put the best available player in each slot

    Returns the starters and the bench.
    """
    # Best score first. Sorting by name as well makes ties predictable.
    available = sorted(players, key=lambda p: (-(p["score"] or 0), p["name"]))
    starters = [{"slot": slot, "player": None}
                for slot in roster_positions if slot not in ["BN", "IR", "TAXI"]]

    # Fill the strictest slots first, so FLEX gets whoever is left over
    for starter in sorted(starters, key=lambda s: len(SLOTS.get(s["slot"], []))):
        for player in available:
            if player["score"] and player["position"] in SLOTS.get(starter["slot"], []):
                starter["player"] = player
                available.remove(player)
                break

    return starters, available


def add_comparisons(starters, bench):
    """Say why each player ranks above or below the next best choice"""
    for starter in starters:
        player = starter["player"]
        if not player:
            continue
        # The bench is sorted, so the first player who fits is the best rival
        player["why"] = "No one else can fill this slot"
        for rival in bench:
            if rival["score"] and rival["position"] in SLOTS[starter["slot"]]:
                gap = player["score"] - rival["score"]
                player["why"] = f"{gap:.1f} points ahead of {rival['name']}"
                player["close"] = gap < CLOSE_CALL
                break

    for player in bench:
        if not player["score"]:
            player["why"] = "Should not start"
            continue
        # Find the lowest-scoring starter this player could have replaced
        rivals = [s["player"] for s in starters
                  if s["player"] and player["position"] in SLOTS[s["slot"]]]
        if rivals:
            rival = min(rivals, key=lambda r: r["score"])
            gap = rival["score"] - player["score"]
            player["why"] = f"{gap:.1f} points behind {rival['name']}"
            player["close"] = gap < CLOSE_CALL
        else:
            player["why"] = "Your league has no slot for this position"


def write_overview(starters):
    """Describe the lineup in a few sentences, without using AI"""
    players = [s["player"] for s in starters if s["player"]]
    if not players:
        return "No one on this roster can start."
    best = max(players, key=lambda p: p["score"])
    text = f"{best['name']} leads this lineup with {best['score']:.1f} points. "
    close = [f"{p['name']} ({p['why']})" for p in players if p.get("close")]
    if close:
        text += "Look twice at these close calls: " + "; ".join(close) + "."
    else:
        text += "There are no close calls."
    return text
