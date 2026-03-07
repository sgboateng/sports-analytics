# operations/web_extractor.py
# Import Libraries
import requests
import re
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine
from urllib.parse import urljoin


# ---------------- CONFIG ---------------- #

featured_leagues = {
    'england': 'English Premier League',
    'italy': 'Italian Serie A',
    'spain': 'Spanish LaLiga',
    'france': 'France Ligue 1',
    'germany': 'Germany Bundesliga'
}

international_leagues = {
    'cleague': 'Champions League',
    'uefa': 'Europa League',
    'uefaconference': 'Conference League',
    'copalibertadores': 'Copa Libertadores',
    'copasudamericana': 'Copa Sudamericana',
    'afcchamp': 'AFC Champions League'
}

FEATURED_BASE_URL = "https://www.soccerstats.com/results.asp?league={league}&pmtype=bydate"
INTERNATIONAL_BASE_URL = "https://www.soccerstats.com/leagueview.asp?league={league}&pmtype=bydate"

leagues_map = {
    'English Premier League': 1,
    'Italian Serie A': 2,
    'Spanish LaLiga': 3,
    'France Ligue 1': 4,
    'Germany Bundesliga': 5,
    'Champions League': 6,
    'Europa League': 7,
    'Conference League': 8,
    'Copa Libertadores': 9,
    'Copa Sudamericana': 10,
    'AFC Champions League': 11
}


# ---------------- HELPERS ---------------- #

def fetch_html(url: str) -> BeautifulSoup:
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=30)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")


def resolve_season_year(date_str: str):
    if not date_str:
        return None

    date_str = date_str.replace("\xa0", " ").strip()
    parts = date_str.split()

    if len(parts) >= 3:
        clean = " ".join(parts[1:3])
    elif len(parts) >= 2:
        clean = " ".join(parts[:2])
    else:
        return None

    try:
        tmp = datetime.strptime(f"{clean} 2000", "%d %b %Y")
    except ValueError:
        return None

    today = datetime.today()

    if tmp.month >= 8:
        year = today.year if today.month >= 8 else today.year - 1
    else:
        year = today.year if today.month < 8 else today.year + 1

    try:
        return datetime.strptime(f"{clean} {year}", "%d %b %Y")
    except ValueError:
        return None


# ---------------- ROW FILTER ---------------- #

def get_match_rows(soup: BeautifulSoup):
    valid = []

    for row in soup.find_all("tr"):
        tds = row.find_all("td")
        if len(tds) < 3:
            continue

        text = row.get_text(" ", strip=True)

        if not re.search(r"\b\d+\s*:\s*\d+\b", text):
            continue

        if re.search(r"\(\d+\)", text):
            continue

        if "-----" in text:
            continue

        valid.append(row)

    return valid


# ---------------- EXTRACTION ---------------- #

def extract_match_row(row):
    tds = row.find_all("td")
    texts = [td.get_text(" ", strip=True) for td in tds]

    joined = " ".join(texts)

    m = re.search(r"(\d+)\s*:\s*(\d+)", joined)
    if not m:
        return None

    home_score = int(m.group(1))
    away_score = int(m.group(2))

    team_text = None
    for t in texts:
        if " - " in t and len(t) < 80:
            team_text = t
            break

    if not team_text:
        if len(texts) >= 4:
            team_text = f"{texts[1]} - {texts[3]}"
        else:
            return None

    home, away = [x.strip() for x in team_text.split(" - ", 1)]

    if not re.search(r"[A-Za-z]", home):
        return None
    if not re.search(r"[A-Za-z]", away):
        return None

    if re.search(r"\d+-\d+", home) or re.search(r"\d+-\d+", away):
        return None

    raw_date = texts[0]
    match_date = resolve_season_year(raw_date)

    return {
        "date": match_date,
        "home": home,
        "away": away,
        "home_score": home_score,
        "away_score": away_score
    }


# ---------------- SCRAPER ---------------- #

def scrape_league(code: str, name: str, base_url: str):
    start_url = base_url.format(league=code)
    soup = fetch_html(start_url)

    links = {start_url}

    for a in soup.select("a[href]"):
        href = a["href"]
        if "pmtype=bydate" in href and code in href:
            links.add(urljoin("https://www.soccerstats.com/", href))

    print(f"{name} -> pages: {len(links)}")

    matches = []

    for url in sorted(links):
        soup = fetch_html(url)
        rows = get_match_rows(soup)

        for row in rows:
            rec = extract_match_row(row)
            if rec:
                rec["league"] = name
                matches.append(rec)

    df = pd.DataFrame(matches)
    if not df.empty:
        df = df.drop_duplicates(subset=["date", "home", "away"])

    print(f"{name} -> matches: {len(df)}")

    return df.to_dict("records")


def scrape_multiple_leagues(featured: dict, international: dict):
    all_matches = []

    for code, name in featured.items():
        all_matches.extend(scrape_league(code, name, FEATURED_BASE_URL))

    for code, name in international.items():
        all_matches.extend(scrape_league(code, name, INTERNATIONAL_BASE_URL))

    return all_matches


# ---------------- DATABASE ---------------- #

def load_to_mssql(df: pd.DataFrame, server, database, table, user, password):
    conn = f"mssql+pyodbc://{user}:{password}@{server}/{database}?driver=ODBC+Driver+18+for+SQL+Server"
    engine = create_engine(conn, fast_executemany=True)
    df.to_sql(table, engine, if_exists="append", index=False)
    print(f"Inserted {len(df)} rows into {table}")


# ---------------- RUN ---------------- #

def main(start_date: datetime):
    today = pd.Timestamp.today().normalize()

    matches = scrape_multiple_leagues(featured_leagues, international_leagues)
    df = pd.DataFrame(matches)

    df = df[df["date"].notna()]
    df = df[(df["date"] >= start_date) & (df["date"] < today)]

    df["league"] = df["league"].map(leagues_map)

    df = df.sort_values("date").reset_index(drop=True)

    print("\nFINAL ROWS:", len(df))
    print(df.head(20))

    return df


if __name__ == "__main__":
    start_date = datetime(2024, 8, 1)
    df = main(start_date)

    # Optional MSSQL load
    # load_to_mssql(df, "SERVER", "DB", "TABLE", "USER", "PASSWORD")
