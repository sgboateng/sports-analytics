# operations/soccer_archival.py
# Import Libraries
import asyncio
import aiohttp
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List

# Import Warnings
import warnings
warnings.filterwarnings("ignore")

# Import Configuations
from config import SOCCER_SCOREBOARD_API, CONCURRENT_REQUESTS, SOCCER_LEAGUES


class ARCHIVALOperations():
    
    # Normalize dates
    def normalize_date(self, date_str: str) -> str:
        
        for fmt in ("%Y%m%d", "%Y-%m-%d"):
            try:
                return datetime.strptime(date_str, fmt).strftime("%Y%m%d")
            
            except ValueError:
                continue
        
        raise ValueError("Date must be YYYYMMDD or YYYY-MM-DD")

    # Date range
    def daterange(self, start: datetime, end: datetime):
        
        for n in range((end - start).days + 1):
            yield start + timedelta(days=n)

    # Build URL string
    def build_url(self, league_code: str, date_str: str) -> str:
        
        return SOCCER_SCOREBOARD_API.format(league=league_code, date_str=date_str)

    # Asynchronised data fetch - HTTP
    async def fetch_scoreboard(self, session: aiohttp.ClientSession, url: str) -> Dict[str, Any]:
        async with session.get(url) as resp:
            resp.raise_for_status()
            return await resp.json()

    # Events Parser
    def parse_events(self, data: Dict[str, Any], league_id: int) -> List[Dict[str, Any]]:
        
        games = []

        # Extract Season Year from leagues node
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

    # Asynchronised data fetch -  WORKER
    async def fetch_league_date(self, session, sem, league_id, league_code, date_str):
        url = self.build_url(league_code, date_str)

        async with sem:  # Semaphore ensures max concurrency
            try:
                data = await self.fetch_scoreboard(session, url)
                return self.parse_events(data, league_id)
            
            except Exception as e:
                print(f"{date_str} | League {league_id} failed: {e}")
                return []

    # Asynchronised data fetch - MAIN
    async def get_soccer_scores_range_async(self, start_date: str, end_date: str, concurrency: int = CONCURRENT_REQUESTS) -> pd.DataFrame:
        start_norm = self.normalize_date(start_date)
        end_norm = self.normalize_date(end_date)

        start_dt = datetime.strptime(start_norm, "%Y%m%d")
        end_dt = datetime.strptime(end_norm, "%Y%m%d")

        sem = asyncio.Semaphore(concurrency)
        tasks = []

        timeout = aiohttp.ClientTimeout(total=60)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            for single_date in self.daterange(start_dt, end_dt):
                date_str = single_date.strftime("%Y%m%d")
                
                for league_id in SOCCER_LEAGUES:
                    _, league_code = list(SOCCER_LEAGUES[league_id].items())[0]
                    tasks.append(self.fetch_league_date(session, sem, league_id, league_code, date_str))

            results = await asyncio.gather(*tasks)

        records = [item for sublist in results for item in sublist]
        df = pd.DataFrame(records)

        if not df.empty:

            # Convert data types
            df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
            df["homescore"] = pd.to_numeric(df["homescore"], errors="coerce")
            df["awayscore"] = pd.to_numeric(df["awayscore"], errors="coerce")

            # Re-order Columns
            df = df[["date","home","homescore","away","awayscore","winner","loser","seasonyear","leagueid"]]

        return df

    # Get Soccer score
    def extract_scores(self, start_date, end_date) -> pd.DataFrame:

        return asyncio.run(self.get_soccer_scores_range_async(start_date, end_date))