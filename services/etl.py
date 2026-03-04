# services/etl.py
# Import Libraries
import pandas as pd
import os
from contextlib import contextmanager

import warnings
warnings.filterwarnings('ignore')

# Import Logger
from utils.logger import Logger

# Import References
from db.sports_analytics_db import db_connection

# Instantiate Logger
msg_logger = Logger()


class ETLService():

    # Context manager to safely change working directory
    @contextmanager
    def change_directory(self, path: str):

        # Get current working directory
        original_dir = os.getcwd()

        # Change working directory
        os.chdir(path)

        try:
            yield
        finally:
            os.chdir(original_dir)

    # Extract data from MSSQL
    def extract(self, query: str) -> pd.DataFrame:

        try:
            # Read data from SQL into Pandas dataframe
            df = pd.read_sql_query(query, db_connection())
            return df
    
        except Exception as error:
            error_message = f"Error extracting data from MSSQL: {error}"
            msg_logger.log('ERROR', error_message)
            print(error_message)

            return pd.DataFrame()  # Return empty DataFrame on failure

    # Load data to MSSQL database
    def load(self, data_frame: pd.DataFrame, destination: str) -> None:

        try:        
            # Insert Pandas dataframe into SQL DB
            # NB: replace: drops the table before inserting new values || append: inserts new values to the existing table
            data_frame.to_sql(destination, schema='dbo', con=db_connection(), chunksize=5000, index=False, if_exists='append')

        except Exception as error:
            print(error + '\n')