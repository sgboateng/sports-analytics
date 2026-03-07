# services/nba_archival.py
# Import Operations
from operations.nba_archival import ARCHIVALOperations
from operations.shared import SHAREDOperations

# Import Services
from services.etl import ETLService

# Import Utils
from utils.logger import Logger

# Import Configuations
from config import TABLE_NAMES
from config import NBA_MAX_RECORD_DATE

# Instantiate Operations
archival_ops = ARCHIVALOperations()
shared_ops = SHAREDOperations()

# Instantiate Services
etl_service = ETLService()

# Instantiate Utils
msg_logger = Logger()


class NBAARCHIVALService():

    # Archival Service
    def web_extractor_service(self) -> None:

        # Get Start & End dates
        start_date, end_date = shared_ops.get_run_dates(NBA_MAX_RECORD_DATE)
        # start_date, end_date = "2025-10-01", "2025-10-15"

        # Extract Soccer scores
        df_scores = archival_ops.extract_scores(start_date, end_date)

        # Check if data frame has records
        if len(df_scores) > 0:
            
            # Load data to MSSQL database
            etl_service.load(df_scores, TABLE_NAMES[1])

            # Load data to MS Excel file            
            # df_scores.to_excel(f"NBA Scores - {start_date} - {end_date}.xlsx", index=False)

            # Check first N records
            print(df_scores.head(10))

            message = f"NBA scores successfully extracted, total records: {len(df_scores):,}"
            print()
            print(message)
            msg_logger.log('INFO', message)
