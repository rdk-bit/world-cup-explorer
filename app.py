"""World Cup Explorer: a Streamlit web app.

Filter every men's and women's FIFA World Cup by gender, year and country,
and see the results on an interactive map geocoded with the Nominatim API.

Run locally with:  streamlit run app.py
"""

from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from geopy.extra.rate_limiter import RateLimiter
from geopy.geocoders import Nominatim
from streamlit_folium import st_folium

DATA = Path(__file__).parent / "data"

st.set_page_config(page_title="World Cup Explorer", page_icon="⚽", layout="wide")


# ---------- Data ----------
@st.cache_data
def load_data():
    df = pd.read_csv(DATA / "world_cups.csv")
    df["hosts"] = df["host_country"].str.split(";")
    df["host_country"] = df["host_country"].str.replace(";", " & ")

    teams = pd.read_csv(DATA / "teams.csv")
    hosts = df.set_index(["year", "gender"])["hosts"]
    teams["host"] = [t in hosts[(y, g)] for t, y, g in zip(teams["team"], teams["year"], teams["gender"])]
    return df, teams


df, teams = load_data()


# ---------- Geocoding (Nominatim: max 1 request per second) ----------
HISTORICAL_NAMES = {
    "West Germany": "Germany", "East Germany": "Germany", "Czechoslovakia": "Czech Republic",
    "Soviet Union": "Russia", "Yugoslavia": "Serbia", "Serbia and Montenegro": "Serbia",
    "Zaire": "Democratic Republic of the Congo", "Dutch East Indies": "Indonesia",
    "Republic of Ireland": "Ireland", "Chinese Taipei": "Taiwan",
}

_geocode = RateLimiter(
    Nominatim(user_agent="world-cup-explorer-portfolio").geocode, min_delay_seconds=1
)


@st.cache_data(show_spinner=False)
def get_coords(query):
    """Return (lat, lon) for a place name, or None if it can't be found."""
    query = HISTORICAL_NAMES.get(query, query)
    try:
        location = _geocode(query, timeout=10)
    except Exception:
        return None
    return (location.latitude, location.longitude) if location else None


# ---------- Filters ----------
def filter_world_cups(gender, year=None, country=None):
    result = df[df["gender"] == gender]
    if year is not None:
        result = result[result["year"] == year]
    if country:
        played = set(teams.loc[teams["team"] == country, ["year", "gender"]].itertuples(index=False, name=None))
        result = result[[(y, g) in played or country in h
                         for y, g, h in zip(result["year"], result["gender"], result["hosts"])]]
    return result


def team_results(gender, year=None, country=None):
    result = teams[teams["gender"] == gender]
    if year is not None:
        result = result[result["year"] == year]
    if country:
        result = result[result["team"] == country]
    return result[["year", "team", "stage_reached", "place", "matches_played", "host"]].reset_index(drop=True)


# ---------- Map ----------
STAGE_COLOURS = {"final": "gold", "third-place match": "orange", "final round": "orange",
                 "semi-finals": "orange", "quarter-finals": "purple", "round of 16": "cadetblue",
                 "second group stage": "cadetblue", "group stage": "gray"}


