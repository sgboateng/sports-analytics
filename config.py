# config.py
# Import Libraries
import os
import json
from dotenv import load_dotenv

# Import Warnings
import warnings
warnings.filterwarnings('ignore')

load_dotenv()

# Excel file path
PATH = os.getenv("PATH")

# Log file
LOG_FILE = os.getenv("LOG_FILE")

# ESPN API URLs
SOCCER_SCOREBOARD_API = os.getenv("SOCCER_SCOREBOARD_API")
NBA_SCOREBOARD_API = os.getenv("NBA_SCOREBOARD_API")

# Soccer Leagues
SOCCER_LEAGUES = json.loads(os.getenv("SOCCER_LEAGUES"))

# Concurrent Requests
CONCURRENT_REQUESTS = int(os.getenv("CONCURRENT_REQUESTS", 20))

# Database connection details
driver = os.getenv("DB_DRIVER")
server = os.getenv("DB_SERVER")
database = os.getenv("DB_NAME")
username = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")

# MSSQL connection string
connection_string = (
    f"DRIVER={{{driver}}};"
    f"SERVER={server};"
    f"DATABASE={database};"
    f"UID={username};"
    f"PWD={password}"
)

# Table names
TABLE_NAMES = os.getenv("TABLE_NAMES","").split(",")

# SQL queries
SOCCER_MAX_RECORD_DATE = os.getenv("SOCCER_MAX_RECORD_DATE")
NBA_MAX_RECORD_DATE = os.getenv("NBA_MAX_RECORD_DATE")