"""Streamlit dashboard for a personal music library."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from music_data import (
    PLAYLIST_COLUMNS,
    VIEW_NAMES,
    genre_summary,
    load_music_data,
    playlist_summary,
    qualifying_genres,
    select_view,
    year_counts,
)


WORKBOOK_PATH = Path(__file__).parent / "Songs_Playlists_with_Composer_Classical.xlsx"
ACCENT = "#8B5E4B"
NEUTRAL = "#D9D1CB"

st.set_page_config(page_title="My Music Library", page_icon="♪", layout="wide")
st.markdown(
    """
    <style>
        .block-container {max-width: 1240px; padding-top: 2.6rem; padding-bottom: 4rem;}
        h1, h2, h3 {letter-spacing: -0.025em;}
        h2 {margin-top: 2.8rem;}
        [data-testid="stMetric"] {padding: 0.25rem 0;}
        [data-testid="stMetricValue"] {font-size: clamp(1.55rem, 3vw, 2.25rem);}
        .quiet {color: color-mix(in srgb, currentColor 65%, transparent); max-width: 760px;}
        .section-rule {border-top: 1px solid rgba(128,128,128,.22); margin: 2.4rem 0 0;}
        @media (max-width: 700px) {.block-container {padding: 1.4rem 1rem 3rem;}}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def get_data(path: Path) -> pd.DataFrame:
    return load_music_data(path)


def section_intro(title: str, text: str | None = None) -> None:
    st.markdown('<div class="section-rule"></div>', unsafe_allow_html=True)
    st.header(title)
    if text:
        st.markdown(f'<p class="quiet">{text}</p>', unsafe_allow_html=True)


def format_year(value: float) -> str:
    return "—" if pd.isna(value) else f"{int(value):d}"


try:
    music = get_data(WORKBOOK_PATH)
except (FileNotFoundError, ValueError, ImportError) as error:
    st.error(f"The music workbook could not be loaded: {error}")
    st.stop()

st.title("My Music Collection")
st.markdown(
    '<p class="quiet">Summary of and highlights from my music collection</p>',
    unsafe_allow_html=True,
)

total_songs = len(music)
total_plays = music["Play Count"].sum()
valid_years = music["Year"].dropna()

headline_columns = st.columns(4)
headline_values = [
    ("Songs", total_songs),
    ("Albums", music["Album"].nunique(dropna=True)),
    ("Artists", music["Artist"].nunique(dropna=True)),
    ("Total plays", total_plays),
]
for column, (label, value) in zip(headline_columns, headline_values):
    column.metric(label, f"{value:,.0f}")

year_columns = st.columns([1, 1, 2])
year_columns[0].metric("Earliest year", format_year(valid_years.min()))
year_columns[1].metric("Latest year", format_year(valid_years.max()))

section_intro(
    "Search the collection",
    "Search the whole collection or filter by any combination of individual fields.",
)
search_controls, _ = st.columns([5, 6])
with search_controls:
    text_options = {
        column: sorted(
            values.loc[values.str.strip().ne("")].unique(), key=str.casefold
        )
        for column in ("Song", "Artist", "Composer_Classical", "Album")
        for values in (music[column].dropna().astype(str),)
    }
    general_query = st.text_input(
        "General search",
        placeholder="Search songs, artists, albums, composers, and genres",
        key="search_general",
    ).strip()
    song_query = (
        st.selectbox(
            "Song title",
            options=text_options["Song"],
            index=None,
            placeholder="Type to search song titles",
            accept_new_options=True,
            filter_mode="contains",
            key="search_song",
        )
        or ""
    ).strip()
    artist_query = (
        st.selectbox(
            "Artist",
            options=text_options["Artist"],
            index=None,
            placeholder="Type to search artists",
            accept_new_options=True,
            filter_mode="contains",
            key="search_artist",
        )
        or ""
    ).strip()
    classical_composer_query = (
        st.selectbox(
            "Composer_Classical",
            options=text_options["Composer_Classical"],
            index=None,
            placeholder="Type to search classical composers",
            accept_new_options=True,
            filter_mode="contains",
            key="search_composer_classical",
        )
        or ""
    ).strip()
    album_query = (
        st.selectbox(
            "Album",
            options=text_options["Album"],
            index=None,
            placeholder="Type to search albums",
            accept_new_options=True,
            filter_mode="contains",
            key="search_album",
        )
        or ""
    ).strip()
    year_options = sorted(music["Year"].dropna().unique())
    selected_year = st.selectbox(
        "Year",
        options=[None, *year_options],
        format_func=lambda year: "All years" if year is None else format_year(year),
        key="search_year",
    )

