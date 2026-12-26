# Simulation Module

The Simulation module handles traffic simulation and traffic-data preparation for UrbanTwin.

## Technologies

- OpenStreetMap (OSM)
- SUMO (Simulation of Urban MObility) 1.27.1
- Python
- Pandas
- Scikit-learn (for initial ML experiments)

## Study Area

Kathipara Junction and its surrounding road network, Chennai.

The SUMO network contains:
- 1,731 total edges.
- 460 external road edges.
- 1,271 internal edges.

The network was prepared using OpenStreetMap data and SUMO network-generation tools.

## Responsibilities

- Build and prepare the Kathipara Junction road network.
- Generate and validate the SUMO network.
- Prepare baseline traffic demand.
- Generate increased-demand traffic scenarios.
- Run SUMO simulations.
- Extract edge-level traffic measurements.
- Extract road-network attributes.
- Prepare structured datasets for AI experimentation.
- Evaluate initial traffic prediction models.

## Traffic Scenarios

The implemented simulation experiments include:

| Scenario | Demand increase |
|---|---:|
| Baseline | 0% |
| Increased 10 | 10% |
| Increased 20 | 20% |
| Increased 30 | 30% |
| Increased 90 | 90% |

The 90% demand scenario is treated as a high-demand stress test.

The implemented experiments use network-wide demand sampling. They should not be confused with the original MVP requirement of increasing demand on one selected road approach. That selected-approach scenario remains a separate integration requirement.

## Edge-Level Traffic Data

SUMO EdgeData output is used to extract traffic measurements for individual road edges.

The processed traffic measurements include:

- Speed
- Density
- Flow
- Occupancy
- Time loss
- Waiting time
- Travel time
- Relative speed
- Sampled seconds

The comparison dataset contains baseline and increased-20% measurements for 460 common edge IDs.

## Road Attribute Extraction

Road attributes are extracted from the SUMO network and merged with traffic measurements.

The attributes include:

- Road type
- Priority
- Lane count
- Road length (metres)
- Speed limit (metres/second)

A total of 350 road edges with valid measurements across all five scenarios were retained for the enriched AI dataset.

## AI Dataset Preparation

### Long-format traffic dataset

File: `outputs/ai_training_dataset.csv`

- 1,750 rows.
- 350 unique road edges.
- Five scenario records per road.
- Includes baseline and scenario traffic measurements.

### Enriched traffic dataset

File: `outputs/ai_training_dataset_with_roads.csv`

- 1,750 rows.
- 26 columns.
- Includes traffic measurements and extracted road attributes.
- All 350 road IDs were successfully matched with road attributes.
- No missing values or duplicate road-scenario records in the validated dataset.

### Model training dataset

File: `outputs/model_training_dataset.csv`

- 1,050 rows.
- 350 unique road edges.
- Includes 10%, 20%, and 30% demand scenarios.
- Excludes the baseline scenario from model training.
- Keeps the 90% scenario separate for stress testing.
- Includes a short-edge indicator for road segments shorter than one metre.

The 25 road segments shorter than one metre were retained and flagged rather than automatically removed.

## Initial ML Experiments

Initial regression experiments were conducted to investigate whether traffic measurements and road attributes could predict scenario speed.

Models evaluated:

- Linear Regression
- Random Forest Regression
- Gradient Boosting Regression

A baseline speed predictor and a zero-speed-change predictor were used as reference methods.

The data was split by road ID using GroupShuffleSplit to prevent observations from the same road appearing in both training and test sets.

- Training: 280 roads (840 observations).
- Normal testing: 70 previously unseen roads (210 observations).
- Stress testing: the held-out roads under the 90% demand scenario.

### Initial findings

The initial experiments did not establish that the ML models consistently outperform simple baseline predictors.

For predicting scenario speed, the baseline speed predictor performed better than the tested ML models on the normal test set.

For predicting speed change, none of the ML models outperformed the zero-change predictor on the normal test set.

These are preliminary experimental findings. The final AI task and model approach must be aligned with the overall UrbanTwin project requirements before further model development.

## Output Files

### Scripts

- `scripts/create_edge_comparison.py` - Creates baseline versus increased-20% edge comparison.
- `scripts/create_ai_training_dataset.py` - Creates the multi-scenario traffic dataset.
- `scripts/create_road_attributes.py` - Extracts road attributes and creates the enriched dataset.
- `scripts/train_speed_models.py` - Evaluates scenario-speed prediction models.
- `scripts/train_speed_change_models.py` - Evaluates speed-change prediction models.

### Important outputs

- `outputs/edge_comparison.csv`
- `outputs/ai_training_dataset.csv`
- `outputs/ai_training_dataset_with_roads.csv`
- `outputs/road_attributes.csv`
- `outputs/model_training_dataset.csv`
- `outputs/model_evaluation_metrics.csv`
- `outputs/model_test_predictions.csv`
- `outputs/stress_test_predictions.csv`
- `outputs/speed_change_metrics.csv`
- `outputs/speed_change_predictions.csv`
- `outputs/speed_change_stress_predictions.csv`

## Data Interpretation and Limitations

- All traffic measurements are generated by SUMO simulations, not direct real-world traffic observations.
- Results depend on the road network, traffic demand, vehicle assumptions, and simulation configuration.
- The 90% demand scenario is a stress-test scenario and should not be interpreted as an ordinary traffic condition.
- Short road segments may have lower observed traffic exposure. They are retained with a flag for further analysis.
- Initial ML results are exploratory and do not establish a reliable predictive model.

## Folder Structure

- `network/` - SUMO road network files.
- `routes/` - Traffic demand and route files.
- `scenarios/` - SUMO configurations and simulation outputs.
- `scripts/` - Simulation and data-processing scripts.
- `outputs/` - Processed traffic datasets and model evaluation results.

## Python Dependencies

Requires Python 3.12 or compatible. Install the packages from the repository root using:

```powershell
python -m pip install -r .\simulation\requirements.txt
```
