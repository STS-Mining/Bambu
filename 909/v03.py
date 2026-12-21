from pathlib import Path
import numpy as np
import trimesh
from trimesh.transformations import rotation_matrix

# =========================================================
# Kenworth dash MagSafe holder - 16mm ball mount
# Units: millimetres
# =========================================================

SAVE_DIR = "909"
script_name = Path(__file__).stem
OUTPUT_FILE = f"{script_name}.stl"

# ---- User measurements ----
SCREW_DIAMETER = 6.0
SCREW_CLEARANCE = 0.5
DASH_STANDOFF = 8.0
PHONE_DISTANCE_FROM_DASH = 110.0

# ---- Ball mount settings ----
BALL_DIAMETER = 16.0
BALL_RADIUS = BALL_DIAMETER / 2
BALL_NECK_RADIUS = 5.0
BALL_NECK_LENGTH = 8.0
BALL_BASE_RADIUS = 12.0

# ---- Tuning ----
ANGLE_TOWARD_DRIVER_DEG = 22.0
UPWARD_ANGLE_DEG = 10.0
ARM_RADIUS = 8.0
MOUNT_BOSS_DIAMETER = 34.0
REAR_LOCK_NUB_DIAMETER = 16.0
SEGMENTS = 96

# X = out from dash, Y = toward driver/right, Z = up

def align_z_to_vector(mesh, vector, origin=(0, 0, 0)):
    vector = np.asarray(vector, dtype=float)
    vector = vector / np.linalg.norm(vector)

    z = np.array([0.0, 0.0, 1.0])
    axis = np.cross(z, vector)
    dot = float(np.dot(z, vector))

    if np.linalg.norm(axis) < 1e-9:
        if dot < 0:
            mesh.apply_transform(rotation_matrix(np.pi, [1, 0, 0], point=origin))
        return mesh

    angle = np.arccos(np.clip(dot, -1.0, 1.0))
    mesh.apply_transform(rotation_matrix(angle, axis, point=origin))
    return mesh


def make_ring_cylinder(outer_r, inner_r, depth, sections=96):
    verts = []
    faces = []
    z0, z1 = -depth / 2, depth / 2

    for z in (z0, z1):
        for r in (outer_r, inner_r):
            for i in range(sections):
                a = 2 * np.pi * i / sections
                verts.append([r * np.cos(a), r * np.sin(a), z])

    def idx(layer, ring, i):
        return layer * sections * 2 + ring * sections + (i % sections)

    for i in range(sections):
        j = i + 1

        faces.append([idx(0, 0, i), idx(0, 0, j), idx(1, 0, j)])
        faces.append([idx(0, 0, i), idx(1, 0, j), idx(1, 0, i)])

        faces.append([idx(0, 1, j), idx(0, 1, i), idx(1, 1, i)])
        faces.append([idx(0, 1, j), idx(1, 1, i), idx(1, 1, j)])

        faces.append([idx(0, 0, j), idx(0, 0, i), idx(0, 1, i)])
        faces.append([idx(0, 0, j), idx(0, 1, i), idx(0, 1, j)])

        faces.append([idx(1, 0, i), idx(1, 0, j), idx(1, 1, j)])
        faces.append([idx(1, 0, i), idx(1, 1, j), idx(1, 1, i)])

    return trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)


def make_cylinder_between(p1, p2, radius, sections=64):
    p1 = np.array(p1, dtype=float)
    p2 = np.array(p2, dtype=float)
    v = p2 - p1
    length = np.linalg.norm(v)

    cyl = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
    align_z_to_vector(cyl, v)
    cyl.apply_translation((p1 + p2) / 2)
    return cyl


# ---- Arm direction ----
length = PHONE_DISTANCE_FROM_DASH
angle_y = np.deg2rad(ANGLE_TOWARD_DRIVER_DEG)
angle_z = np.deg2rad(UPWARD_ANGLE_DEG)

end = np.array([
    length * np.cos(angle_y) * np.cos(angle_z),
    length * np.sin(angle_y) * np.cos(angle_z),
    length * np.sin(angle_z),
])

start = np.array([DASH_STANDOFF / 2, 0, 0])
arm_vector = end - start
arm_unit = arm_vector / np.linalg.norm(arm_vector)

# ---- Dash screw mounting boss ----
mount = make_ring_cylinder(
    outer_r=MOUNT_BOSS_DIAMETER / 2,
    inner_r=(SCREW_DIAMETER + SCREW_CLEARANCE) / 2,
    depth=DASH_STANDOFF,
    sections=SEGMENTS,
)
align_z_to_vector(mount, [1, 0, 0])
mount.apply_translation([DASH_STANDOFF / 2, 0, 0])

# ---- Anti-rotation lower pad ----
nub = trimesh.creation.cylinder(
    radius=REAR_LOCK_NUB_DIAMETER / 2,
    height=4.0,
    sections=64
)
align_z_to_vector(nub, [1, 0, 0])
nub.apply_translation([2.0, 0, -24.0])

# ---- Main arm ----
arm = make_cylinder_between(start, end, ARM_RADIUS, sections=64)

# ---- Lower support rib ----
rib_start = np.array([DASH_STANDOFF, 0, -12])
rib_end = end * 0.72 + np.array([0, 0, -14])
rib = make_cylinder_between(rib_start, rib_end, 4.5, sections=32)

# ---- Ball mount neck ----
neck_start = end
neck_end = end + arm_unit * BALL_NECK_LENGTH
neck = make_cylinder_between(neck_start, neck_end, BALL_NECK_RADIUS, sections=64)

# ---- Rounded base collar before ball ----
base = trimesh.creation.cylinder(
    radius=BALL_BASE_RADIUS,
    height=5.0,
    sections=96
)
align_z_to_vector(base, arm_unit)
base.apply_translation(end + arm_unit * 2.5)

# ---- 16mm ball ----
ball = trimesh.creation.uv_sphere(
    radius=BALL_RADIUS,
    count=[64, 32]
)
ball.apply_translation(neck_end + arm_unit * BALL_RADIUS)

# ---- Join all parts ----
mesh = trimesh.util.concatenate([
    mount,
    nub,
    arm,
    rib,
    base,
    neck,
    ball
])

mesh.process(validate=True)

Path(SAVE_DIR).mkdir(parents=True, exist_ok=True)
stl_path = Path(SAVE_DIR) / OUTPUT_FILE
mesh.export(stl_path)

print(f"Saved STL to: {stl_path.resolve()}")
print("Measurements:")
print(f"- Screw clearance hole: {SCREW_DIAMETER + SCREW_CLEARANCE:.1f} mm")
print(f"- Reach from dash: {PHONE_DISTANCE_FROM_DASH:.1f} mm")
print(f"- Ball diameter: {BALL_DIAMETER:.1f} mm")
print(f"- Angle toward driver: {ANGLE_TOWARD_DRIVER_DEG:.1f} degrees")
print(f"- Upward angle: {UPWARD_ANGLE_DEG:.1f} degrees")