search_mask = pd.Series(True, index=music.index)
if general_query:
    general_mask = pd.Series(False, index=music.index)
    for column in (
        "Song",
        "Artist",
        "Album",
        "Composer",
        "Composer_Classical",
        "Genre",
    ):
        general_mask |= music[column].str.contains(
            general_query, case=False, na=False, regex=False
        )
    search_mask &= general_mask

for column, query in (
    ("Song", song_query),
    ("Artist", artist_query),
    ("Composer_Classical", classical_composer_query),
    ("Album", album_query),
):
    if query:
        search_mask &= music[column].str.contains(
            query, case=False, na=False, regex=False
        )
if selected_year is not None:
    search_mask &= music["Year"].eq(selected_year)

search_results = music.loc[
    search_mask,
    [
        "Song",
        "Artist",
        "Composer_Classical",
        "Album",
        "Year",
        "Genre",
        "Play Count",
    ],
].reset_index(drop=True)
st.caption(f"{len(search_results):,} matching songs")
st.dataframe(
    search_results,
    hide_index=True,
    width="stretch",
    column_config={
        "Year": st.column_config.NumberColumn(format="%d"),
        "Play Count": st.column_config.NumberColumn(format="%,.0f"),
    },
)

section_intro(
    "Collection vs Curated Playlists",
    "I have assigned some songs to curated playlists"
,
)
curated_songs = int(music["Curated"].sum())
curation_percentage = curated_songs / total_songs if total_songs else 0
collection_columns = st.columns([1, 1, 1.15])
collection_columns[0].metric("Songs in the full collection", f"{total_songs:,}")
collection_columns[1].metric("Unique curated songs", f"{curated_songs:,}")
collection_columns[2].metric("Collection curated", f"{curation_percentage:.1%}")
st.progress(curation_percentage, text=f"{curated_songs:,} of {total_songs:,} songs appear in at least one playlist")

section_intro(
    "Playlist Summary",
    "These are overlapping, manually curated idiosyncratic playlists — not formal genres or mutually exclusive categories."
    " Statistics reflect usage since around 2020",
)
playlist_stats = playlist_summary(music)
st.dataframe(
    playlist_stats,
    width="stretch",
    column_config={
        "Songs": st.column_config.NumberColumn(format="%,d"),
        "Albums": st.column_config.NumberColumn(format="%,d"),
        "Artists": st.column_config.NumberColumn(format="%,d"),
        "Genres": st.column_config.NumberColumn(format="%,d"),
        "Total Plays": st.column_config.NumberColumn(format="%,.0f"),
        "Avg Plays / Song": st.column_config.NumberColumn(format="%.1f"),
    },
)

section_intro(
    "Years",
    "Explore the collection's year-by-year shape. Missing years are excluded, and every view uses the same historical range.",
)
year_view = st.selectbox("View", VIEW_NAMES, key="year_view")
selected_year_music = select_view(music, year_view)
if valid_years.empty:
    st.info("No release years are available in the workbook.")
else:
    first_year, last_year = int(valid_years.min()), int(valid_years.max())
    year_data = year_counts(selected_year_music, first_year, last_year)
    year_figure = px.bar(
        year_data,
        x="Year",
        y="Number of Songs",
        title=f"Songs by release year · {year_view}",
        color_discrete_sequence=[ACCENT],
    )
    year_figure.update_traces(
        hovertemplate="Year %{x}<br>%{y:,.0f} songs<extra></extra>",
        marker_line_width=0,
    )
    year_figure.update_layout(
        height=440,
        bargap=0.08,
        showlegend=False,
        margin=dict(l=10, r=10, t=65, b=10),
        title_x=0,
    )
    year_figure.update_xaxes(range=[first_year - 0.5, last_year + 0.5], fixedrange=False)
    st.plotly_chart(year_figure, width="stretch", config={"displaylogo": False})

