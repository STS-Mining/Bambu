# Kenworth dash MagSafe holder
# 16mm ball mount, smaller dash boss, taller standoff
# Units: millimetres

import cadquery as cq
from math import radians, sin, cos
from pathlib import Path

SAVE_DIR = "909"
script_name = Path(__file__).stem
OUTPUT_FILE = f"{script_name}.stl"

# ----------------------------
# Measurements
# ----------------------------
SCREW_HOLE_DIAMETER = 6.5

REACH_TO_BALL_CENTER = 110.0
ANGLE_TOWARD_DRIVER = 22.0
UPWARD_ANGLE = 10.0

BALL_DIAMETER = 16.0
BALL_RADIUS = BALL_DIAMETER / 2

# Dash boss
BOSS_DIAMETER = 26.0          # smaller overall boss
BOSS_HEIGHT = 10.0            # taller standoff
BOSS_BOTTOM_DIAMETER = 18.0   # smaller tapered bottom
BOSS_BOTTOM_TAPER_HEIGHT = 3.0

# Arm
ARM_BASE_DIAMETER = 22.0
ARM_TIP_DIAMETER = 16.0

# Rib underneath
RIB_WIDTH = 8.0
RIB_HEIGHT = 7.0
RIB_LENGTH_FACTOR = 0.82

# Ball neck and collar
NECK_DIAMETER = 8.0
NECK_LENGTH = 8.0
COLLAR_DIAMETER = 20.0
COLLAR_THICKNESS = 3.0

# ----------------------------
# Direction vector
# ----------------------------
ay = radians(ANGLE_TOWARD_DRIVER)
az = radians(UPWARD_ANGLE)

direction = cq.Vector(
    cos(ay) * cos(az),
    sin(ay) * cos(az),
    sin(az)
).normalized()

ball_center = direction.multiply(REACH_TO_BALL_CENTER)

arm_start = cq.Vector(BOSS_HEIGHT, 0, 0)
arm_end = ball_center - direction.multiply(
    BALL_RADIUS + NECK_LENGTH + COLLAR_THICKNESS
)

arm_length = (arm_end - arm_start).Length

# ----------------------------
# Helper functions
# ----------------------------
def plane_at(point, normal):
    return cq.Plane(
        origin=point,
        normal=normal,
        xDir=cq.Vector(0, 0, 1)
    )

def safe_fillet(obj, radius):
    try:
        return obj.edges().fillet(radius)
    except Exception:
        return obj

# ----------------------------
# Dash boss with taller tapered standoff
# ----------------------------
boss = (
    cq.Workplane("YZ")
    .circle(BOSS_BOTTOM_DIAMETER / 2)
    .workplane(offset=BOSS_BOTTOM_TAPER_HEIGHT)
    .circle(BOSS_DIAMETER / 2)
    .loft(combine=True)
)

boss_top = (
    cq.Workplane("YZ")
    .workplane(offset=BOSS_BOTTOM_TAPER_HEIGHT)
    .circle(BOSS_DIAMETER / 2)
    .extrude(BOSS_HEIGHT - BOSS_BOTTOM_TAPER_HEIGHT)
)

boss = boss.union(boss_top)

# Centre screw hole
screw_cut = (
    cq.Workplane("YZ")
    .circle(SCREW_HOLE_DIAMETER / 2)
    .extrude(BOSS_HEIGHT + 4)
)

boss = boss.cut(screw_cut)

boss = safe_fillet(boss, 1.4)

# ----------------------------
# Main tapered arm
# ----------------------------
arm_plane = plane_at(arm_start, direction)

arm = (
    cq.Workplane(arm_plane)
    .circle(ARM_BASE_DIAMETER / 2)
    .workplane(offset=arm_length)
    .circle(ARM_TIP_DIAMETER / 2)
    .loft(combine=True)
)

arm = safe_fillet(arm, 1.5)

# ----------------------------
# Lower support rib
# ----------------------------
rib_start = arm_start + cq.Vector(0, 0, -8)
rib_end = arm_start + direction.multiply(arm_length * RIB_LENGTH_FACTOR) + cq.Vector(0, 0, -5)

rib_length = (rib_end - rib_start).Length
rib_direction = (rib_end - rib_start).normalized()

rib_plane = plane_at(rib_start, rib_direction)

rib = (
    cq.Workplane(rib_plane)
    .rect(RIB_WIDTH, RIB_HEIGHT)
    .workplane(offset=rib_length)
    .rect(2.0, 1.5)
    .loft(combine=True)
)

rib = safe_fillet(rib, 1.2)

# ----------------------------
# Collar behind ball
# ----------------------------
collar_center = arm_end + direction.multiply(COLLAR_THICKNESS / 2)

collar = (
    cq.Workplane(plane_at(arm_end, direction))
    .circle(COLLAR_DIAMETER / 2)
    .extrude(COLLAR_THICKNESS)
)

collar = safe_fillet(collar, 1.0)

# ----------------------------
# Neck
# ----------------------------
neck_start = arm_end + direction.multiply(COLLAR_THICKNESS)
neck_plane = plane_at(neck_start, direction)

neck = (
    cq.Workplane(neck_plane)
    .circle(NECK_DIAMETER / 2)
    .extrude(NECK_LENGTH)
)

neck = safe_fillet(neck, 0.8)

# ----------------------------
# 16mm ball
# ----------------------------
ball = (
    cq.Workplane("XY")
    .sphere(BALL_RADIUS)
    .translate((
        ball_center.x,
        ball_center.y,
        ball_center.z
    ))
)

# ----------------------------
# Combine everything
# ----------------------------
part = boss.union(arm).union(rib).union(collar).union(neck).union(ball)

part = safe_fillet(part, 0.6)

cq.exporters.export(part, str(OUTPUT_FILE))

print(f"Saved STL to: {OUTPUT_FILE}")
print(f"Screw hole: {SCREW_HOLE_DIAMETER}mm")
print(f"Dash boss diameter: {BOSS_DIAMETER}mm")
print(f"Dash boss height: {BOSS_HEIGHT}mm")
print(f"Ball diameter: {BALL_DIAMETER}mm")
print(f"Reach to ball centre: {REACH_TO_BALL_CENTER}mm")