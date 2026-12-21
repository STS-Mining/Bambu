from pathlib import Path
import math
import numpy as np
import trimesh
from shapely.geometry import Polygon
from trimesh.creation import extrude_polygon, cylinder
from trimesh.boolean import union, difference
from trimesh.transformations import rotation_matrix

# =========================================================
# USER SETTINGS - millimetres
# =========================================================

BASE_LENGTH = 100.0
BASE_WIDTH = 35.0
BASE_THICKNESS = BASE_WIDTH * 0.25

BASE_HOLE_DIAMETER = 6.0
BASE_HOLE_FROM_BACK = 10.0

PHONE_HOLE_DIAMETER = 24.0

UPRIGHT_HEIGHT = 100.0
UPRIGHT_THICKNESS = BASE_THICKNESS * 1.25
UPRIGHT_WIDTH = BASE_WIDTH
UPRIGHT_TOP_RADIUS = 6.0

UPRIGHT_LEAN_ANGLE = - 30.0
UPRIGHT_OVERLAP = 3.0

# Support gusset
SUPPORT_BACK_FROM_UPRIGHT = 75.0
SUPPORT_HEIGHT = 20.0
SUPPORT_WIDTH = BASE_WIDTH
SUPPORT_OVERLAP = 2.0

SAVE_DIR = "909"
script_name = Path(__file__).stem
OUTPUT_FILE = f"{script_name}.stl"

# =========================================================
# CREATE STRAIGHT BASE WITH ROUNDED FRONT
# =========================================================

def create_base_shape():
    pts = [
        (0, -BASE_WIDTH / 2),
        (BASE_LENGTH, -BASE_WIDTH / 2),
        (BASE_LENGTH, BASE_WIDTH / 2),
        (0, BASE_WIDTH / 2),
        (0, -BASE_WIDTH / 2)
    ]

    return Polygon(pts)

base_2d = create_base_shape()
base = extrude_polygon(base_2d, BASE_THICKNESS, engine="earcut")

# =========================================================
# BASE 6MM HOLE
# =========================================================

base_hole = cylinder(
    radius=BASE_HOLE_DIAMETER / 2,
    height=BASE_THICKNESS + 4,
    sections=64
)

base_hole.apply_translation([
    BASE_HOLE_FROM_BACK,
    0,
    BASE_THICKNESS / 2
])

# =========================================================
# UPRIGHT PLATE WITH ROUNDED TOP
# =========================================================

def create_rounded_top_upright():
    t = UPRIGHT_THICKNESS
    h = UPRIGHT_HEIGHT
    r = min(UPRIGHT_TOP_RADIUS, t / 2, h / 2)

    left = -t / 2
    right = t / 2
    bottom = 0
    top = h

    pts = [
        (left, bottom),
        (right, bottom),
        (right, top - r),
    ]

    for a in np.linspace(0, 90, 16):
        ar = math.radians(a)
        pts.append((
            right - r + r * math.cos(ar),
            top - r + r * math.sin(ar)
        ))

    pts.append((left + r, top))

    for a in np.linspace(90, 180, 16):
        ar = math.radians(a)
        pts.append((
            left + r + r * math.cos(ar),
            top - r + r * math.sin(ar)
        ))

    pts.append((left, bottom))

    profile = Polygon(pts)

    upright_mesh = extrude_polygon(profile, UPRIGHT_WIDTH, engine="earcut")

    upright_mesh.apply_transform(
        rotation_matrix(math.radians(90), [1, 0, 0])
    )

    upright_mesh.apply_translation([
        0,
        UPRIGHT_WIDTH / 2,
        0
    ])

    return upright_mesh

upright_x = BASE_LENGTH - UPRIGHT_THICKNESS / 2
upright_z = BASE_THICKNESS - UPRIGHT_OVERLAP

upright_pivot = [
    BASE_LENGTH - UPRIGHT_THICKNESS,
    0,
    BASE_THICKNESS - UPRIGHT_OVERLAP
]

upright = create_rounded_top_upright()

upright.apply_translation([
    upright_x,
    0,
    upright_z
])

upright.apply_transform(
    rotation_matrix(
        math.radians(-UPRIGHT_LEAN_ANGLE),
        [0, 1, 0],
        point=upright_pivot
    )
)

# =========================================================
# SUPPORT GUSSET
# =========================================================

def rotate_y_point(point, angle_deg, pivot):
    angle = math.radians(angle_deg)

    x, y, z = point
    px, py, pz = pivot

    x -= px
    z -= pz

    xr = x * math.cos(angle) + z * math.sin(angle)
    zr = -x * math.sin(angle) + z * math.cos(angle)

    return [
        xr + px,
        y + py,
        zr + pz
    ]

def create_support():
    upright_base_x = BASE_LENGTH - UPRIGHT_THICKNESS

    bottom_back_x = upright_base_x - SUPPORT_BACK_FROM_UPRIGHT
    bottom_front_x = upright_base_x + SUPPORT_OVERLAP

    bottom_z = BASE_THICKNESS - SUPPORT_OVERLAP

    top_point = [
        upright_base_x + SUPPORT_OVERLAP,
        0,
        BASE_THICKNESS + SUPPORT_HEIGHT
    ]

    top_point = rotate_y_point(
        top_point,
        -UPRIGHT_LEAN_ANGLE,
        upright_pivot
    )

    y1 = -SUPPORT_WIDTH / 2
    y2 = SUPPORT_WIDTH / 2

    vertices = [
        [bottom_back_x,  y1, bottom_z],
        [bottom_front_x, y1, bottom_z],
        [top_point[0],   y1, top_point[2]],

        [bottom_back_x,  y2, bottom_z],
        [bottom_front_x, y2, bottom_z],
        [top_point[0],   y2, top_point[2]],
    ]

    faces = [
        [0, 1, 2],
        [3, 5, 4],

        [0, 3, 4],
        [0, 4, 1],

        [1, 4, 5],
        [1, 5, 2],

        [2, 5, 3],
        [2, 3, 0],
    ]

    return trimesh.Trimesh(vertices=vertices, faces=faces, process=True)

support = create_support()

# =========================================================
# UPRIGHT 24MM HOLE
# =========================================================

upright_hole = cylinder(
    radius=PHONE_HOLE_DIAMETER / 2,
    height=UPRIGHT_THICKNESS + 40,
    sections=128
)

upright_hole.apply_transform(
    rotation_matrix(math.radians(90), [0, 1, 0])
)

upright_hole.apply_translation([
    upright_x,
    0,
    upright_z + UPRIGHT_HEIGHT / 1.6
])

upright_hole.apply_transform(
    rotation_matrix(
        math.radians(-UPRIGHT_LEAN_ANGLE),
        [0, 1, 0],
        point=upright_pivot
    )
)

# =========================================================
# COMBINE AND CUT
# =========================================================

combined = union(
    [base, upright, support],
    engine="manifold"
)

final = difference(
    [
        combined,
        base_hole,
        upright_hole
    ],
    engine="manifold"
)

# =========================================================
# EXPORT STL
# =========================================================

output_path = Path(SAVE_DIR) / OUTPUT_FILE
output_path.parent.mkdir(parents=True, exist_ok=True)

final.export(str(output_path))

print(f"✅ STL saved as: {output_path}")