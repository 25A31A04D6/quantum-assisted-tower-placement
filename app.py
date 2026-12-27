import streamlit as st
import folium
import requests
import os
import math
import xml.etree.ElementTree as ET

from dotenv import load_dotenv
from folium.plugins import Draw
from streamlit_folium import st_folium


# ============================================================
# LOAD ENVIRONMENT
# ============================================================

load_dotenv()

TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY")


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Quantum Tower Planner",
    page_icon="📡",
    layout="wide"
)


# ============================================================
# API URLS
# ============================================================

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

TOMTOM_URL = (
    "https://api.tomtom.com/traffic/services/4/" 
    "flowSegmentData/absolute/10/json"
)

OSM_MAP_URL = "https://api.openstreetmap.org/api/0.6/map"


HEADERS = {
    "User-Agent": "QuantumTowerPlanner/1.0"
}


# ============================================================
# SESSION STATE
# ============================================================

if "map_center" not in st.session_state:
    st.session_state.map_center = [16.5062, 80.6480]

if "zoom" not in st.session_state:
    st.session_state.zoom = 12

if "search_name" not in st.session_state:
    st.session_state.search_name = ""

if "selected_bounds" not in st.session_state:
    st.session_state.selected_bounds = None

if "gis_features" not in st.session_state:
    st.session_state.gis_features = []

if "gis_score" not in st.session_state:
    st.session_state.gis_score = 0

if "traffic_data" not in st.session_state:
    st.session_state.traffic_data = []

if "traffic_score" not in st.session_state:
    st.session_state.traffic_score = 0

if "road_points" not in st.session_state:
    st.session_state.road_points = []

if "combined_score" not in st.session_state:
    st.session_state.combined_score = 0


# ============================================================
# TITLE
# ============================================================

st.title("📡 Quantum Tower Planner")

st.write(
    "GIS-based demand analysis with real-time traffic "
    "and quantum-assisted cell-tower placement."
)


# ============================================================
# SEARCH LOCATION
# ============================================================

st.subheader("🔎 Search Location")

col1, col2 = st.columns([4, 1])

with col1:

    search_text = st.text_input(
        "Enter a location",
        value=st.session_state.search_name,
        placeholder="Example: Vijayawada, Andhra Pradesh"
    )

with col2:

    search_button = st.button(
        "Search",
        use_container_width=True
    )


if search_button:

    if search_text.strip() == "":
        st.warning("Please enter a location.")

    else:

        try:

            params = {
                "q": search_text,
                "format": "json",
                "limit": 1
            }

            response = requests.get(
                NOMINATIM_URL,
                params=params,
                headers=HEADERS,
                timeout=20
            )

            response.raise_for_status()

            results = response.json()

            if results:

                latitude = float(results[0]["lat"])
                longitude = float(results[0]["lon"])

                st.session_state.map_center = [
                    latitude,
                    longitude
                ]

                st.session_state.zoom = 14

                st.session_state.search_name = search_text

                st.success(
                    f"Location found: {results[0].get('display_name', search_text)}"
                )

            else:

                st.error(
                    "Location not found. Try another search."
                )

        except Exception as e:

            st.error(
                f"Search failed: {e}"
            )


# ============================================================
# MAIN MAP
# ============================================================

st.subheader("🗺️ Select Analysis Area")

m = folium.Map(
    location=st.session_state.map_center,
    zoom_start=st.session_state.zoom,
    control_scale=True
)


# ============================================================
# DRAW TOOLS
# ============================================================

Draw(
    export=False,
    draw_options={
        "polyline": False,
        "polygon": False,
        "circle": False,
        "marker": False,
        "circlemarker": False,
        "rectangle": True
    },
    edit_options={
        "edit": True,
        "remove": True
    }
).add_to(m)


# ============================================================
# SHOW PREVIOUSLY SELECTED RECTANGLE
# ============================================================

if st.session_state.selected_bounds:

    (
        min_lat,
        max_lat,
        min_lon,
        max_lon
    ) = st.session_state.selected_bounds

    folium.Rectangle(
        bounds=[
            [min_lat, min_lon],
            [max_lat, max_lon]
        ],
        color="red",
        weight=3,
        fill=True,
        fill_opacity=0.08,
        tooltip="Selected Analysis Area"
    ).add_to(m)


