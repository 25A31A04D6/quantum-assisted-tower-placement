import math
import numpy as np

from qiskit.primitives import StatevectorSampler
from qiskit_optimization import QuadraticProgram

from qiskit_optimization.algorithms import MinimumEigenOptimizer
from qiskit_optimization.minimum_eigensolvers import QAOA
from qiskit_optimization.optimizers import COBYLA


# ============================================================
# DISTANCE FUNCTION
# ============================================================

def distance_km(lat1, lon1, lat2, lon2):

    R = 6371.0

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        +
        math.cos(lat1_rad)
        * math.cos(lat2_rad)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return R * c


# ============================================================
# GENERATE DEMAND GRID
# ============================================================

def generate_demand_points(bounds):

    south, west, north, east = bounds

    # 6 x 6 demand grid
    rows = 6
    cols = 6

    demand_points = []

    for r in range(rows):

        lat = south + (
            (r + 0.5) / rows
        ) * (north - south)

        for c in range(cols):

            lon = west + (
                (c + 0.5) / cols
            ) * (east - west)

            demand_points.append(
                {
                    "lat": lat,
                    "lon": lon
                }
            )

    return demand_points


# ============================================================
# GENERATE CANDIDATE TOWERS
# ============================================================

def generate_candidate_towers(
    bounds,
    demand_score,
    traffic_score,
    gis_score
):

    south, west, north, east = bounds

    # --------------------------------------------------------
    # COMBINED DEMAND
    # --------------------------------------------------------

    combined = (
        0.4 * gis_score
        + 0.4 * traffic_score
        + 0.2 * demand_score
    )

    combined = max(
        0,
        min(
            100,
            combined
        )
    )

    # --------------------------------------------------------
    # ESTIMATE REQUIRED TOWERS
    # --------------------------------------------------------

    if combined < 20:

        required_towers = 2

    elif combined < 40:

        required_towers = 3

    elif combined < 60:

        required_towers = 4

    elif combined < 80:

        required_towers = 5

    else:

        required_towers = 6

    # --------------------------------------------------------
    # CANDIDATE COUNT
    # --------------------------------------------------------

    candidate_count = max(
        required_towers * 2,
        6
    )

    candidate_count = min(
        candidate_count,
        12
    )

    # --------------------------------------------------------
    # GRID SIZE
    # --------------------------------------------------------

    rows = math.ceil(
        math.sqrt(candidate_count)
    )

    cols = math.ceil(
        candidate_count / rows
    )

    lat_step = (
        north - south
    ) / (rows + 1)

    lon_step = (
        east - west
    ) / (cols + 1)

    candidates = []

    candidate_id = 1

    # --------------------------------------------------------
    # CREATE DYNAMIC CANDIDATES
    # --------------------------------------------------------

    for r in range(rows):

        for c in range(cols):

            if candidate_id > candidate_count:
                break

            lat = (
                south
                + (r + 1) * lat_step
            )

            lon = (
                west
                + (c + 1) * lon_step
            )

            # ----------------------------------------------
            # Spatial variation
            # ----------------------------------------------

            variation = (
                ((r + 1) * 7)
                +
                ((c + 1) * 11)
            ) % 20

            local_demand = (
                combined
                + variation
                - 10
            )

            local_demand = max(
                0,
                min(
                    100,
                    local_demand
                )
            )

            candidates.append(
                {
                    "id": candidate_id,
                    "lat": lat,
                    "lon": lon,
                    "demand": local_demand
                }
            )

            candidate_id += 1

    return (
        candidates,
        required_towers
    )


# ============================================================
# BUILD QUBO
# ============================================================

def build_qubo(
    candidates,
    required_towers,
    coverage_weight=1.0,
    interference_weight=0.4
):

    n = len(candidates)

    qp = QuadraticProgram(
        "Quantum Tower Placement"
    )

    # --------------------------------------------------------
    # BINARY VARIABLES
    # --------------------------------------------------------

    for i in range(n):

        qp.binary_var(
            name=f"x_{i}"
        )

    # --------------------------------------------------------
    # LINEAR DEMAND REWARD
    # --------------------------------------------------------

    linear = {}

    for i, candidate in enumerate(
        candidates
    ):

        demand = candidate["demand"]

        linear[f"x_{i}"] = (
            -coverage_weight * demand
        )

    # --------------------------------------------------------
    # INTERFERENCE PENALTY
    # --------------------------------------------------------

    quadratic = {}

    for i in range(n):

        for j in range(i + 1, n):

            c1 = candidates[i]
            c2 = candidates[j]

            distance = distance_km(
                c1["lat"],
                c1["lon"],
                c2["lat"],
                c2["lon"]
            )

            # ----------------------------------------------
            # Strong penalty for nearby towers
            # ----------------------------------------------

            if distance < 0.5:

                interference = 5.0

            elif distance < 1.0:

                interference = 3.0

            elif distance < 2.0:

                interference = 1.0

            else:

                interference = 0.1

            quadratic[
                (
                    f"x_{i}",
                    f"x_{j}"
                )
            ] = (
                interference_weight
                * interference
            )

    # --------------------------------------------------------
    # MINIMIZE QUBO
    # --------------------------------------------------------

    qp.minimize(
        linear=linear,
        quadratic=quadratic
    )

    # --------------------------------------------------------
    # EXACT NUMBER OF TOWERS
    # --------------------------------------------------------

    qp.linear_constraint(

        linear={
            f"x_{i}": 1
            for i in range(n)
        },

        sense="==",

        rhs=required_towers,

        name="tower_count"
    )

    return qp


