"""Data loading and calculations for the music library dashboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


PLAYLIST_COLUMNS = [
    "Mellow",
    "Groove",
    "CoolJazz",
    "Soulful",
    "SoulfulCountry",
    "HitTheSpot",
]

TEXT_COLUMNS = [
    "Song",
    "Artist",
    "Album",
    "Composer",
    "Composer_Classical",
    "Genre",
]
EXPECTED_COLUMNS = TEXT_COLUMNS + ["Play Count", "Year"] + PLAYLIST_COLUMNS
VIEW_NAMES = ["Whole Collection", "All Curated Songs", *PLAYLIST_COLUMNS]


def load_music_data(workbook_path: Path | str) -> pd.DataFrame:
    """Read and conservatively clean the source workbook without writing to it."""
    data = pd.read_excel(workbook_path, engine="openpyxl")
    missing_columns = [column for column in EXPECTED_COLUMNS if column not in data.columns]
    if missing_columns:
        raise ValueError(
            f"{Path(workbook_path).name} is missing required columns: "
            + ", ".join(missing_columns)
        )

    # Work only with a copy. Whitespace is trimmed without filling missing metadata.
    data = data[EXPECTED_COLUMNS].copy()
    for column in TEXT_COLUMNS:
        data[column] = data[column].apply(
            lambda value: value.strip() if isinstance(value, str) else value
        )

    data["Play Count"] = pd.to_numeric(data["Play Count"], errors="coerce")
    data["Year"] = pd.to_numeric(data["Year"], errors="coerce")

    for column in PLAYLIST_COLUMNS:
        numeric_values = pd.to_numeric(data[column], errors="coerce").fillna(0)
        data[column] = numeric_values.eq(1).astype("int8")

    # A row is counted once here even when it belongs to several playlists.
    data["Curated"] = data[PLAYLIST_COLUMNS].eq(1).any(axis=1)
    return data


def select_view(data: pd.DataFrame, view_name: str) -> pd.DataFrame:
    """Return the rows represented by a dashboard view."""
    if view_name == "Whole Collection":
        return data
    if view_name == "All Curated Songs":
        return data.loc[data["Curated"]]
    if view_name in PLAYLIST_COLUMNS:
        return data.loc[data[view_name].eq(1)]
    raise ValueError(f"Unknown view: {view_name}")


def playlist_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Calculate compact size and listening metrics for every playlist."""
    rows: list[dict[str, object]] = []
    for playlist in PLAYLIST_COLUMNS:
        songs = data.loc[data[playlist].eq(1)]
        rows.append(
            {
                "Playlist": playlist,
                "Songs": len(songs),
                "Albums": songs["Album"].nunique(dropna=True),
                "Artists": songs["Artist"].nunique(dropna=True),
                "Genres": songs["Genre"].nunique(dropna=True),
                "Total Plays": songs["Play Count"].sum(),
                "Avg Plays / Song": songs["Play Count"].mean() if len(songs) else 0,
            }
        )
    return pd.DataFrame(rows).set_index("Playlist")


def qualifying_genres(data: pd.DataFrame) -> list[str]:
    """Find genres with strictly more than 100 songs in the full collection."""
    eligible = data.loc[data["Genre"].ne("CastOffs"), "Genre"].dropna()
    counts = eligible.value_counts()
    return counts.loc[counts.gt(100)].index.tolist()


def genre_summary(
    data: pd.DataFrame,
    genres: list[str],
    selected_data: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Summarize qualifying genres, retaining full-library curation rates."""
    selected = data if selected_data is None else selected_data
    full_genre = data.loc[data["Genre"].isin(genres)]
    selected_genre = selected.loc[selected["Genre"].isin(genres)]

    full_counts = full_genre.groupby("Genre").size().reindex(genres, fill_value=0)
    curated_counts = (
        full_genre.loc[full_genre["Curated"]]
        .groupby("Genre")
        .size()
        .reindex(genres, fill_value=0)
    )
    selected_groups = selected_genre.groupby("Genre")["Play Count"]

    summary = pd.DataFrame(index=pd.Index(genres, name="Genre"))
    summary["Songs"] = selected_genre.groupby("Genre").size().reindex(genres, fill_value=0)
    summary["Total Plays"] = selected_groups.sum().reindex(genres, fill_value=0)
    summary["Avg Plays / Song"] = selected_groups.mean().reindex(genres).fillna(0)
    summary["Curation Rate"] = curated_counts.div(full_counts).fillna(0)
    return summary.reset_index()


def year_counts(data: pd.DataFrame, start_year: int, end_year: int) -> pd.DataFrame:
    """Count songs by year over a fixed range, explicitly retaining gaps."""
    years = data["Year"].dropna()
    years = years.loc[years.mod(1).eq(0)].astype(int)
    counts = years.value_counts().reindex(range(start_year, end_year + 1), fill_value=0)
    return counts.rename_axis("Year").rename("Number of Songs").reset_index()