# ============================================================
# DISPLAY MAP
# ============================================================

map_data = st_folium(
    m,
    width=None,
    height=550,
    returned_objects=[
        "all_drawings",
        "last_active_drawing"
    ]
)


# ============================================================
# DETECT DRAWN RECTANGLE
# ============================================================

drawing = None

if map_data:

    last_active = map_data.get(
        "last_active_drawing"
    )

    if last_active:

        drawing = last_active

    else:

        all_drawings = map_data.get(
            "all_drawings"
        )

        if all_drawings:

            drawing = all_drawings[-1]


# ============================================================
# EXTRACT RECTANGLE COORDINATES
# ============================================================

if drawing:

    geometry = drawing.get("geometry")

    if geometry:

        geometry_type = geometry.get("type")

        coordinates = geometry.get("coordinates")

        if (
            geometry_type == "Polygon"
            and coordinates
        ):

            points = coordinates[0]

            lons = [
                point[0]
                for point in points
            ]

            lats = [
                point[1]
                for point in points
            ]

            min_lon = min(lons)
            max_lon = max(lons)

            min_lat = min(lats)
            max_lat = max(lats)

            st.session_state.selected_bounds = (
                min_lat,
                max_lat,
                min_lon,
                max_lon
            )

            # Clear old analysis when a new rectangle is drawn
            st.session_state.gis_features = []
            st.session_state.gis_score = 0
            st.session_state.traffic_data = []
            st.session_state.traffic_score = 0
            st.session_state.combined_score = 0


# ============================================================
# SHOW SELECTED AREA
# ============================================================

if st.session_state.selected_bounds:

    (
        min_lat,
        max_lat,
        min_lon,
        max_lon
    ) = st.session_state.selected_bounds

    st.success(
        "Rectangle detected successfully!"
    )

    st.write(
        f"*Latitude:* {min_lat:.6f} → {max_lat:.6f}"
    )

    st.write(
        f"*Longitude:* {min_lon:.6f} → {max_lon:.6f}"
    )

else:

    st.info(
        "Draw a rectangle on the map to select the analysis area."
    )

# ============================================================
# GIS DATA SECTION
# ============================================================

st.divider()

st.subheader("🏢 GIS Feature Analysis")

load_gis = st.button(
    "📍 Load GIS Locations",
    use_container_width=True
)


