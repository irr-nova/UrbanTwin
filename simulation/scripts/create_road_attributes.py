import csv
import gzip
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

NETWORK = ROOT / "simulation/network/osm.net.xml.gz"
DATASET = ROOT / "simulation/outputs/ai_training_dataset.csv"

ROAD_OUTPUT = ROOT / "simulation/outputs/road_attributes.csv"
MERGED_OUTPUT = ROOT / "simulation/outputs/ai_training_dataset_with_roads.csv"


def extract_road_attributes():
    with gzip.open(NETWORK, "rb") as file:
        root = ET.parse(file).getroot()

    attributes = {}

    for edge in root.findall("edge"):
        if edge.get("function") == "internal":
            continue

        edge_id = edge.get("id")
        lanes = edge.findall("lane")

        if not edge_id or not lanes:
            continue

        lengths = [float(lane.get("length")) for lane in lanes]
        speeds = [float(lane.get("speed")) for lane in lanes]

        attributes[edge_id] = {
            "edge_id": edge_id,
            "road_type": edge.get("type", "unknown"),
            "priority": edge.get("priority", ""),
            "lane_count": len(lanes),
            "length_m": sum(lengths) / len(lengths),
            "speed_limit_mps": sum(speeds) / len(speeds),
        }

    return attributes


def main():
    roads = extract_road_attributes()

    road_columns = [
        "edge_id",
        "road_type",
        "priority",
        "lane_count",
        "length_m",
        "speed_limit_mps",
    ]

    with ROAD_OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=road_columns)
        writer.writeheader()
        writer.writerows(roads.values())

    with DATASET.open("r", newline="", encoding="utf-8") as file:
        observations = list(csv.DictReader(file))

    dataset_ids = {row["edge_id"] for row in observations}
    missing = dataset_ids - set(roads)

    if missing:
        raise ValueError(
            f"{len(missing)} dataset edges missing from SUMO network: "
            f"{sorted(missing)[:10]}"
        )

    merged_columns = list(observations[0].keys()) + [
        "road_type",
        "priority",
        "lane_count",
        "length_m",
        "speed_limit_mps",
    ]

    with MERGED_OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=merged_columns)
        writer.writeheader()

        for row in observations:
            row.update(roads[row["edge_id"]])
            writer.writerow(row)

    print("Road attributes created successfully.")
    print("External road edges:", len(roads))
    print("Unique dataset roads:", len(dataset_ids))
    print("Unmatched dataset roads:", len(missing))
    print("Original observations:", len(observations))
    print("Merged observations:", len(observations))
    print("\nRoad attributes:", ROAD_OUTPUT)
    print("Merged dataset:", MERGED_OUTPUT)


if __name__ == "__main__":
    main()