def build_map(tournaments, country=None, show_teams=False):
    m = folium.Map(location=[20, 0], zoom_start=2)
    points = []

    if show_teams and len(tournaments) == 1:
        row = tournaments.iloc[0]
        for _, t in team_results(row["gender"], row["year"]).iterrows():
            coords = get_coords(t["team"])
            if coords:
                folium.CircleMarker(
                    coords, radius=7, fill=True, fill_opacity=0.8,
                    color=STAGE_COLOURS.get(t["stage_reached"], "gray"),
                    tooltip=f"{t['team']}: place {t['place']} ({t['stage_reached']})",
                ).add_to(m)
                points.append(coords)

    for _, row in tournaments.iterrows():
        summary = (f"<b>{row['gender']}'s World Cup {row['year']}</b><br>Host: {row['host_country']}"
                   f"<br>Winner: {row['winner']}<br>Runner-up: {row['runner_up']}")
        for host in row["hosts"]:
            coords = get_coords(host)
            if coords:
                folium.Marker(coords, popup=folium.Popup(summary, max_width=250),
                              tooltip=f"Host: {host} ({row['year']})",
                              icon=folium.Icon(color="blue", icon="flag")).add_to(m)
                points.append(coords)

        coords = (get_coords(f"{row['final_stadium']}, {row['final_city']}")
                  or get_coords(row["final_city"]))
        if coords:
            folium.Marker(coords,
                          popup=folium.Popup(f"<b>Final venue</b><br>{row['final_stadium']}, "
                                             f"{row['final_city']}<br>{summary}", max_width=250),
                          tooltip=f"Final: {row['final_stadium']} ({row['year']})",
                          icon=folium.Icon(color="red", icon="star")).add_to(m)
            points.append(coords)

    if country:
        coords = get_coords(country)
        if coords:
            folium.Marker(coords, tooltip=f"Selected country: {country}",
                          icon=folium.Icon(color="green", icon="user")).add_to(m)
            points.append(coords)

    if len(points) > 1:
        m.fit_bounds(points, padding=(30, 30))
    elif points:
        m.location, m.zoom_start = points[0], 5
    return m


# ---------- Page ----------
st.title("⚽ World Cup Explorer")
st.caption("Every men's (1930–2022) and women's (1991–2023) FIFA World Cup. "
           "Locations geocoded with the Nominatim (OpenStreetMap) API.")

with st.sidebar:
    st.header("Filters")
    gender = st.radio("Gender", ["Men", "Women"], horizontal=True)
    years = sorted(df.loc[df["gender"] == gender, "year"], reverse=True)
    year = st.selectbox("Year", ["Any"] + years)
    countries = sorted(set(teams.loc[teams["gender"] == gender, "team"])
                       | set(df.loc[df["gender"] == gender, "hosts"].explode()))
    country = st.selectbox("Country", ["Any"] + countries)
    st.markdown("**Map key:** 🔵 host · 🔴 final venue · 🟢 selected country. "
                "For a single year, every team is shown as a dot coloured by how far it got: "
                "gold = final, orange = semi-finals, purple = quarter-finals, "
                "blue = round of 16 / second round, grey = group stage.")

year = None if year == "Any" else year
country = None if country == "Any" else country

results = filter_world_cups(gender, year, country)

if results.empty:
    st.warning("No matching World Cups found. Try a different combination.")
    st.stop()

# Headline numbers
c1, c2, c3 = st.columns(3)
if year is not None:
    row = results.iloc[0]
    c1.metric("Winner", row["winner"])
    c2.metric("Runner-up", row["runner_up"])
    c3.metric("Host", row["host_country"])
elif country:
    record = team_results(gender, country=country)
    best = record["place"].str.split("–").str[0].astype(int).min() if not record.empty else None
    c1.metric("Appearances", len(record))
    c2.metric("Titles", int((record["place"] == "1").sum()))
    c3.metric("Best finish", f"Place {best}" if best else "Did not play")
else:
    c1.metric("Tournaments", len(results))
    top = results["winner"].value_counts()
    c2.metric("Most titles", f"{top.index[0]} ({top.iloc[0]})")
    host_wins = sum(w in h for w, h in zip(results["winner"], results["hosts"]))
    c3.metric("Host nation won", f"{host_wins} time{'' if host_wins == 1 else 's'}")

left, right = st.columns([3, 2])

with left:
    st.subheader("Map")
    if year is not None:
        st.caption("Looking up every team's location takes up to a minute the first time; after that it's instant.")
    with st.spinner("Geocoding locations..."):
        m = build_map(results, country, show_teams=year is not None)
    st_folium(m, height=520, use_container_width=True, returned_objects=[])

with right:
    if year is not None or country:
        st.subheader("Team results")
        st.dataframe(team_results(gender, year, country), hide_index=True, width="stretch")
    st.subheader("Tournaments")
    st.dataframe(results[["year", "host_country", "winner", "runner_up", "final_stadium", "final_city"]],
                 hide_index=True, width="stretch")

st.caption("Team results for 1930–2022 derived from the Fjelstul World Cup Database (CC BY-SA 4.0).")