if load_gis:

    if not st.session_state.selected_bounds:

        st.warning(
            "Please draw a rectangle first."
        )

    else:

        (
            min_lat,
            max_lat,
            min_lon,
            max_lon
        ) = st.session_state.selected_bounds

        # ----------------------------------------------------
        # CHECK BBOX SIZE
        # ----------------------------------------------------

        lat_size = max_lat - min_lat
        lon_size = max_lon - min_lon

        if lat_size > 0.08 or lon_size > 0.08:

            st.error(
                "Selected area is too large for the direct "
                "OpenStreetMap API. Please draw a smaller rectangle."
            )

        else:

            with st.spinner(
                "Loading GIS locations and roads..."
            ):

                try:

                    # ------------------------------------------------
                    # OPENSTREETMAP BBOX
                    #
                    # Format:
                    # west,south,east,north
                    # ------------------------------------------------

                    osm_bbox = (
                        f"{min_lon},"
                        f"{min_lat},"
                        f"{max_lon},"
                        f"{max_lat}"
                    )

                    response = requests.get(
                        OSM_MAP_URL,
                        params={
                            "bbox": osm_bbox
                        },
                        headers=HEADERS,
                        timeout=60
                    )

                    response.raise_for_status()

                    root = ET.fromstring(
                        response.content
                    )

                    # ------------------------------------------------
                    # STORE ALL NODE COORDINATES
                    # ------------------------------------------------

                    node_coordinates = {}

                    for node in root.findall("node"):

                        node_id = node.get("id")

                        node_lat = node.get("lat")
                        node_lon = node.get("lon")

                        if (
                            node_id
                            and node_lat
                            and node_lon
                        ):

                            node_coordinates[node_id] = (
                                float(node_lat),
                                float(node_lon)
                            )

                    # ------------------------------------------------
                    # GIS FEATURES
                    # ------------------------------------------------

                    elements = []

                    # ------------------------------------------------
                    # ROAD POINTS
                    # ------------------------------------------------

                    road_points = []

                    # ------------------------------------------------
                    # PROCESS NODES
                    # ------------------------------------------------

                    for node in root.findall("node"):

                        tags = {}

                        for tag in node.findall("tag"):

                            key = tag.get("k")
                            value = tag.get("v")

                            if key and value:

                                tags[key] = value

                        # ------------------------------------------------
                        # GIS CATEGORIES
                        # ------------------------------------------------

                        useful_category = (
                            tags.get("amenity")
                            or tags.get("shop")
                            or tags.get("office")
                            or tags.get("tourism")
                            or tags.get("leisure")
                            or tags.get("public_transport")
                            or tags.get("building")
                        )

                        if useful_category:

                            node_lat = float(
                                node.get("lat")
                            )

                            node_lon = float(
                                node.get("lon")
                            )

                            elements.append(
                                {
                                    "type": "node",
                                    "lat": node_lat,
                                    "lon": node_lon,
                                    "tags": tags
                                }
                            )

                    # ------------------------------------------------
                    # PROCESS WAYS
                    # ------------------------------------------------

                    for way in root.findall("way"):

                        tags = {}

                        for tag in way.findall("tag"):

                            key = tag.get("k")
                            value = tag.get("v")

                            if key and value:

                                tags[key] = value

                        # ------------------------------------------------
                        # GET WAY NODE COORDINATES
                        # ------------------------------------------------

                        way_nodes = []

                        for nd in way.findall("nd"):

                            ref = nd.get("ref")

                            if ref in node_coordinates:

                                way_nodes.append(
                                    node_coordinates[ref]
                                )

                        if not way_nodes:

                            continue

                        # ------------------------------------------------
                        # ROAD / HIGHWAY
                        # ------------------------------------------------

                        highway = tags.get("highway")

                        if highway:

                            # Add several actual points from
                            # the road to the traffic list.

                            for point in way_nodes:

                                road_points.append(
                                    {
                                        "lat": point[0],
                                        "lon": point[1],
                                        "highway": highway
                                    }
                                )

                        # ------------------------------------------------
                        # GIS FEATURE
                        # ------------------------------------------------

                        useful_category = (
                            tags.get("amenity")
                            or tags.get("shop")
                            or tags.get("office")
                            or tags.get("tourism")
                            or tags.get("leisure")
                            or tags.get("public_transport")
                            or tags.get("building")
                        )

                        if not useful_category:

                            continue

                        # ------------------------------------------------
                        # CALCULATE WAY CENTER
                        # ------------------------------------------------

                        center_lat = (
                            sum(
                                point[0]
                                for point in way_nodes
                            )
                            / len(way_nodes)
                        )

                        center_lon = (
                            sum(
                                point[1]
                                for point in way_nodes
                            )
                            / len(way_nodes)
                        )

                        elements.append(
                            {
                                "type": "way",
                                "center": {
                                    "lat": center_lat,
                                    "lon": center_lon
                                },
                                "tags": tags
                            }
                        )

                    # ------------------------------------------------
                    # SAVE GIS FEATURES
                    # ------------------------------------------------

                    st.session_state.gis_features = (
                        elements
                    )

                    # ------------------------------------------------
                    # SAVE ROAD POINTS
                    # ------------------------------------------------

                    st.session_state.road_points = (
                        road_points
                    )

                    # ------------------------------------------------
                    # RESULTS
                    # ------------------------------------------------

                    st.success(
                        f"OpenStreetMap data loaded successfully! "
                        f"Found {len(elements)} GIS features "
                        f"and {len(road_points)} road points."
                    )

                except requests.exceptions.HTTPError as e:

                    st.error(
                        f"OpenStreetMap HTTP error: {e}"
                    )

                except Exception as e:

                    st.error(
                        f"OpenStreetMap request failed: {e}"
                    )

# ============================================================
# GIS SCORE CALCULATION
# ============================================================

features = st.session_state.gis_features

