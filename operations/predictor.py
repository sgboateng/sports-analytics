# operations/predictor.py
# Import Libraries
import pandas as pd
import numpy as np
from datetime import timedelta, datetime
from typing import Tuple, List, Dict
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# Import Warnings
import warnings
warnings.filterwarnings("ignore")

# Import Services
from services.etl import ETLService

# Import Configuations
from config import TABLE_NAMES

# Instantiate Services
etl_service = ETLService()


class PREDICTOROperations():

    # Feature engineering
    def engineer_features(self, winning_tickets) -> pd.DataFrame:
        
        # Engineer columns in dataframe    
        winning_tickets["READING_CLEAN"] = winning_tickets.groupby(["METER_ID", "READING_SLOT"])["READING"].transform(
        lambda x: x.clip(lower=x.quantile(0.05), upper=x.quantile(0.95)))

        winning_tickets["READING_NORM"] = winning_tickets.groupby("METER_ID")["READING_CLEAN"].transform(
        lambda x: (x - x.mean()) / (x.std() + 1e-6))

        winning_tickets.sort_values(["METER_ID", "READING_SLOT", "DATE"], inplace=True)
        winning_tickets["READING_LAG1"] = winning_tickets.groupby(["METER_ID", "READING_SLOT"])["READING_NORM"].shift(1)
        winning_tickets["READING_LAG7"] = winning_tickets.groupby(["METER_ID", "READING_SLOT"])["READING_NORM"].shift(7)
        winning_tickets["ROLL_MEAN_3"] = winning_tickets.groupby(["METER_ID", "READING_SLOT"])["READING_NORM"].transform(lambda x: x.rolling(3).mean())
        winning_tickets["ROLL_STD_3"] = winning_tickets.groupby(["METER_ID", "READING_SLOT"])["READING_NORM"].transform(lambda x: x.rolling(3).std())
        
        return winning_tickets.dropna()

    # Re-shape winning tickets
    def reshape_data(self, winning_tickets) -> pd.DataFrame:
        
        # Convert from "wide" format to "long" format - "unpivoting/reshaping"
        df_winning_tickets_long = winning_tickets.melt(
            id_vars=["METER_ID", "DATE", "DAY_OF_WEEK"],
            value_vars=["FIRST_READING", "SECOND_READING", "THIRD_READING", "FOURTH_READING", "FIFTH_READING"],
            var_name="READING_SLOT",
            value_name="READING"
        )

        # return self.engineer_features(df_winning_tickets_long)
        return df_winning_tickets_long

    # Get information on next day
    def get_next_day_info(self, winning_tickets) -> Tuple[datetime, datetime, int]:

        last_date = winning_tickets["DATE"].max() # Last date in dataframe
        next_day = last_date + timedelta(days=1) # Add one day to last date
        next_dow = next_day.dayofweek # Get day of week

        return last_date, next_day, next_dow

    # Get list of active meters
    def get_active_meters(self, winning_tickets: pd.DataFrame, next_dow: int) -> List[int]:
    
        activity_map = winning_tickets.groupby(["METER_ID", "DAY_OF_WEEK"]).size().unstack(fill_value=0)
        active_meters = activity_map.index[activity_map[next_dow] > 0].tolist()
        
        return active_meters
    
    # Forecasting model with evaluation
    def train_models(self, winning_tickets: pd.DataFrame) -> Tuple[Dict[str, lgb.LGBMRegressor], Dict[str, Dict[str, float]]]:
        
        models = {}
        metrics = {}

        slot_features = {
            "FIRST_READING": ["DAY_OF_WEEK", "READING_LAG1", "METER_ID"],
            "SECOND_READING": ["DAY_OF_WEEK", "ROLL_MEAN_3", "METER_ID"],
            "THIRD_READING": ["DAY_OF_WEEK", "READING_LAG1", "ROLL_MEAN_3", "METER_ID"],
            "FOURTH_READING": ["DAY_OF_WEEK", "READING_LAG7", "ROLL_STD_3", "METER_ID"],
            "FIFTH_READING": ["DAY_OF_WEEK", "READING_LAG1", "READING_LAG7", "ROLL_MEAN_3", "ROLL_STD_3", "METER_ID"]
        }

        winning_tickets["METER_ID"] = winning_tickets["METER_ID"].astype("category")

        for slot in winning_tickets["READING_SLOT"].unique():
            
            slot_df = winning_tickets[winning_tickets["READING_SLOT"] == slot]
            features = slot_features.get(slot, ["DAY_OF_WEEK", "READING_LAG1", "METER_ID"])
            
            X = slot_df[features]
            y = slot_df["READING_NORM"]

            if X.empty or y.empty:
                # print(f"⚠️ Skipping training for {slot}: insufficient data.")
                continue

            model = lgb.LGBMRegressor(verbose=-1)
            model.fit(X, y)
            models[slot] = model

            X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)
            
            y_pred = model.predict(X_val)
            
            metrics[slot] = {
                "MAE": mean_absolute_error(y_val, y_pred),
                "RMSE": np.sqrt(mean_squared_error(y_val, y_pred)),
                "R2": r2_score(y_val, y_pred)
            }

        return models, metrics
    
    # Predict next day winning tickets
    def predict_next_day(self, models: Dict[str, lgb.LGBMRegressor], winning_tickets: pd.DataFrame, last_date: datetime, 
                         next_dow: int, active_meters: List[int]) -> pd.DataFrame:
        
        # Create empty list for predictions
        predictions = []
        
        # print(f"\n📅 Last date in dataset: {last_date.strftime('%Y-%m-%d')}")
        # print(f"📊 Total rows available for feature extraction: {len(df_model)}")

        for slot in winning_tickets["READING_SLOT"].unique():
            slot_df = winning_tickets[winning_tickets["READING_SLOT"] == slot]
            slot_df = slot_df[slot_df["METER_ID"].isin(active_meters)]
            slot_df = slot_df.sort_values("DATE").groupby("METER_ID").tail(1)

            if slot_df.empty:
                # print(f"⚠️ Skipping prediction for {slot}: no usable data.")
                continue

            features = models[slot].feature_name_
            if not features:
                # print(f"⚠️ Skipping prediction for {slot}: model has no feature names.")
                continue

            X_next = slot_df[features].copy()
            X_next["DAY_OF_WEEK"] = next_dow

            # print(f"\n🔍 Predicting {slot}")
            # print(f"📐 Features used: {features}")
            # print(f"📊 Feature values:\n{X_next}")

            if X_next.isnull().any().any():
                # print(f"⚠️ Missing values detected in features for {slot}. Filling with 0.")
                X_next = X_next.fillna(0)

            preds = models[slot].predict(X_next)

            means = slot_df.groupby("METER_ID")["READING_CLEAN"].transform("mean").fillna(0)
            stds = slot_df.groupby("METER_ID")["READING_CLEAN"].transform("std").replace(0, 1e-6).fillna(1e-6)

            denorm_preds = (preds * stds) + means
            denorm_preds = np.nan_to_num(denorm_preds, nan=0, posinf=100, neginf=0)

            slot_df["PREDICTED_READING"] = np.round(denorm_preds).astype(int)
            slot_df["READING_SLOT"] = slot
            predictions.append(slot_df[["METER_ID", "READING_SLOT", "PREDICTED_READING"]])

        if predictions:
            return pd.concat(predictions)
        else:
            # print("⚠️ No predictions were generated for any slot.")
            return pd.DataFrame(columns=["METER_ID", "READING_SLOT", "PREDICTED_READING"])
    
    # Format predicted tickets
    def format_output(self, predicted_tickets: pd.DataFrame, next_day: datetime) -> pd.DataFrame:
        
        if predicted_tickets.empty:
            return pd.DataFrame(columns=["METER_ID", "DATE", "READING_1", "READING_2", "READING_3", "READING_4", "READING_5"])

        final_df = predicted_tickets.pivot(index="METER_ID", columns="READING_SLOT", values="PREDICTED_READING").reset_index()
        
        final_df["DATE"] = next_day.strftime("%Y-%m-%d")
        
        final_df.columns.name = None
        
        final_df = final_df.rename(columns={
            "METER_ID": "RAFFLE",
            "FIRST_READING": "FIRSTDRAW",
            "SECOND_READING": "SECONDDRAW",
            "THIRD_READING": "THIRDDRAW",
            "FOURTH_READING": "FOURTHDRAW",
            "FIFTH_READING": "FIFTHDRAW"
        })

        # Re-arrange columns
        final_df = final_df[["DATE", "FIRSTDRAW", "SECONDDRAW", "THIRDDRAW", "FOURTHDRAW", "FIFTHDRAW", "RAFFLE"]]

        # Save to MSSQL DB
        # etl_service.load(final_df, TABLE_NAMES[1])

        return final_df