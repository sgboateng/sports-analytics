# operations/shared.py
# Import Libraries
import pandas as pd
from datetime import timedelta, datetime

# Import Warnings
import warnings
warnings.filterwarnings("ignore")

# Import Services
from services.etl import ETLService

# Instantiate Services
etl_service = ETLService()


class SHAREDOperations():    

    # Get run dates
    def get_run_dates(self, query: str) -> tuple[str, str]:
        
        # Extract and parse max record date from MSSQL
        df = etl_service.extract(query)
        max_date = pd.to_datetime(df.at[0, 'MAX_DATE'])

        # Add one day to max record date
        start_date = (max_date + timedelta(days=1)).strftime('%Y-%m-%d')

        # Compute Today's date
        end_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')

        return start_date, end_date
    
    