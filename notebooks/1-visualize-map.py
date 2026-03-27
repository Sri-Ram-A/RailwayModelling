import streamlit as st
import pydeck as pdk
import json
from pathlib import Path
GEOJSON_FILE = Path().resolve().parent / "artifacts" / "export.geojson"
with open(str(GEOJSON_FILE), "r", encoding="utf-8") as f:
    data = json.load(f)
layer = pdk.Layer(
    "GeoJsonLayer",
    data,
    pickable=True,
    get_line_color=[255, 0, 0],   # Red color
    get_line_width=3,             # Thickness
    stroked=True,
    filled=False,
)
view_state = pdk.ViewState(latitude=12.97,longitude=77.59,zoom=11,)
st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state))