if features:

    # ----------------------------------------------------------
    # GIS WEIGHTS
    # ----------------------------------------------------------

    weights = {

        "hospital": 10,
        "clinic": 8,

        "school": 8,
        "college": 9,
        "university": 10,

        "marketplace": 9,
        "shopping_centre": 10,

        "bank": 7,
        "atm": 5,

        "restaurant": 5,
        "cafe": 4,
        "fast_food": 4,

        "bus_station": 10,
        "bus_stop": 6,

        "railway_station": 10,

        "police": 4,
        "fire_station": 5,

        "place_of_worship": 6,

        "office": 7,
        "industrial": 8,

        "hotel": 7,
        "supermarket": 8,
        "mall": 10,

        "fuel": 5,
        "parking": 3,

        "cinema": 8,
        "theatre": 7,

        "stadium": 10,
        "park": 3,

        "tourism": 6
    }

    raw_score = 0

    for feature in features:

        tags = feature.get(
            "tags",
            {}
        )

        feature_weight = 0

        # Check amenity
        amenity = tags.get("amenity")

        if amenity in weights:

            feature_weight = weights[amenity]

        # Check shop
        shop = tags.get("shop")

        if shop in weights:

            feature_weight = max(
                feature_weight,
                weights[shop]
            )

        # Check office
        office = tags.get("office")

        if office in weights:

            feature_weight = max(
                feature_weight,
                weights[office]
            )

        # Check tourism
        tourism = tags.get("tourism")

        if tourism in weights:

            feature_weight = max(
                feature_weight,
                weights[tourism]
            )

        # Check leisure
        leisure = tags.get("leisure")

        if leisure in weights:

            feature_weight = max(
                feature_weight,
                weights[leisure]
            )

        # Check public transport
        public_transport = tags.get(
            "public_transport"
        )

        if public_transport in weights:

            feature_weight = max(
                feature_weight,
                weights[public_transport]
            )

        # Building indicator
        building = tags.get("building")

        if building:

            feature_weight = max(
                feature_weight,
                2
            )

        raw_score += feature_weight

    # ----------------------------------------------------------
    # NORMALIZE SCORE
    # ----------------------------------------------------------

    gis_score = (
        100
        * (
            1
            - math.exp(
                -raw_score / 80
            )
        )
    )

    gis_score = min(
        100,
        max(
            0,
            gis_score
        )
    )

    st.session_state.gis_score = gis_score


# ============================================================
# GIS SUMMARY
# ============================================================

if features:

    st.write(
        f"### 📊 GIS Features Found: {len(features)}"
    )

    st.metric(
        "GIS Activity Score",
        f"{st.session_state.gis_score:.2f} / 100"
    )


# ============================================================
# GIS MAP WITH LOCATIONS
# ============================================================

if features:

    st.subheader("📍 GIS Locations")

    gis_map = folium.Map(
        location=st.session_state.map_center,
        zoom_start=15,
        control_scale=True
    )

    # ----------------------------------------------------------
    # DRAW SELECTED RECTANGLE
    # ----------------------------------------------------------

    if st.session_state.selected_bounds:

        (
            min_lat,
            max_lat,
            min_lon,
            max_lon
        ) = st.session_state.selected_bounds

        folium.Rectangle(
            bounds=[
                [min_lat, min_lon],
                [max_lat, max_lon]
            ],
            color="red",
            weight=3,
            fill=True,
            fill_opacity=0.05,
            tooltip="Analysis Area"
        ).add_to(gis_map)

    # ----------------------------------------------------------
    # ADD GIS MARKERS
    # ----------------------------------------------------------

    for feature in features[:500]:

        tags = feature.get(
            "tags",
            {}
        )

        # Get coordinates
        if feature.get("type") == "node":

            lat = feature.get("lat")
            lon = feature.get("lon")

        else:

            center = feature.get(
                "center",
                {}
            )

            lat = center.get("lat")
            lon = center.get("lon")

        if lat is None or lon is None:

            continue

        # ------------------------------------------------------
        # IDENTIFY CATEGORY
        # ------------------------------------------------------

        category = (
            tags.get("amenity")
            or tags.get("shop")
            or tags.get("office")
            or tags.get("tourism")
            or tags.get("leisure")
            or tags.get("public_transport")
            or tags.get("building")
            or "GIS feature"
        )

        name = (
            tags.get("name")
            or tags.get("brand")
            or tags.get("operator")
            or category
        )

        popup_text = (
            f"<b>{name}</b><br>"
            f"Category: {category}<br>"
            f"Latitude: {lat:.6f}<br>"
            f"Longitude: {lon:.6f}"
        )

        folium.Marker(
            location=[
                lat,
                lon
            ],
            popup=folium.Popup(
                popup_text,
                max_width=300
            ),
            tooltip=name,
            icon=folium.Icon(
                icon="info-sign"
            )
        ).add_to(gis_map)

    st_folium(
        gis_map,
        width=None,
        height=600
    )


