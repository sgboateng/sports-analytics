# operations/nba_archival.py
# Import Libraries
import asyncio
import aiohttp
import pandas as pd
from datetime import datetime, timedelta

# Import Warnings
import warnings
warnings.filterwarnings("ignore")

# Import Services
from services.etl import ETLService

# Import Utils
from utils.logger import Logger

# Import Configuations
from config import NBA_SCOREBOARD_API, CONCURRENT_REQUESTS

# Instantiate Services
etl_service = ETLService()

# Instantiate Utils
msg_logger = Logger()


class ARCHIVALOperations():

    # Global dictionaries for IDs
    global league_dict 
    league_dict = {}
    
    global next_league_id
    next_league_id = 1

    global season_dict
    season_dict = {}
    
    global next_season_id
    next_season_id = 1

    # Build URL string
    def build_scoreboard_url(self, date_str: str) -> str:
        
        return NBA_SCOREBOARD_API.format(date_str=date_str)
    
    # Async Fetch with Semaphore
    async def fetch_scoreboard_json(self, session: aiohttp.ClientSession, url: str) -> dict:
        async with asyncio.Semaphore(CONCURRENT_REQUESTS):
            async with session.get(url) as response:
                response.raise_for_status()
                return await response.json()

    # Parse Games
    def parse_games(self, data: dict) -> list[dict]:
        
        global next_league_id, next_season_id
        games = []

        for event in data.get("events", []):
            competition = event["competitions"][0]

            # Season info
            season = event.get("season", {})
            season_year = season.get("year")

            # League info (default NBA)
            leagues = event.get("leagues", [])
            league_name = leagues[0]["name"] if leagues else "NBA"

            # Assign LeagueID
            if league_name not in league_dict:
                league_dict[league_name] = next_league_id
                next_league_id += 1
            league_id = league_dict[league_name]

            # Assign SeasonID
            season_key = (season_year, league_id)
            if season_key not in season_dict:
                season_dict[season_key] = next_season_id
                next_season_id += 1
            season_id = season_dict[season_key]

            game = {
                "season_year": season_year,
                "season_id": season_id,
                "league_id": league_id,
                "home": {},
                "away": {}
            }

            for team in competition["competitors"]:
                linescores = [q["value"] for q in team.get("linescores", [])]
                quarters = linescores[:4]
                ot_scores = linescores[4:]

                team_data = {
                    "name": team["team"]["displayName"],
                    "final_score": int(team["score"]) if team.get("score") else None,
                    "quarters": quarters,
                    "ot_scores": ot_scores,
                    "winner": team.get("winner", False)
                }

                if team["homeAway"] == "home":
                    game["home"] = team_data
                else:
                    game["away"] = team_data

            games.append(game)

        return games

    # Format Games
    def format_games_wide(self, games: list[dict], game_date: str) -> list[dict]:
        
        rows = []

        for g in games:
            home_q = g["home"]["quarters"] + [None] * 4
            away_q = g["away"]["quarters"] + [None] * 4

            home_ot = g["home"]["ot_scores"] + [None] * 3
            away_ot = g["away"]["ot_scores"] + [None] * 3

            winner = g["home"]["name"] if g["home"]["winner"] else g["away"]["name"]
            loser = g["away"]["name"] if g["home"]["winner"] else g["home"]["name"]

            row = {
                "Date": game_date,
                "Home": g["home"]["name"],
                "HomeScoreQ1": home_q[0],
                "HomeScoreQ2": home_q[1],
                "HomeScoreQ3": home_q[2],
                "HomeScoreQ4": home_q[3],
                "HomeTotalScore": g["home"]["final_score"],
                "HomeOT1": home_ot[0],
                "HomeOT2": home_ot[1],
                "HomeOT3": home_ot[2],

                "Away": g["away"]["name"],
                "AwayScoreQ1": away_q[0],
                "AwayScoreQ2": away_q[1],
                "AwayScoreQ3": away_q[2],
                "AwayScoreQ4": away_q[3],
                "AwayTotalScore": g["away"]["final_score"],
                "AwayOT1": away_ot[0],
                "AwayOT2": away_ot[1],
                "AwayOT3": away_ot[2],

                "Winner": winner,
                "Loser": loser,

                "SeasonYear": g["season_year"],
                "SeasonID": g["season_id"],
                "LeagueID": g["league_id"]
            }

            rows.append(row)

        return rows
    
    # Convert to DataFrame
    def to_dataframe(self, rows: list[dict]) -> pd.DataFrame:
        
        df = pd.DataFrame(rows)

        score_columns = [
            "HomeScoreQ1","HomeScoreQ2","HomeScoreQ3","HomeScoreQ4","HomeTotalScore",
            "AwayScoreQ1","AwayScoreQ2","AwayScoreQ3","AwayScoreQ4","AwayTotalScore",
            "HomeOT1","HomeOT2","HomeOT3",
            "AwayOT1","AwayOT2","AwayOT3"
        ]

        for col in score_columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype("Int64")

        df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")

        # Remove underscores from column names
        df.columns = [col.replace("_", "") for col in df.columns]

        return df
    
    # Async Date Range Scraper
    async def scrape_date_range_async(self, start_date: str, end_date: str) -> pd.DataFrame:
        
        # Format dates
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")

        dates = []
        current = start_dt
        while current <= end_dt:
            dates.append(current)
            current += timedelta(days=1)

        async with aiohttp.ClientSession(headers={"User-Agent": "Mozilla/5.0"}) as session:
            tasks = []
            for d in dates:
                date_code = d.strftime("%Y%m%d")
                url = self.build_scoreboard_url(date_code)
                tasks.append(self.fetch_scoreboard_json(session, url))

            responses = await asyncio.gather(*tasks, return_exceptions=True)

        all_rows = []

        for d, data in zip(dates, responses):
            if isinstance(data, Exception):
                print(f"Failed {d.date()}: {data}")
                continue

            games = self.parse_games(data)
            rows = self.format_games_wide(games, d.strftime("%Y-%m-%d"))
            all_rows.extend(rows)

        return self.to_dataframe(all_rows)
    
    # Get Soccer score
    def extract_scores(self, start_date, end_date) -> pd.DataFrame:

        return asyncio.run(self.scrape_date_range_async(start_date, end_date))