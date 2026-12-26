import csv
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SCENARIOS = {
    0: ROOT / "simulation/scenarios/edgeData.xml",
    10: ROOT / "simulation/scenarios/edgeData.increased10.xml",
    20: ROOT / "simulation/scenarios/edgeData.increased20.xml",
    30: ROOT / "simulation/scenarios/edgeData.increased30.xml",
    90: ROOT / "simulation/scenarios/edgeData.increased90.xml",
}

OUTPUT = ROOT / "simulation/outputs/ai_training_dataset.csv"

METRICS = [
    "speed",
    "density",
    "flow",
    "occupancy",
    "timeLoss",
    "waitingTime",
    "traveltime",
    "speedRelative",
    "sampledSeconds",
]

def load_edges(path):
    root = ET.parse(path).getroot()
    intervals = root.findall("interval")

    if len(intervals) != 1:
        raise ValueError(
            f"{path.name}: expected one interval, found {len(intervals)}"
        )

    interval = intervals[0]

    if float(interval.get("begin", -1)) != 0 or float(interval.get("end", -1)) != 3600:
        raise ValueError(f"{path.name}: unexpected interval")

    records = {}

    for edge in interval.findall("edge"):
        edge_id = edge.get("id")

        if not edge_id:
            continue

        if edge_id in records:
            raise ValueError(f"Duplicate edge ID {edge_id} in {path.name}")

        records[edge_id] = edge.attrib

    return records


def valid_record(record):
    return all(
        field in record and record[field].strip() != ""
        for field in METRICS
    )


def main():
    data = {
        demand: load_edges(path)
        for demand, path in SCENARIOS.items()
    }

    baseline = data[0]

    common_ids = set(baseline)

    for records in data.values():
        common_ids &= {
            edge_id for edge_id, record in records.items()
            if valid_record(record)
        }

    common_ids = sorted(common_ids)

    if len(common_ids) != 350:
        raise ValueError(
            f"Expected 350 common valid edges; found {len(common_ids)}. "
            "Dataset was not generated."
        )

    columns = [
        "edge_id",
        "demand_increase_pct",
        "scenario_name",
    ]

    columns += [f"baseline_{metric}" for metric in METRICS]
    columns += [f"scenario_{metric}" for metric in METRICS]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for demand, records in data.items():
            for edge_id in common_ids:
                baseline_record = baseline[edge_id]
                scenario_record = records[edge_id]

                row = {
                    "edge_id": edge_id,
                    "demand_increase_pct": demand,
                    "scenario_name": (
                        "baseline" if demand == 0
                        else f"increased_{demand}"
                    ),
                }

                for metric in METRICS:
                    row[f"baseline_{metric}"] = baseline_record[metric]
                    row[f"scenario_{metric}"] = scenario_record[metric]

                writer.writerow(row)

    expected_rows = len(common_ids) * len(SCENARIOS)

    print("AI dataset created successfully.")
    print("Common road edges:", len(common_ids))
    print("Scenarios:", len(SCENARIOS))
    print("Expected rows:", expected_rows)
    print("Actual rows:", expected_rows)
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()
