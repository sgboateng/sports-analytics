# operations/web_extractor_soccer.py
# Import Libraries
import asyncio
import aiohttp
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List
from dotenv import load_dotenv
import os

# ------------------ CONFIG ------------------
load_dotenv()
CONCURRENCY_LIMIT = int(os.getenv("CONCURRENCY_LIMIT", 20))

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard?dates={date_str}"

SOCCER_LEAGUES = {
    1: {"Premier League": "eng.1"},
    2: {"Championship": "eng.2"},
    3: {"La Liga": "esp.1"},
    4: {"Ligue 1": "fra.1"},
    5: {"Bundesliga": "ger.1"},
    6: {"Serie A": "ita.1"},
    7: {"Champions League": "uefa.champions"},
    8: {"Europa League": "uefa.europa"},
    9: {"MLS": "usa.1"},
}

# ------------------ HELPERS ------------------

def normalize_date(date_str: str) -> str:
    for fmt in ("%Y%m%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y%m%d")
        except ValueError:
            continue
    raise ValueError("Date must be YYYYMMDD or YYYY-MM-DD")


def daterange(start: datetime, end: datetime):
    for n in range((end - start).days + 1):
        yield start + timedelta(days=n)


def build_url(league_code: str, date_str: str) -> str:
    return BASE_URL.format(league=league_code, date_str=date_str)

# ------------------ ASYNC HTTP ------------------

async def fetch_scoreboard(session: aiohttp.ClientSession, url: str) -> Dict[str, Any]:
    async with session.get(url) as resp:
        resp.raise_for_status()
        return await resp.json()

# ------------------ PARSER ------------------

def parse_events(data: Dict[str, Any], league_id: int) -> List[Dict[str, Any]]:
    games = []

    # Extract season year from leagues node
    season_year = None
    leagues = data.get("leagues", [])
    if leagues:
        season_year = leagues[0].get("season", {}).get("year")

    for event in data.get("events", []):
        competition = event.get("competitions", [{}])[0]
        competitors = competition.get("competitors", [])
        if len(competitors) != 2:
            continue

        home = next(c for c in competitors if c.get("homeAway") == "home")
        away = next(c for c in competitors if c.get("homeAway") == "away")

        home_team = home.get("team", {}).get("displayName")
        away_team = away.get("team", {}).get("displayName")

        home_score = home.get("score")
        away_score = away.get("score")

        winner = None
        loser = None
        try:
            hs = float(home_score)
            as_ = float(away_score)
            if hs > as_:
                winner, loser = home_team, away_team
            elif as_ > hs:
                winner, loser = away_team, home_team
        except Exception:
            pass

        games.append({
            "date": event.get("date"),  # renamed here
            "home": home_team,
            "away": away_team,
            "homescore": home_score,
            "awayscore": away_score,
            "winner": winner,
            "loser": loser,
            "seasonyear": season_year,
            "leagueid": league_id,
        })

    return games

# ------------------ WORKER ------------------

async def fetch_league_date(session, sem, league_id, league_code, date_str):
    url = build_url(league_code, date_str)

    async with sem:  # Semaphore ensures max concurrency
        try:
            data = await fetch_scoreboard(session, url)
            return parse_events(data, league_id)
        except Exception as e:
            print(f"{date_str} | League {league_id} failed: {e}")
            return []

# ------------------ MAIN ASYNC ------------------

async def get_soccer_scores_range_async(start_date: str, end_date: str, concurrency: int = CONCURRENCY_LIMIT) -> pd.DataFrame:
    start_norm = normalize_date(start_date)
    end_norm = normalize_date(end_date)

    start_dt = datetime.strptime(start_norm, "%Y%m%d")
    end_dt = datetime.strptime(end_norm, "%Y%m%d")

    sem = asyncio.Semaphore(concurrency)
    tasks = []

    timeout = aiohttp.ClientTimeout(total=60)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        for single_date in daterange(start_dt, end_dt):
            date_str = single_date.strftime("%Y%m%d")
            for league_id in SOCCER_LEAGUES:
                _, league_code = list(SOCCER_LEAGUES[league_id].items())[0]
                tasks.append(fetch_league_date(session, sem, league_id, league_code, date_str))

        results = await asyncio.gather(*tasks)

    records = [item for sublist in results for item in sublist]
    df = pd.DataFrame(records)

    if not df.empty:
        # ---- CONVERT TYPES ----
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
        df["homescore"] = pd.to_numeric(df["homescore"], errors="coerce")
        df["awayscore"] = pd.to_numeric(df["awayscore"], errors="coerce")

        # ---- REORDER COLUMNS ----
        df = df[[
            "date",
            "home",
            "homescore",
            "away",
            "awayscore",
            "winner",
            "loser",
            "seasonyear",
            "leagueid"
        ]]

    return df

# ------------------ RUNNER ------------------

if __name__ == "__main__":
    df = asyncio.run(get_soccer_scores_range_async("2026-02-01", "2026-02-05"))
    print(df.head())
