# services/soccer_archival.py
# Import Operations
from operations.soccer_archival import ARCHIVALOperations
from operations.shared import SHAREDOperations

# Import Services
from services.etl import ETLService

# Import Utils
from utils.logger import Logger

# Import Configuations
from config import TABLE_NAMES
from config import SOCCER_MAX_RECORD_DATE

# Instantiate Operations
archival_ops = ARCHIVALOperations()
shared_ops = SHAREDOperations()

# Instantiate Services
etl_service = ETLService()

# Instantiate Utils
msg_logger = Logger()


class SOCCERARCHIVALService():

    # Archival service
    def web_extractor_service(self) -> None:

        # Get Start & End dates
        # start_date, end_date = "2025-10-01", "2025-10-15"
        start_date, end_date = shared_ops.get_run_dates(SOCCER_MAX_RECORD_DATE)

        # Extract Soccer scores
        df_scores = archival_ops.extract_scores(start_date, end_date)

        # Check if data frame has records
        if len(df_scores) > 0:
            
            # Load data to MSSQL database
            etl_service.load(df_scores, TABLE_NAMES[0])

            # Load data to MS Excel file            
            # df_scores.to_excel(f"Soccer Scores - {start_date} - {end_date}.xlsx", index=False)

            # Check first N records
            print(df_scores.head(10))

            message = f'Soccer scores successfully extracted, total records: {len(df_scores):,}'
            print('\n', message)
            msg_logger.log('INFO', message)
