import pandas as pd
import pytest

from src.etl import clean, convert, extract, run_pipeline, save_files, summarize

SAMPLE = """species,island,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g,sex
Adelie,Dream,39.0,18.0,181,3000,male
Adelie,Dream,40.0,19.0,190,4000,
Gentoo,Biscoe,47.0,15.0,215,5000,female
Gentoo,Biscoe,,,,,
"""


@pytest.fixture
def sample_csv(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text(SAMPLE)
    return path


def test_extract(sample_csv):
    df = extract(sample_csv)
    assert len(df) == 4
    assert df["species"].tolist() == ["Adelie", "Adelie", "Gentoo", "Gentoo"]


def test_clean(sample_csv):
    df = clean(pd.read_csv(sample_csv))
    assert len(df) == 3
    assert df["sex"].isna().sum() == 1


def test_transform():
    df = pd.DataFrame({
        "species": ["Adelie", "Adelie"],
        "island": ["Dream", "Dream"],
        "body_mass_g": [3000, 4000],
    })
    converted = convert(df)
    assert converted["body_mass_kg"].tolist() == [3.0, 4.0]
    summary = summarize(converted)
    assert summary["penguin_count"].tolist() == [2]
    assert summary["avg_body_mass_kg"].tolist() == [3.5]


def test_load(tmp_path):
    cleaned = pd.DataFrame({"species": ["Adelie"], "body_mass_kg": [3.5]})
    summary = pd.DataFrame({"species": ["Adelie"], "avg_body_mass_kg": [3.5]})
    out = tmp_path / "results"
    save_files(cleaned, summary, out)
    pd.testing.assert_frame_equal(pd.read_csv(out / "penguins_clean.csv"), cleaned)
    pd.testing.assert_frame_equal(pd.read_csv(out / "mass_by_species_island.csv"), summary)


def test_full_pipeline(sample_csv, tmp_path, monkeypatch):
    monkeypatch.delenv("MONGODB_URI", raising=False)
    out = tmp_path / "results"
    metrics = run_pipeline(sample_csv, out)
    assert metrics["records_read"] == 4
    assert metrics["records_rejected"] == 1
    assert metrics["records_written"] == 3
    assert metrics["db_load"] == "skipped"
    summary = pd.read_csv(out / "mass_by_species_island.csv")
    assert summary["avg_body_mass_kg"].tolist() == [3.5, 5.0]