# ============================================================
# TRAFFIC ANALYSIS
# ============================================================

st.divider()

st.subheader("🚗 Real-Time Road Traffic")


# ============================================================
# TOMTOM TRAFFIC FUNCTION
# ============================================================

def get_traffic_point(
    latitude,
    longitude
):

    if not TOMTOM_API_KEY:

        return None

    params = {

        "key": TOMTOM_API_KEY,

        "point": (
            f"{latitude},{longitude}"
        ),

        "unit": "KMPH"
    }

    try:

        response = requests.get(
            TOMTOM_URL,
            params=params,
            timeout=20
        )

        # Do not crash if a particular point
        # has no traffic information.

        if response.status_code != 200:

            return None

        data = response.json()

        flow = data.get(
            "flowSegmentData"
        )

        if not flow:

            return None

        current_speed = flow.get(
            "currentSpeed"
        )

        free_flow_speed = flow.get(
            "freeFlow"
        )

        if (
            current_speed is None
            or free_flow_speed is None
            or free_flow_speed <= 0
        ):

            return None

        # ----------------------------------------------------
        # CALCULATE CONGESTION SCORE
        # ----------------------------------------------------

        traffic_score = (
            1
            - (
                current_speed
                / free_flow_speed
            )
        )

        traffic_score = max(
            0,
            min(
                1,
                traffic_score
            )
        )

        return {

            "latitude": latitude,

            "longitude": longitude,

            "current_speed": current_speed,

            "free_flow_speed": free_flow_speed,

            "traffic_score": (
                traffic_score * 100
            )
        }

    except Exception:

        return None


# ============================================================
# TRAFFIC BUTTON
# ============================================================

traffic_button = st.button(
    "🚦 Analyze Traffic",
    use_container_width=True
)


# ============================================================
# RUN TRAFFIC ANALYSIS
# ============================================================

if traffic_button:

    if not st.session_state.selected_bounds:

        st.warning(
            "Please draw a rectangle first."
        )

    elif not TOMTOM_API_KEY:

        st.error(
            "TOMTOM_API_KEY was not found in your .env file."
        )

    elif not hasattr(
        st.session_state,
        "road_points"
    ) or not st.session_state.road_points:

        st.warning(
            "No road points are available. "
            "Please click '📍 Load GIS Locations' first."
        )

    else:

        road_points = (
            st.session_state.road_points
        )

        # ----------------------------------------------------
        # REMOVE DUPLICATE ROAD POINTS
        # ----------------------------------------------------

        unique_points = {}

        for point in road_points:

            key = (
                round(point["lat"], 5),
                round(point["lon"], 5)
            )

            if key not in unique_points:

                unique_points[key] = point

        road_points = list(
            unique_points.values()
        )

        # ----------------------------------------------------
        # LIMIT NUMBER OF TOMTOM REQUESTS
        # ----------------------------------------------------

        # TomTom should not be called hundreds of times.
        # Select at most 20 representative road points.

        max_points = 20

        if len(road_points) > max_points:

            step = (
                len(road_points)
                / max_points
            )

            selected_road_points = []

            for i in range(max_points):

                index = int(
                    i * step
                )

                selected_road_points.append(
                    road_points[index]
                )

        else:

            selected_road_points = road_points

        # ----------------------------------------------------
        # QUERY TOMTOM
        # ----------------------------------------------------

        with st.spinner(
            "Getting real-time traffic from road locations..."
        ):

            traffic_results = []

            progress = st.progress(0)

            total_points = len(
                selected_road_points
            )

            for index, point in enumerate(
                selected_road_points
            ):

                result = get_traffic_point(
                    point["lat"],
                    point["lon"]
                )

                if result:

                    result["road_type"] = (
                        point.get(
                            "highway",
                            "road"
                        )
                    )

                    traffic_results.append(
                        result
                    )

                progress.progress(
                    (index + 1)
                    / total_points
                )

            progress.empty()

        # ----------------------------------------------------
        # SAVE TRAFFIC RESULTS
        # ----------------------------------------------------

        st.session_state.traffic_data = (
            traffic_results
        )

        # ----------------------------------------------------
        # CALCULATE AVERAGE TRAFFIC SCORE
        # ----------------------------------------------------

        if traffic_results:

            avg_traffic_score = (
                sum(
                    item["traffic_score"]
                    for item in traffic_results
                )
                / len(traffic_results)
            )

            st.session_state.traffic_score = (
                avg_traffic_score
            )

            st.success(
                f"Traffic data received from "
                f"{len(traffic_results)} road locations."
            )

        else:

            st.session_state.traffic_score = 0

            st.warning(
                "TomTom did not return traffic data "
                "for the selected road locations. "
                "Try selecting an area containing a "
                "major road."
            )


