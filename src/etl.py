"""ETL pipeline for the Palmer Penguins dataset."""

import json
import os
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient

# Constants
ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = ROOT / "data" / "penguins.csv"
OUTPUT_DIR = ROOT / "results"

MEASUREMENT_COLUMNS = [
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
]
REQUIRED_COLUMNS = ["species", "island", *MEASUREMENT_COLUMNS]


def extract(path):
    """Read the CSV and confirm the required columns exist."""
    df = pd.read_csv(path)
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return df


def clean(df):
    """Drop rows that are missing any body measurement."""
    return df.dropna(subset=MEASUREMENT_COLUMNS).reset_index(drop=True)


def convert(df):
    """Replace body mass in grams with body mass in kilograms."""
    converted = df.assign(body_mass_kg=df["body_mass_g"] / 1000)
    return converted.drop(columns="body_mass_g")


def summarize(df):
    """Count penguins and average their mass by species and island."""
    summary = df.groupby(["species", "island"], as_index=False).agg(
        penguin_count=("body_mass_kg", "size"),
        avg_body_mass_kg=("body_mass_kg", "mean"),
    )
    return summary.round({"avg_body_mass_kg": 3})


def save_files(cleaned, summary, output_dir):
    """Write the cleaned data and the summary as CSV files."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(output_dir / "penguins_clean.csv", index=False)
    summary.to_csv(output_dir / "mass_by_species_island.csv", index=False)


def load_mongo(cleaned, summary, uri, db_name):
    """Replace the contents of the two MongoDB collections."""
    datasets = {"penguins_clean": cleaned, "mass_summary": summary}
    with MongoClient(uri) as client:
        db = client[db_name]
        for name, df in datasets.items():
            # Store missing values as null rather than NaN
            records = df.astype(object).where(df.notna(), None).to_dict("records")
            db[name].delete_many({})
            db[name].insert_many(records)


def run_pipeline(input_path, output_dir):
    """Run every stage in order and return the run metrics."""
    start = time.perf_counter()

    raw = extract(input_path)
    cleaned = convert(clean(raw))
    summary = summarize(cleaned)
    save_files(cleaned, summary, output_dir)

    uri = os.getenv("MONGODB_URI")
    if uri:
        load_mongo(cleaned, summary, uri, os.getenv("MONGODB_DB", "penguins"))
        db_load = "success"
    else:
        print("MONGODB_URI is not set; skipping database load.")
        db_load = "skipped"

    metrics = {
        "records_read": len(raw),
        "records_rejected": len(raw) - len(cleaned),
        "records_written": len(cleaned),
        "summary_rows": len(summary),
        "db_load": db_load,
        "elapsed_seconds": round(time.perf_counter() - start, 3),
    }
    metrics_path = Path(output_dir) / "run_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2))
    return metrics


def main():
    """Load environment variables, run the pipeline and print metrics."""
    load_dotenv(ROOT / ".env")
    metrics = run_pipeline(INPUT_PATH, OUTPUT_DIR)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()