# penguins-etl
Repo for ETL DS2022 Project 2

# Penguins ETL

Goal: Cleans the Palmer Penguins CSV, converts body mass to kilograms, and
averages mass by species and island.

## Run without building (no account needed)
```bash
docker run --rm -v "$(pwd)/results:/app/results" ghcr.io/vdv9yr/penguins-etl:v1.0.0
```

## Run with MongoDB
Copy `.env.example` to `.env`, add your credentials, then:
```bash
docker run --rm --env-file .env -v "$(pwd)/results:/app/results" ghcr.io/vdv9yr/penguins-etl:v1.0.0
```

## Tests
```bash
pip install -r requirements.txt
python -m pytest -v
```

## Output
In MONGODB or
Saved to `results/`:
- `penguins_clean.csv`
- `mass_by_species_island.csv`
- `run_metrics.json`

Example summary:
species,island,penguin_count,avg_body_mass_kg
Adelie,Biscoe,44,3.71
Adelie,Dream,56,3.688
Adelie,Torgersen,51,3.706
Chinstrap,Dream,68,3.733
Gentoo,Biscoe,123,5.076

## Data Credits
Palmer Penguins Dataset at `https://allisonhorst.github.io/palmerpenguins/`


## Evidence
See `/screenshots`
