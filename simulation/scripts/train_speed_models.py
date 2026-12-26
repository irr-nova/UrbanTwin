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

METRICS_FILE = ROOT / "simulation/outputs/model_evaluation_metrics.csv"
NORMAL_PREDICTIONS_FILE = ROOT / "simulation/outputs/model_test_predictions.csv"
STRESS_PREDICTIONS_FILE = ROOT / "simulation/outputs/stress_test_predictions.csv"

TARGET = "scenario_speed"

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


def make_pipeline(model):
    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    preprocessing = ColumnTransformer([
        ("numeric", numeric_pipeline, NUMERIC_FEATURES),
        ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
    ])

    return Pipeline([
        ("preprocessing", preprocessing),
        ("model", model),
    ])


def calculate_metrics(actual, predicted):
    return {
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": np.sqrt(mean_squared_error(actual, predicted)),
        "R2": r2_score(actual, predicted),
    }


def main():
    train_df = pd.read_csv(TRAIN_FILE)
    full_df = pd.read_csv(FULL_FILE)

    # Keep only the 90% scenario for the separate stress test.
    stress_df = full_df[
        full_df["demand_increase_pct"] == 90
    ].copy()

    train_df["short_edge_flag"] = (
        train_df["length_m"] < 1
    ).astype(int)

    stress_df["short_edge_flag"] = (
        stress_df["length_m"] < 1
    ).astype(int)

    # Split by road ID so no road appears in both sets.
    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.20,
        random_state=42,
    )

    train_idx, test_idx = next(
        splitter.split(
            train_df,
            groups=train_df["edge_id"],
        )
    )

    development_train = train_df.iloc[train_idx].copy()
    development_test = train_df.iloc[test_idx].copy()

    train_road_ids = set(development_train["edge_id"])
    test_road_ids = set(development_test["edge_id"])

    # Stress-test only on the same held-out roads.
    stress_test = stress_df[
        stress_df["edge_id"].isin(test_road_ids)
    ].copy()

    X_train = development_train[FEATURES]
    y_train = development_train[TARGET]

    X_test = development_test[FEATURES]
    y_test = development_test[TARGET]

    models = {
        "Linear Regression": LinearRegression(),

        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            random_state=42,
            min_samples_leaf=2,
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

    print("========== GROUPED DATA SPLIT ==========")
    print("Training roads:", len(train_road_ids))
    print("Testing roads:", len(test_road_ids))
    print("Training observations:", len(development_train))
    print("Testing observations:", len(development_test))
    print("Stress-test observations:", len(stress_test))

    # Simple reference: predict baseline speed.
    baseline_normal = calculate_metrics(
        y_test,
        development_test["baseline_speed"],
    )

    results.append({
        "model": "Baseline Speed Predictor",
        "evaluation": "Normal Test",
        **baseline_normal,
    })

    baseline_stress = calculate_metrics(
        stress_test[TARGET],
        stress_test["baseline_speed"],
    )

    results.append({
        "model": "Baseline Speed Predictor",
        "evaluation": "90% Stress Test",
        **baseline_stress,
    })

    for name, estimator in models.items():
        print(f"\nTraining {name}...")

        pipeline = make_pipeline(estimator)
        pipeline.fit(X_train, y_train)

        # Normal held-out roads.
        predicted = pipeline.predict(X_test)

        normal_metrics = calculate_metrics(
            y_test,
            predicted,
        )

        results.append({
            "model": name,
            "evaluation": "Normal Test",
            **normal_metrics,
        })

        normal_output = development_test[
            ["edge_id", "demand_increase_pct"]
        ].copy()

        normal_output["model"] = name
        normal_output["actual_speed"] = y_test.values
        normal_output["predicted_speed"] = predicted
        normal_output["baseline_speed"] = (
            development_test["baseline_speed"].values
        )

        normal_predictions.append(normal_output)

        # Separate 90% stress test on held-out roads.
        stress_actual = stress_test[TARGET]
        stress_predicted = pipeline.predict(
            stress_test[FEATURES]
        )

        stress_metrics = calculate_metrics(
            stress_actual,
            stress_predicted,
        )

        results.append({
            "model": name,
            "evaluation": "90% Stress Test",
            **stress_metrics,
        })

        stress_output = stress_test[
            ["edge_id", "demand_increase_pct"]
        ].copy()

        stress_output["model"] = name
        stress_output["actual_speed"] = stress_actual.values
        stress_output["predicted_speed"] = stress_predicted
        stress_output["baseline_speed"] = (
            stress_test["baseline_speed"].values
        )

        stress_predictions.append(stress_output)

    # Save evaluation results.
    results_df = pd.DataFrame(results)
    results_df.to_csv(METRICS_FILE, index=False)

    pd.concat(normal_predictions).to_csv(
        NORMAL_PREDICTIONS_FILE,
        index=False,
    )

    pd.concat(stress_predictions).to_csv(
        STRESS_PREDICTIONS_FILE,
        index=False,
    )

    print("\n========== MODEL EVALUATION ==========")
    print(results_df.round(4).to_string(index=False))

    print("\n========== FILES CREATED ==========")
    print(METRICS_FILE)
    print(NORMAL_PREDICTIONS_FILE)
    print(STRESS_PREDICTIONS_FILE)


if __name__ == "__main__":
    main()
