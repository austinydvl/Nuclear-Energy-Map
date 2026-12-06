import json
import requests
import pandas as pd
import pycountry

from io import StringIO

# Wikipedia source
URL = "https://en.wikipedia.org/wiki/List_of_countries_by_electricity_consumption"

# Input and output files
GEOJSON_FILE = "data/countries_with_energy.geojson"

# Assumption: one reactor produces approximately 8 TWh annually
TWH_PER_REACTOR = 8

# Special country names used by Wikipedia
ALIASES = {
    "United States": "USA",
    "Russia": "RUS",
    "South Korea": "KOR",
    "North Korea": "PRK",
    "Iran": "IRN",
    "Syria": "SYR",
    "Venezuela": "VEN",
    "Bolivia": "BOL",
    "Ivory Coast": "CIV",
    "Czech Republic": "CZE",
    "Turkey": "TUR",
    "Tanzania": "TZA",
    "Vietnam": "VNM",
    "Laos": "LAO",
    "Moldova": "MDA",
    "Brunei": "BRN",
    "Palestine": "PSE",
    "Taiwan": "TWN",
    "Congo (Democratic Republic)": "COD",
    "Congo (Republic)": "COG",
    "Cape Verde": "CPV",
    "Congo": None
}


def get_country_code(country_name):

    if country_name in ALIASES:
        return ALIASES[country_name]

    try:
        return pycountry.countries.lookup(country_name).alpha_3
    except LookupError:
        return None


print("Downloading electricity consumption data...")

response = requests.get(
    URL,
    headers={"User-Agent": "NuclearEnergyMap/1.0"},
    timeout=30
)
response.raise_for_status()

tables = pd.read_html(StringIO(response.text))

# Find the country consumption table
df = None

for table in tables:

    columns = table.columns

    if isinstance(columns, pd.MultiIndex):
        names = [
            " ".join(
                str(part) for part in column
                if "Unnamed" not in str(part)
            ).strip()
            for column in columns
        ]
    else:
        names = [str(column) for column in columns]

    location_col = next(
        (i for i, name in enumerate(names)
         if "location" in name.lower()),
        None
    )

    consumption_col = next(
        (i for i, name in enumerate(names)
         if "consumption" in name.lower()
         and "capita" not in name.lower()),
        None
    )

    year_col = next(
        (i for i, name in enumerate(names)
         if "year" in name.lower()),
        None
    )

    if location_col is not None and consumption_col is not None:

        df = table.copy()
        df.columns = names

        location_col = names[location_col]
        consumption_col = names[consumption_col]
        year_col = names[year_col] if year_col is not None else None

        break

if df is None:
    raise ValueError("Could not find the Wikipedia consumption table.")

# Load existing country map
print("Loading GeoJSON...")

with open(GEOJSON_FILE, "r", encoding="utf-8") as file:
    geojson = json.load(file)

# Create a dictionary of electricity data
energy_data = {}

for _, row in df.iterrows():

    country_name = str(row[location_col]).strip()

    if country_name.lower() == "world":
        continue

    code = get_country_code(country_name)

    if not code:
        print(f"Could not identify country: {country_name}")
        continue

    consumption = pd.to_numeric(
        str(row[consumption_col]).replace(",", ""),
        errors="coerce"
    )

    if pd.isna(consumption):
        continue

    year = (
        row[year_col]
        if year_col is not None
        else None
    )

    if pd.isna(year):
        year = None
    else:
        year = int(year)

    energy_data[code] = {
        "consumption": float(consumption),
        "year": year
    }

# Add data to each country
matched = 0

for feature in geojson["features"]:

    properties = feature["properties"]

    code = properties.get("ISO3166-1-Alpha-3")

    if code in energy_data:

        consumption = energy_data[code]["consumption"]

        properties["electricity_consumption_twh"] = consumption

        properties["electricity_consumption_year"] = (
            energy_data[code]["year"]
        )

        properties["estimated_nuclear_reactors"] = (
            consumption / TWH_PER_REACTOR
        )

        matched += 1

    else:

        properties["electricity_consumption_twh"] = None
        properties["electricity_consumption_year"] = None
        properties["estimated_nuclear_reactors"] = None

# Save updated GeoJSON
with open(GEOJSON_FILE, "w", encoding="utf-8") as file:
    json.dump(geojson, file, indent=2, ensure_ascii=False)

print("\nFinished!")
print(f"Countries matched: {matched}")
print(f"Countries in map: {len(geojson['features'])}")
print(f"Countries in Wikipedia table: {len(energy_data)}")
print(f"Assumed production per reactor: {TWH_PER_REACTOR} TWh/year")
print(f"Updated file: {GEOJSON_FILE}")