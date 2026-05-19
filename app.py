from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from datetime import datetime, timedelta
import requests

app = Flask(__name__)
CORS(app)

API_KEY = "463d0a2352d54f2d871e4f6e9df0e62e"
BASE_URL = "https://api.football-data.org/v4"
HEADERS = {"X-Auth-Token": API_KEY}

COMPETITIONS = {
    "PL":  {"name": "Premier League",     "flag": "🏴󠁧󠁢󠁥󠁮󠁧󠁿", "country": "England"},
    "CL":  {"name": "Champions League",   "flag": "🌍",          "country": "Europe"},
    "PD":  {"name": "La Liga",            "flag": "🇪🇸",          "country": "Spain"},
    "BL1": {"name": "Bundesliga",         "flag": "🇩🇪",          "country": "Germany"},
    "SA":  {"name": "Serie A",            "flag": "🇮🇹",          "country": "Italy"},
    "FL1": {"name": "Ligue 1",            "flag": "🇫🇷",          "country": "France"},
}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/matches/<competition_code>")
def get_matches(competition_code):
    try:
        offset = int(request.args.get("offset", 0))
        target_date = datetime.utcnow() + timedelta(days=offset)
        date_str = target_date.strftime("%Y-%m-%d")

        # Try date-filtered request first
        url = f"{BASE_URL}/competitions/{competition_code}/matches?dateFrom={date_str}&dateTo={date_str}"
        resp = requests.get(url, headers=HEADERS, timeout=10)
        data = resp.json()
        matches_raw = data.get("matches", [])

        # If no matches for exact date, fall back to recent/upcoming
        if not matches_raw:
            if offset <= 0:
                url = f"{BASE_URL}/competitions/{competition_code}/matches?status=FINISHED&limit=10"
            else:
                url = f"{BASE_URL}/competitions/{competition_code}/matches?status=SCHEDULED&limit=10"
            resp = requests.get(url, headers=HEADERS, timeout=10)
            data = resp.json()
            matches_raw = data.get("matches", [])

        matches = []
        for m in matches_raw[:15]:
            matches.append({
                "id": m["id"],
                "homeTeam": m["homeTeam"].get("shortName") or m["homeTeam"]["name"],
                "awayTeam": m["awayTeam"].get("shortName") or m["awayTeam"]["name"],
                "homeCrest": m["homeTeam"].get("crest", ""),
                "awayCrest": m["awayTeam"].get("crest", ""),
                "homeScore": m["score"]["fullTime"]["home"],
                "awayScore": m["score"]["fullTime"]["away"],
                "status": m["status"],
                "date": m["utcDate"],
                "matchday": m.get("matchday", ""),
                "stage": m.get("stage", ""),
            })
        return jsonify({"matches": matches, "competition": COMPETITIONS.get(competition_code, {})})
    except Exception as e:
        return jsonify({"error": str(e), "matches": []}), 500

@app.route("/api/standings/<competition_code>")
def get_standings(competition_code):
    try:
        url = f"{BASE_URL}/competitions/{competition_code}/standings"
        resp = requests.get(url, headers=HEADERS, timeout=10)
        data = resp.json()
        standings = []
        tables = data.get("standings", [])
        if tables:
            for entry in tables[0].get("table", []):
                standings.append({
                    "position": entry["position"],
                    "team": entry["team"].get("shortName") or entry["team"]["name"],
                    "crest": entry["team"].get("crest", ""),
                    "played": entry["playedGames"],
                    "won": entry["won"],
                    "draw": entry["draw"],
                    "lost": entry["lost"],
                    "points": entry["points"],
                    "gd": entry["goalDifference"],
                })
        return jsonify({"standings": standings})
    except Exception as e:
        return jsonify({"error": str(e), "standings": []}), 500

@app.route("/api/competitions")
def get_competitions():
    return jsonify(COMPETITIONS)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
