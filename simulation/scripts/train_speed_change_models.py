import pandas as pd
import numpy as np

from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parents[2]

TRAIN_FILE = ROOT / "simulation/outputs/model_training_dataset.csv"
FULL_FILE = ROOT / "simulation/outputs/ai_training_dataset_with_roads.csv"

METRICS_FILE = ROOT / "simulation/outputs/speed_change_metrics.csv"
NORMAL_FILE = ROOT / "simulation/outputs/speed_change_predictions.csv"
STRESS_FILE = ROOT / "simulation/outputs/speed_change_stress_predictions.csv"

NUMERIC_FEATURES = [
    "demand_increase_pct",
    "baseline_speed",
    "baseline_density",
    "baseline_flow",
    "baseline_occupancy",
    "baseline_timeLoss",
    "baseline_waitingTime",
    "baseline_traveltime",
    "baseline_speedRelative",
    "lane_count",
    "length_m",
    "speed_limit_mps",
    "priority",
    "short_edge_flag",
]

CATEGORICAL_FEATURES = ["road_type"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

TARGET = "speed_change"


def make_pipeline(model):
    numeric = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    preprocessing = ColumnTransformer([
        ("numeric", numeric, NUMERIC_FEATURES),
        ("categorical", categorical, CATEGORICAL_FEATURES),
    ])

    return Pipeline([
        ("preprocessing", preprocessing),
        ("model", model),
    ])


def metrics(actual, predicted):
    return {
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": np.sqrt(mean_squared_error(actual, predicted)),
        "R2": r2_score(actual, predicted),
    }


def main():
    df = pd.read_csv(TRAIN_FILE)
    full = pd.read_csv(FULL_FILE)

    stress = full[
        full["demand_increase_pct"] == 90
    ].copy()

    for data in [df, stress]:
        data["short_edge_flag"] = (
            data["length_m"] < 1
        ).astype(int)

        data[TARGET] = (
            data["scenario_speed"] - data["baseline_speed"]
        )

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.20,
        random_state=42,
    )

    train_idx, test_idx = next(
        splitter.split(df, groups=df["edge_id"])
    )

    train = df.iloc[train_idx].copy()
    test = df.iloc[test_idx].copy()

    test_roads = set(test["edge_id"])

    stress_test = stress[
        stress["edge_id"].isin(test_roads)
    ].copy()

    models = {
        "Linear Regression": LinearRegression(),

        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),

        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=150,
            learning_rate=0.05,
            max_depth=2,
            random_state=42,
        ),
    }

    results = []
    normal_predictions = []
    stress_predictions = []

    # Zero-change reference predictor.
    for label, data, evaluation in [
        ("Normal Test", test, "Normal Test"),
        ("90% Stress Test", stress_test, "90% Stress Test"),
    ]:
        reference = np.zeros(len(data))

        results.append({
            "model": "Zero Change Predictor",
            "evaluation": evaluation,
            **metrics(data[TARGET], reference),
        })

    for name, model in models.items():
        pipeline = make_pipeline(model)

        pipeline.fit(
            train[FEATURES],
            train[TARGET],
        )

        normal_pred = pipeline.predict(test[FEATURES])

        results.append({
            "model": name,
            "evaluation": "Normal Test",
            **metrics(test[TARGET], normal_pred),
        })

        normal_output = test[
            ["edge_id", "demand_increase_pct"]
        ].copy()

        normal_output["model"] = name
        normal_output["actual_speed_change"] = test[TARGET].values
        normal_output["predicted_speed_change"] = normal_pred

        normal_predictions.append(normal_output)

        stress_pred = pipeline.predict(
            stress_test[FEATURES]
        )

        results.append({
            "model": name,
            "evaluation": "90% Stress Test",
            **metrics(stress_test[TARGET], stress_pred),
        })

        stress_output = stress_test[
            ["edge_id", "demand_increase_pct"]
        ].copy()

        stress_output["model"] = name
        stress_output["actual_speed_change"] = stress_test[TARGET].values
        stress_output["predicted_speed_change"] = stress_pred

        stress_predictions.append(stress_output)

    results_df = pd.DataFrame(results)

    results_df.to_csv(METRICS_FILE, index=False)

    pd.concat(normal_predictions).to_csv(
        NORMAL_FILE,
        index=False,
    )

    pd.concat(stress_predictions).to_csv(
        STRESS_FILE,
        index=False,
    )

    print("========== SPEED CHANGE EXPERIMENT ==========")
    print("Training roads:", train["edge_id"].nunique())
    print("Testing roads:", test["edge_id"].nunique())
    print("Normal test observations:", len(test))
    print("Stress test observations:", len(stress_test))

    print("\n========== RESULTS ==========")
    print(results_df.round(4).to_string(index=False))

    print("\nSaved files:")
    print(METRICS_FILE)
    print(NORMAL_FILE)
    print(STRESS_FILE)


if __name__ == "__main__":
    main()
