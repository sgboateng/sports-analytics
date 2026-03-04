# services/predictor.py
# Import Libraries
import pandas as pd

# Import Warnings
import warnings
warnings.filterwarnings("ignore")

# Import Operations
from operations.predictor import PREDICTOROperations

# Import Utils
from utils.logger import Logger

# Instantiate Operations
predictor_ops = PREDICTOROperations()

# Instantiate Utils
msg_logger = Logger()


class PREDICTORService():

    # Predictor service
    def run_forecasting_pipeline(self, winning_tickets) -> pd.DataFrame:
        
        winning_tickets_reshaped = predictor_ops.reshape_data(winning_tickets) # Re-shape winning tickets
        winning_tickets_engineered = predictor_ops.engineer_features(winning_tickets_reshaped)
        last_date, next_day, next_dow = predictor_ops.get_next_day_info(winning_tickets) # Get information on next day
        active_meters = predictor_ops.get_active_meters(winning_tickets, next_dow) # Get list of active meters
        models, metrics = predictor_ops.train_models(winning_tickets_engineered)

        """
        # Print model evaluation metrics
        print("\n📈 Model Evaluation Metrics:")
        
        # Loop through metrics and print metrics
        for slot, scores in metrics.items():            
            print(f"\n🔹 {slot}")
            
            for name, value in scores.items():
                print(f"   {name}: {value:.2f}")
        """

        # Make predictions for next day
        predicted_winning_tickets = predictor_ops.predict_next_day(models, winning_tickets_engineered, last_date, next_dow, active_meters)
        
        # Format predictions
        predicted_winning_tickets_final = predictor_ops.format_output(predicted_winning_tickets, next_day)

        # Check object type
        # print(type(predicted_winning_tickets_final))

        message = f'Total records - LGBM Regressor: {len(predicted_winning_tickets):,}'
        print(message,'\n')
        msg_logger.log('INFO', message)

        # Check first N records
        print(predicted_winning_tickets_final.head(10),'\n')
        
        return predicted_winning_tickets_final