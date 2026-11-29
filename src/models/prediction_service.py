import joblib
import pandas as pd
from pathlib import Path
from xgboost import XGBClassifier


class PredictionService:

    def __init__(self):

        model_dir = Path(__file__).resolve().parent
        project_root = model_dir.parent.parent

        # 1. Load Random Forest
        rf_artifact = joblib.load(
            model_dir / "rf_top3.joblib"
        )

        self.rf = rf_artifact["model"]
        self.features = rf_artifact["features"]
        self.train_medians = rf_artifact["train_medians"]
        self.fallbacks = rf_artifact["fallbacks"]

        # 2. Load XGBoost
        self.xgb = XGBClassifier()

        self.xgb.load_model(
            model_dir / "xgb_top3.json"
        )

        # 3. Load dataset
        self.data = pd.read_csv(
            project_root / "data/processed/f1_dataset_final.csv"
        )
        self.preview_path = project_root / "data/processed/upcoming_race_features.csv"

    def get_race_data(self, race_id):

        race_data = self.data[
            self.data["race_id"] == race_id
        ].copy()

        if race_data.empty and self.preview_path.is_file():
            preview = pd.read_csv(self.preview_path)
            race_data = preview.loc[preview["race_id"].eq(race_id)].copy()

        if race_data.empty:
            raise ValueError("Race not found")

        return race_data

    def preprocess_rf(self, race_data):

        X = race_data[self.features].copy()

        # Apply fallback rules
        for target, source in self.fallbacks.items():
            X[target] = X[target].fillna(X[source])

        # Fill remaining missing values
        X = X.fillna(self.train_medians)

        return X

    def preprocess_xgb(self, race_data):

        features = self.xgb.get_booster().feature_names

        if features is None:
            raise ValueError("XGBoost feature names are missing")

        X = race_data[features].copy()

        return X

    def predict(self, race_id, model="random_forest"):

        race_data = self.get_race_data(race_id)

        if model == "random_forest":

            X = self.preprocess_rf(race_data)
            probabilities = self.rf.predict_proba(X)[:, 1]

        elif model == "xgboost":

            X = self.preprocess_xgb(race_data)
            probabilities = self.xgb.predict_proba(X)[:, 1]

        else:
            raise ValueError("Unknown model")

        results = race_data[
            ["race_id", "driver_id", "constructor_id"]
        ].copy()

        results["proba_top3"] = probabilities

        results = results.sort_values(
            "proba_top3",
            ascending=False
        ).reset_index(drop=True)

        return results.to_dict(orient="records")
