import math


# ============================================================
# DISTANCE CALCULATION
# ============================================================

def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Returns distance between two latitude/longitude points in meters.
    """

    R = 6371000  # Earth radius in meters

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    dlat = lat2 - lat1
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


# ============================================================
# CREATE DEMAND GRID
# ============================================================

def create_demand_grid(
    south,
    west,
    north,
    east,
    gis_features=None,
    traffic_score=0,
    rows=5,
    cols=5
):
    """
    Creates a spatial demand grid inside the selected rectangle.

    GIS features increase demand around their locations.
    Traffic score contributes to every cell.
    """

    if gis_features is None:
        gis_features = []

    grid = []

    lat_step = (north - south) / rows
    lon_step = (east - west) / cols

    # Normalize overall traffic score
    traffic_component = max(0, min(100, float(traffic_score)))

    for r in range(rows):

        for c in range(cols):

            cell_south = south + r * lat_step
            cell_north = south + (r + 1) * lat_step

            cell_west = west + c * lon_step
            cell_east = west + (c + 1) * lon_step

            center_lat = (cell_south + cell_north) / 2
            center_lon = (cell_west + cell_east) / 2

            # ------------------------------------------------
            # GIS DEMAND
            # ------------------------------------------------

            gis_demand = 0

            for feature in gis_features:

                try:

                    feature_lat = float(feature.get("lat"))
                    feature_lon = float(feature.get("lon"))

                except:
                    continue

                # Check whether feature is inside this cell
                if (
                    cell_south <= feature_lat <= cell_north
                    and cell_west <= feature_lon <= cell_east
                ):

                    weight = float(
                        feature.get("weight", 10)
                    )

                    gis_demand += weight

            # ------------------------------------------------
            # NORMALIZE GIS DEMAND
            # ------------------------------------------------

            gis_score = min(100, gis_demand)

            # ------------------------------------------------
            # COMBINED DEMAND
            # ------------------------------------------------

            combined_demand = (
                0.60 * gis_score
                + 0.40 * traffic_component
            )

            grid.append(
                {
                    "row": r,
                    "col": c,
                    "lat": center_lat,
                    "lon": center_lon,
                    "gis_score": round(gis_score, 2),
                    "traffic_score": round(
                        traffic_component, 2
                    ),
                    "demand": round(
                        combined_demand, 2
                    )
                }
            )

    return grid


# ============================================================
# ESTIMATE REQUIRED TOWERS
# ============================================================

def estimate_required_towers(
    demand_grid,
    coverage_per_tower=120
):
    """
    Estimates the number of towers based on
    total spatial demand.

    This is a prototype planning model.
    """

    if not demand_grid:
        return 1

    total_demand = sum(
        cell["demand"]
        for cell in demand_grid
    )

    required = math.ceil(
        total_demand / coverage_per_tower
    )

    # Keep a reasonable prototype range
    required = max(1, min(required, 10))

    return required


# ============================================================
# DYNAMIC CANDIDATE TOWER GENERATION
# ============================================================

def generate_candidate_towers(
    demand_grid,
    required_towers,
    candidate_multiplier=3,
    minimum_distance=300
):
    """
    Generates candidate tower locations dynamically
    from high-demand regions.

    No predefined coordinates are used.
    """

    if not demand_grid:
        return []

    # --------------------------------------------------------
    # Sort demand cells from highest to lowest
    # --------------------------------------------------------

    sorted_cells = sorted(
        demand_grid,
        key=lambda x: x["demand"],
        reverse=True
    )

    # We intentionally create MORE candidates
    # than the number of towers eventually required.

    target_candidates = max(
        required_towers + 2,
        required_towers * candidate_multiplier
    )

    candidates = []

    # --------------------------------------------------------
    # Select spatially separated high-demand cells
    # --------------------------------------------------------

    for cell in sorted_cells:

        if len(candidates) >= target_candidates:
            break

        lat = cell["lat"]
        lon = cell["lon"]

        too_close = False

        for candidate in candidates:

            distance = haversine_distance(
                lat,
                lon,
                candidate["lat"],
                candidate["lon"]
            )

            if distance < minimum_distance:

                too_close = True
                break

        if too_close:
            continue

        candidates.append(
            {
                "id": f"T{len(candidates) + 1}",
                "lat": lat,
                "lon": lon,
                "demand": cell["demand"],
                "gis_score": cell["gis_score"],
                "traffic_score": cell["traffic_score"]
            }
        )

    # --------------------------------------------------------
    # If too few candidates were generated,
    # add remaining high-demand cells.
    # --------------------------------------------------------

    if len(candidates) < required_towers:

        for cell in sorted_cells:

            if len(candidates) >= required_towers:
                break

            already_exists = any(
                abs(c["lat"] - cell["lat"]) < 0.00001
                and abs(c["lon"] - cell["lon"]) < 0.00001
                for c in candidates
            )

            if already_exists:
                continue

            candidates.append(
                {
                    "id": f"T{len(candidates) + 1}",
                    "lat": cell["lat"],
                    "lon": cell["lon"],
                    "demand": cell["demand"],
                    "gis_score": cell["gis_score"],
                    "traffic_score": cell["traffic_score"]
                }
            )

    return candidates


# ============================================================
# COVERAGE MATRIX
# ============================================================

def calculate_coverage_matrix(
    candidates,
    demand_grid,
    coverage_radius=1000
):
    """
    Determines which demand cells are covered by
    each candidate tower.
    """

    matrix = {}

    for candidate in candidates:

        matrix[candidate["id"]] = {}

        for i, cell in enumerate(demand_grid):

            distance = haversine_distance(
                candidate["lat"],
                candidate["lon"],
                cell["lat"],
                cell["lon"]
            )

            if distance <= coverage_radius:

                matrix[candidate["id"]][i] = 1

            else:

                matrix[candidate["id"]][i] = 0

    return matrix


# ============================================================
# INTERFERENCE MATRIX
# ============================================================

def calculate_interference_matrix(
    candidates,
    interference_distance=500
):
    """
    Creates pairwise interference penalties.

    Towers closer than the threshold receive
    higher interference penalty.
    """

    matrix = {}

    for i in range(len(candidates)):

        for j in range(i + 1, len(candidates)):

            t1 = candidates[i]
            t2 = candidates[j]

            distance = haversine_distance(
                t1["lat"],
                t1["lon"],
                t2["lat"],
                t2["lon"]
            )

            if distance < interference_distance:

                penalty = round(
                    (interference_distance - distance)
                    / interference_distance,
                    3
                )

            else:

                penalty = 0

            key = (
                t1["id"],
                t2["id"]
            )

            matrix[key] = penalty

    return matrix