# ============================================================
# RUN QAOA
# ============================================================

def run_qaoa(qp):

    sampler = StatevectorSampler(
        seed=42
    )

    qaoa = QAOA(

        sampler=sampler,

        optimizer=COBYLA(),

        reps=1
    )

    optimizer = MinimumEigenOptimizer(
        qaoa
    )

    result = optimizer.solve(
        qp
    )

    selected = []

    for i, value in enumerate(
        result.x
    ):

        if round(value) == 1:

            selected.append(i)

    return (
        result,
        selected
    )


# ============================================================
# CALCULATE COVERAGE
# ============================================================

def calculate_coverage(
    selected_towers,
    demand_points,
    coverage_radius_km=1.5
):

    if not demand_points:

        return 0.0

    if not selected_towers:

        return 0.0

    covered_points = 0

    for point in demand_points:

        minimum_distance = min(

            distance_km(
                point["lat"],
                point["lon"],
                tower["lat"],
                tower["lon"]
            )

            for tower in selected_towers

        )

        if minimum_distance <= coverage_radius_km:

            covered_points += 1

    coverage = (
        covered_points
        /
        len(demand_points)
    ) * 100

    return max(
        0.0,
        min(
            100.0,
            coverage
        )
    )


# ============================================================
# CALCULATE INTERFERENCE
# ============================================================

def calculate_interference(
    selected_towers
):

    if len(selected_towers) < 2:

        return 0.0

    interference_values = []

    for i in range(
        len(selected_towers)
    ):

        for j in range(
            i + 1,
            len(selected_towers)
        ):

            tower1 = selected_towers[i]
            tower2 = selected_towers[j]

            distance = distance_km(

                tower1["lat"],
                tower1["lon"],

                tower2["lat"],
                tower2["lon"]
            )

            # ----------------------------------------------
            # Convert distance to interference
            # ----------------------------------------------

            if distance < 0.25:

                interference = 100.0

            elif distance < 0.5:

                interference = 80.0

            elif distance < 1.0:

                interference = 50.0

            elif distance < 2.0:

                interference = 25.0

            else:

                interference = 5.0

            interference_values.append(
                interference
            )

    if not interference_values:

        return 0.0

    return sum(
        interference_values
    ) / len(
        interference_values
    )


# ============================================================
# COMPLETE OPTIMIZATION PIPELINE
# ============================================================


# ============================================================
# COMPLETE OPTIMIZATION PIPELINE
# ============================================================

def optimize_towers(
    bounds,
    demand_score,
    traffic_score,
    gis_score,
    gis_features=None,
    traffic_data=None
):

    # --------------------------------------------------------
    # SAFETY: DEFAULT DATA
    # --------------------------------------------------------

    if gis_features is None:
        gis_features = []

    if traffic_data is None:
        traffic_data = []

    # --------------------------------------------------------
    # 1. GENERATE CANDIDATE TOWERS
    # --------------------------------------------------------

    candidates, required_towers = generate_candidate_towers(
        bounds,
        demand_score,
        traffic_score,
        gis_score
    )

    # --------------------------------------------------------
    # 2. BUILD QUBO
    # --------------------------------------------------------

    qp = build_qubo(
        candidates,
        required_towers
    )

    # --------------------------------------------------------
    # 3. RUN QAOA
    # --------------------------------------------------------

    result, selected_indices = run_qaoa(qp)

    # --------------------------------------------------------
    # 4. EXTRACT SELECTED TOWERS
    # --------------------------------------------------------

    selected_towers = []

    for i in selected_indices:

        if 0 <= i < len(candidates):

            selected_towers.append(
                candidates[i]
            )

    # --------------------------------------------------------
    # 5. RETURN EVERYTHING
    # --------------------------------------------------------

    return {

        "candidates": candidates,

        "required_towers": required_towers,

        "selected_towers": selected_towers,

        "qubo": qp,

        "result": result,

        # Keep source data available for
        # later coverage calculation

        "gis_features": gis_features,

        "traffic_data": traffic_data

    }