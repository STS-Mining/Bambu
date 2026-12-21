from pathlib import Path
from trimesh.creation import box
from trimesh.boolean import difference
from pathlib import Path
from trimesh.boolean import difference

# =========================
# SETTINGS - millimetres
# =========================

LENGTH = 140
WIDTH = 88
HEIGHT = 40

WALL_THICKNESS = 2


SAVE_DIR = Path("909/detector")
SAVE_DIR.mkdir(parents=True, exist_ok=True)

script_name = Path(__file__).stem
OUTPUT_FILE = SAVE_DIR / f"{script_name}.stl"

# =========================
# MAIN BODY
# =========================

outer = box(extents=[LENGTH, WIDTH, HEIGHT])

# Hollow centre through the length
inner = box(extents=[
    LENGTH + 2,
    WIDTH - WALL_THICKNESS * 2,
    HEIGHT - WALL_THICKNESS * 2
])


# =========================
# BOOLEAN CUTS
# =========================

shape = difference(
    [outer, inner],
    engine="manifold"
)

shape.export(OUTPUT_FILE)

print(f"Saved STL to: {OUTPUT_FILE.resolve()}")