# ============================================================
# TRAFFIC RESULTS
# ============================================================

traffic_results = (
    st.session_state.traffic_data
)


if traffic_results:

    st.subheader(
        "🚦 Traffic Results"
    )

    # --------------------------------------------------------
    # SCORE
    # --------------------------------------------------------

    st.metric(
        "Traffic Activity Score",
        f"{st.session_state.traffic_score:.2f} / 100"
    )

    st.write(
        "Higher score indicates greater road congestion."
    )

    # --------------------------------------------------------
    # TRAFFIC TABLE
    # --------------------------------------------------------

    traffic_table = []

    for item in traffic_results:

        traffic_table.append(
            {
                "Road Type": item.get(
                    "road_type",
                    "road"
                ),

                "Latitude": round(
                    item["latitude"],
                    6
                ),

                "Longitude": round(
                    item["longitude"],
                    6
                ),

                "Current Speed (km/h)": round(
                    item["current_speed"],
                    2
                ),

                "Free Flow (km/h)": round(
                    item["free_flow_speed"],
                    2
                ),

                "Traffic Score": round(
                    item["traffic_score"],
                    2
                )
            }
        )

    st.dataframe(
        traffic_table,
        use_container_width=True
    )

else:

    if st.session_state.selected_bounds:

        st.info(
            "Click '🚦 Analyze Traffic' to calculate "
            "the real-time traffic score."
        )


# ============================================================
# COMBINED DEMAND SCORE
# ============================================================

st.divider()

st.subheader("📊 Combined Demand Score")

gis_score_value = (
    st.session_state.gis_score
)

traffic_score_value = (
    st.session_state.traffic_score
)


# GIS + Traffic
combined_score = (
    0.50 * gis_score_value
    + 0.50 * traffic_score_value
)

st.session_state.combined_score = (
    combined_score
)


# ============================================================
# SCORE DISPLAY
# ============================================================

col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "GIS Score",
        f"{gis_score_value:.2f}"
    )

with col2:

    st.metric(
        "Traffic Score",
        f"{traffic_score_value:.2f}"
    )

with col3:

    st.metric(
        "Combined Demand Score",
        f"{combined_score:.2f}"
    )


# ============================================================
# DEMAND INTERPRETATION
# ============================================================

if combined_score >= 75:

    st.success(
        "🔥 HIGH DEMAND AREA — strong candidate "
        "for additional tower capacity."
    )

elif combined_score >= 50:

    st.warning(
        "🟠 MEDIUM DEMAND AREA — moderate "
        "tower demand."
    )

elif combined_score > 0:

    st.info(
        "🟡 LOW DEMAND AREA — relatively lower "
        "activity based on available GIS and traffic data."
    )

else:

    st.info(
        "Draw a rectangle and run the GIS and "
        "traffic analysis to calculate demand."
    )


# ============================================================
# NEXT STEP
# ============================================================

st.divider()

st.subheader(
    "⚛️ Quantum Optimization"
)

st.write(
    "The combined demand score will be used in the "
    "next stage to generate candidate tower locations "
    "and formulate the tower placement problem as a QUBO "
    "for QAOA optimization."
)