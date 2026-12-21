# World Cup Explorer

A Python tool that filters FIFA World Cup data by **year**, **country** and **gender**, and shows the results on an interactive map. Locations of the host countries, final stadiums and the selected country are geocoded with the **Nominatim (OpenStreetMap) API**.

## Features
- Data loading, cleaning and quality checks with **pandas** (co-hosted tournaments, duplicate and missing-value checks)
- Quick analysis: most titles by country, and how often the host nation wins
- Every team that played in each tournament, with the stage it reached and its finishing place
- Filtering by gender, year and country: pick a year to see the full standings, or a country to see its record across every World Cup
- Most appearances and best finish by country
- Geocoding with **geopy / Nominatim**, rate-limited to 1 request per second and cached
- Interactive **folium** map with markers for hosts (blue), final venues (red) and the selected country (green); for a single year, every team is plotted and coloured by how far it got
- Dropdown controls with **ipywidgets**

## Run the website (Streamlit)
```bash
pip install -r requirements.txt
streamlit run app.py
```
The app opens in your browser at http://localhost:8501.

## Run the notebook
```bash
pip install pandas geopy folium ipywidgets jupyter
jupyter notebook world_cup_explorer.ipynb
```
Run the cells from top to bottom. Geocoding needs an internet connection.

## Data
- `data/world_cups.csv`: every men's (1930–2022) and women's (1991–2023) World Cup with host, winner, runner-up and final venue
- `data/teams.csv`: 657 team appearances with stage reached, matches played and finishing place. The place is exact for the top four; for other teams it is the range of places shared by everyone knocked out at the same stage (e.g. `5–8` for quarter-finalists)

Team results for 1930–2022 are derived from the [Fjelstul World Cup Database](https://github.com/jfjelstul/worldcup) (CC BY-SA 4.0). The 2023 Women's World Cup results were added separately.


<img width="862" height="397" alt="image" src="https://github.com/user-attachments/assets/0ffb484f-5b85-46ef-90ac-306d8f8296cc" />