section_intro(
    "Most Played",
    "Top ten songs.",
)
top_songs = (
    music.nlargest(10, "Play Count")[["Song", "Artist", "Year", "Genre", "Play Count"]]
    .reset_index(drop=True)
)
st.dataframe(
    top_songs,
    hide_index=True,
    width="stretch",
    column_config={
        "Year": st.column_config.NumberColumn(format="%d"),
        "Play Count": st.column_config.NumberColumn(format="%,.0f"),
    },
)

section_intro(
    "Genres",
    "Genres shown here contain more than 100 songs in the full collection. "
    "the qualifying set stays fixed as the view changes.",
)
genre_view = st.selectbox("View", VIEW_NAMES, key="genre_view")
eligible_genres = qualifying_genres(music)
genre_stats = genre_summary(music, eligible_genres, select_view(music, genre_view))

if genre_stats.empty:
    st.info("No genres meet the full-collection threshold of more than 100 songs.")
else:
    size_data = genre_stats.sort_values("Songs", ascending=True)
    size_figure = px.bar(
        size_data,
        x="Songs",
        y="Genre",
        orientation="h",
        title=f"Collection size by genre · {genre_view}",
        color_discrete_sequence=[ACCENT],
    )
    size_figure.update_traces(hovertemplate="%{y}<br>%{x:,.0f} songs<extra></extra>")
    size_figure.update_layout(
        height=max(360, 34 * len(genre_stats)),
        showlegend=False,
        margin=dict(l=10, r=10, t=65, b=10),
        title_x=0,
    )
    st.plotly_chart(size_figure, width="stretch", config={"displaylogo": False})

    intensity_data = genre_stats.sort_values("Avg Plays / Song", ascending=True)
    intensity_figure = px.bar(
        intensity_data,
        x="Avg Plays / Song",
        y="Genre",
        orientation="h",
        title=f"Listening intensity by genre · {genre_view}",
        color_discrete_sequence=[NEUTRAL],
    )
    intensity_figure.update_traces(
        marker_color=NEUTRAL,
        hovertemplate="%{y}<br>%{x:.1f} average plays per song<extra></extra>",
    )
    intensity_figure.update_layout(
        height=max(360, 34 * len(genre_stats)),
        showlegend=False,
        margin=dict(l=10, r=10, t=65, b=10),
        title_x=0,
    )
    st.plotly_chart(intensity_figure, width="stretch", config={"displaylogo": False})

    st.subheader("Curation by Genre")
    st.markdown(
        '<p class="quiet">The share of each genre appearing in at least one playlist. '
        "Songs in multiple playlists count once.</p>",
        unsafe_allow_html=True,
    )
    curation_data = genre_stats.sort_values("Curation Rate", ascending=False)[
        ["Genre", "Curation Rate"]
    ]
    st.dataframe(
        curation_data,
        hide_index=True,
        width="stretch",
        column_config={
            "Curation Rate": st.column_config.ProgressColumn(
                format="percent", min_value=0, max_value=1
            )
        },
    )

section_intro("A Few Notes")
insight_columns = st.columns(3)
decade_counts = (valid_years // 10 * 10).astype(int).value_counts()
most_represented_decade = (
    "—"
    if decade_counts.empty
    else f"{decade_counts.idxmax()}–{decade_counts.idxmax() + 9}"
)
insight_columns[0].metric("Most represented decade", most_represented_decade)
insight_columns[1].metric("Median play count", f"{music['Play Count'].median():,.0f}")
top_playlist = playlist_stats["Avg Plays / Song"].idxmax()
insight_columns[2].metric(
    "Highest playlist average",
    top_playlist,
    delta=f"{playlist_stats.loc[top_playlist, 'Avg Plays / Song']:.1f} plays/song",
    delta_color="off",
)

st.caption(
    "Source: Songs_Playlists_with_Composer_Classical.xlsx · Playlist membership is manually curated · The workbook is read-only"
)
