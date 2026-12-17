"""
Prepare the Kaggle Netflix Movies and TV Shows dataset for Power BI.

Input:
    data/raw/netflix_titles.csv

Outputs:
    data/processed/fact_titles.csv
    data/processed/bridge_title_genre.csv
    data/processed/bridge_title_country.csv
    data/processed/dim_genre.csv
    data/processed/dim_country.csv
    outputs/analysis_metrics.json

Run from the repository root:
    python scripts/clean_netflix_data.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "netflix_titles.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
OUTPUT_DIR = ROOT / "outputs"

REQUIRED_COLUMNS = [
    "show_id", "type", "title", "director", "cast", "country",
    "date_added", "release_year", "rating", "duration",
    "listed_in", "description",
]


def clean_text(series: pd.Series) -> pd.Series:
    """Trim whitespace and convert empty strings to pandas nulls."""
    cleaned = series.astype("string").str.strip()
    return cleaned.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})


def split_multivalue(value: Any) -> list[str]:
    """Split comma-separated values, trim tokens, and remove empty tokens."""
    if pd.isna(value):
        return ["Unknown"]
    parts = [part.strip() for part in str(value).split(",")]
    parts = [part for part in parts if part]
    return parts if parts else ["Unknown"]


def parse_duration(value: Any) -> tuple[Any, Any]:
    """
    Return (minutes, seasons) from strings such as '90 min' or '2 Seasons'.
    Non-matching and missing values return (None, None).
    """
    if pd.isna(value):
        return None, None

    text = str(value).strip()
    minute_match = re.search(r"(\d+)\s*min", text, flags=re.IGNORECASE)
    season_match = re.search(r"(\d+)\s*season", text, flags=re.IGNORECASE)

    if minute_match:
        return int(minute_match.group(1)), None
    if season_match:
        return None, int(season_match.group(1))
    return None, None


def distinct_count(frame: pd.DataFrame, column: str = "show_id") -> int:
    """Count distinct non-null title IDs."""
    return int(frame[column].nunique(dropna=True))


def build_metrics(
    fact: pd.DataFrame,
    genre_bridge: pd.DataFrame,
    country_bridge: pd.DataFrame,
) -> dict[str, Any]:
    """Calculate reproducible headline metrics from the cleaned source data."""
    total = distinct_count(fact)
    type_counts = fact.groupby("type")["show_id"].nunique().to_dict()
    movies = int(type_counts.get("Movie", 0))
    tv_shows = int(type_counts.get("TV Show", 0))

    dated = fact.dropna(subset=["date_added"]).copy()
    dated["date_added_year"] = dated["date_added"].dt.year
    additions_by_year = (
        dated.groupby("date_added_year")["show_id"].nunique().sort_index()
    )
    peak_year = None
    peak_count = None
    if not additions_by_year.empty:
        peak_year = int(additions_by_year.idxmax())
        peak_count = int(additions_by_year.max())

    countries = country_bridge[country_bridge["country"] != "Unknown"]
    country_counts = (
        countries.groupby("country")["show_id"].nunique()
        .sort_values(ascending=False)
    )
    genres = genre_bridge[genre_bridge["genre"] != "Unknown"]
    genre_counts = (
        genres.groupby("genre")["show_id"].nunique()
        .sort_values(ascending=False)
    )

    movie_runtime = fact.loc[
        fact["type"].eq("Movie"), "duration_minutes"
    ].dropna()
    tv_seasons = fact.loc[
        fact["type"].eq("TV Show"), "duration_seasons"
    ].dropna()

    rating_counts = (
        fact["rating"].fillna("Unknown").value_counts().to_dict()
    )

    return {
        "source_file": "data/raw/netflix_titles.csv",
        "unique_titles": total,
        "movie_count": movies,
        "tv_show_count": tv_shows,
        "movie_share_pct": round((movies / total) * 100, 2) if total else None,
        "tv_show_share_pct": round((tv_shows / total) * 100, 2) if total else None,
        "missing_date_added_count": int(fact["date_added"].isna().sum()),
        "peak_addition_year": peak_year,
        "peak_addition_count": peak_count,
        "top_10_countries_by_distinct_titles": [
            {"country": str(name), "titles": int(count)}
            for name, count in country_counts.head(10).items()
        ],
        "top_country": str(country_counts.index[0]) if not country_counts.empty else None,
        "top_country_titles": int(country_counts.iloc[0]) if not country_counts.empty else None,
        "top_10_genres_by_distinct_titles": [
            {"genre": str(name), "titles": int(count)}
            for name, count in genre_counts.head(10).items()
        ],
        "top_genre": str(genre_counts.index[0]) if not genre_counts.empty else None,
        "top_genre_titles": int(genre_counts.iloc[0]) if not genre_counts.empty else None,
        "average_movie_runtime_minutes": (
            round(float(movie_runtime.mean()), 2) if not movie_runtime.empty else None
        ),
        "average_tv_seasons": (
            round(float(tv_seasons.mean()), 2) if not tv_seasons.empty else None
        ),
        "rating_counts": {
            str(key): int(value) for key, value in rating_counts.items()
        },
        "unknown_director_count": int(fact["director"].eq("Unknown").sum()),
        "unknown_cast_count": int(fact["cast"].eq("Unknown").sum()),
        "unknown_country_title_count": int(fact["country"].eq("Unknown").sum()),
        "note": (
            "Country and genre counts use distinct show_id within each category. "
            "Multi-valued titles are counted in every associated category."
        ),
    }


def main() -> None:
    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {RAW_FILE}\n"
            "Download netflix_titles.csv from "
            "https://www.kaggle.com/datasets/shivamb/netflix-shows "
            "and place it in data/raw/."
        )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(RAW_FILE, encoding="utf-8-sig")
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in raw.columns]
    if missing_columns:
        raise ValueError(f"Source CSV is missing required columns: {missing_columns}")

    # Keep only the documented source fields, in a stable order.
    data = raw[REQUIRED_COLUMNS].copy()

    # Normalize text columns before deduplication or parsing.
    text_columns = [
        "show_id", "type", "title", "director", "cast", "country",
        "date_added", "rating", "duration", "listed_in", "description",
    ]
    for column in text_columns:
        data[column] = clean_text(data[column])

    # Remove duplicate IDs; keep the first occurrence in source-file order.
    data = data.dropna(subset=["show_id"])
    data = data.drop_duplicates(subset=["show_id"], keep="first").copy()

    # Missing descriptive fields are explicitly labeled, never guessed.
    for column in ["director", "cast", "country"]:
        data[column] = data[column].fillna("Unknown")

    # Parse date_added. Invalid/missing values become NaT and remain missing.
    # format='mixed' handles the month-name date strings used in this dataset.
    data["date_added"] = pd.to_datetime(
        data["date_added"], format="mixed", errors="coerce"
    ).dt.normalize()

    # Release year is numeric and nullable; invalid values remain null.
    data["release_year"] = pd.to_numeric(
        data["release_year"], errors="coerce"
    ).astype("Int64")

    # Split the combined duration field into separate numeric columns.
    parsed_durations = data["duration"].apply(parse_duration)
    data["duration_minutes"] = pd.array(
        [item[0] for item in parsed_durations], dtype="Int64"
    )
    data["duration_seasons"] = pd.array(
        [item[1] for item in parsed_durations], dtype="Int64"
    )

    # Keep the original listed_in field for traceability; normalize genres
    # into a bridge table with one row per show_id/genre pair.
    data["listed_in"] = data["listed_in"].fillna("Unknown")
    genre_rows = [
        {"show_id": row.show_id, "genre": genre}
        for row in data[["show_id", "listed_in"]].itertuples(index=False)
        for genre in split_multivalue(row.listed_in)
    ]
    genre_bridge = pd.DataFrame(genre_rows).drop_duplicates()

    # Normalize countries similarly. The fact table retains the cleaned
    # original country string; the bridge supports country-level slicing.
    country_rows = [
        {"show_id": row.show_id, "country": country}
        for row in data[["show_id", "country"]].itertuples(index=False)
        for country in split_multivalue(row.country)
    ]
    country_bridge = pd.DataFrame(country_rows).drop_duplicates()

    # Create lookup dimensions for the Power BI star/bridge model.
    genre_dim = (
        genre_bridge[["genre"]].drop_duplicates().sort_values("genre").reset_index(drop=True)
    )
    country_dim = (
        country_bridge[["country"]].drop_duplicates().sort_values("country").reset_index(drop=True)
    )

    # Rename the source's listed_in field to a clearer name in the fact table.
    fact = data.rename(columns={"listed_in": "listed_in_raw"}).copy()

    # Write the model tables. Dates are ISO formatted for reliable Power BI import.
    fact.to_csv(PROCESSED_DIR / "fact_titles.csv", index=False, date_format="%Y-%m-%d")
    genre_bridge.to_csv(PROCESSED_DIR / "bridge_title_genre.csv", index=False)
    country_bridge.to_csv(PROCESSED_DIR / "bridge_title_country.csv", index=False)
    genre_dim.to_csv(PROCESSED_DIR / "dim_genre.csv", index=False)
    country_dim.to_csv(PROCESSED_DIR / "dim_country.csv", index=False)

    metrics = build_metrics(fact, genre_bridge, country_bridge)
    metrics_path = OUTPUT_DIR / "analysis_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Cleaned {len(fact):,} unique titles.")
    print(f"Processed tables: {PROCESSED_DIR}")
    print(f"Metrics report: {metrics_path}")
    print("\nHeadline metrics:")
    for key in [
        "unique_titles", "movie_count", "tv_show_count", "movie_share_pct",
        "peak_addition_year", "peak_addition_count", "top_country",
        "top_country_titles", "top_genre", "top_genre_titles",
        "average_movie_runtime_minutes", "average_tv_seasons",
    ]:
        print(f"  {key}: {metrics.get(key)}")


if __name__ == "__main__":
    main()
