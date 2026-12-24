"""Turns settings into aisles and locations."""
import random

from .catalog import BLOCK_REASONS

RACKS = {  # zone: rack type, width, depth, max kg, metres between levels
    "SHELVING": ("Bin shelving", 60, 45, 60, .45),
    "PALLET": ("Selective pallet racking", 95, 110, 1000, 1.7),
    "CHILLED": ("Chilled pallet racking", 95, 110, 900, 1.7),
    "HAZMAT": ("Pallet racking with spill trays", 95, 110, 800, 1.7),
}
AISLE_PITCH = 5.0   # metres from one aisle centre to the next
BIN_PITCH = 1.0     # metres per pair of bins (one left, one right)
DOCK_GAP = 14.0     # open floor between the docks and the racking
DOCKS, STAGES = 4, 4


def code(aisle, level, bin_):
    return f"{aisle:03d}-{level:02d}-{bin_:04d}"


def plan_aisles(cfg):
    """The aisle table: automatic, or exactly what the user drew."""
    if cfg.aisle_plan:
        return [dict(a, aisle=n) for n, a in enumerate(cfg.aisle_plan, 1)]
    rng = random.Random(f"layout-{cfg.seed}")
    n = cfg.aisles
    chilled = 1 if n >= 5 else 0
    chilled += n // 20
    hazmat = 1 if n >= 6 else 0
    shelving = max(1, round(n * .18)) if n >= 3 else 0
    zones = ["SHELVING"] * shelving + ["PALLET"] * (n - shelving - chilled - hazmat) + ["CHILLED"] * chilled + ["HAZMAT"] * hazmat
    closed = rng.choice([i for i, z in enumerate(zones) if z == "PALLET"][1:-1]) if cfg.irregular_aisles and n >= 10 else None
    plan = []
    for i, zone in enumerate(zones):
        first, last = 1, cfg.bins_per_aisle
        if cfg.irregular_aisles:
            roll = rng.random()
            if zone == "HAZMAT":
                last = max(first + 9, int(last * .4))
            elif zone == "CHILLED":
                last = max(first + 9, int(last * .6))
            elif roll < .25:                                   # stops early: an office or a pillar at the back
                last = max(first + 9, int(last * rng.choice([.6, .7, .8])))
            elif roll < .45 and last >= 40:                    # starts later: a walkway or battery station in front
                first = int(last * rng.choice([.1, .2, .3])) // 2 * 2 + 1
        levels = cfg.levels
        plan.append({"aisle": i + 1, "zone": zone, "first_bin": first, "last_bin": last, "levels": levels,
                     "is_open": i != closed})
    return plan


def build(cfg):
    """Returns (aisles, locations) as lists of dicts. Locations are ordered by pick sequence within a level."""
    rng = random.Random(f"bins-{cfg.seed}")
    aisles, locations = [], []
    for a in plan_aisles(cfg):
        rack, width, depth, kg, step = RACKS[a["zone"]]
        pairs = (a["last_bin"] - 1) // 2 - (a["first_bin"] - 1) // 2 + 1
        x = round(6 + (a["aisle"] - 1) * AISLE_PITCH, 2)
        aisles.append(dict(a, rack_type=rack, x_m=x, length_m=round(pairs * BIN_PITCH, 2), is_open=int(a["is_open"])))
        for level in range(1, a["levels"] + 1):
            for b in range(a["first_bin"], a["last_bin"] + 1):
                blocked = rng.random() * 100 < cfg.blocked_pct
                reason = rng.choice(BLOCK_REASONS) if blocked else None
                if not a["is_open"]:
                    blocked, reason = True, "AISLE_CLOSED"
                top = level == a["levels"]
                locations.append({
                    "location_code": code(a["aisle"], level, b),
                    "location_type": "PICK" if a["zone"] == "SHELVING" or level == 1 else "RESERVE",
                    "zone": a["zone"], "aisle": a["aisle"], "rack_level": level, "bin": b,
                    "width_cm": width, "depth_cm": depth,
                    "height_cm": 38 if a["zone"] == "SHELVING" else 190 if level == 1 else 200 if top else 160,
                    "max_weight_kg": kg - (200 if top and a["zone"] != "SHELVING" else 0),
                    "is_blocked": int(blocked), "block_reason": reason,
                    "x_m": round(x + (-1.7 if b % 2 else 1.7), 2),
                    "y_m": round(DOCK_GAP + (b - 1) // 2 * BIN_PITCH, 2),
                    "z_m": round((level - 1) * step, 2),
                })
    order = sorted(range(len(locations)), key=lambda i: (
        locations[i]["aisle"], locations[i]["y_m"] if locations[i]["aisle"] % 2 else -locations[i]["y_m"],
        locations[i]["rack_level"], locations[i]["bin"]))
    for seq, i in enumerate(order, 1):
        locations[i]["pick_sequence"] = seq

    right = max(a["x_m"] for a in aisles)
    def floor(kind, name, count, y, left, span):
        for i in range(count):
            locations.append({
                "location_code": f"{name}-{i + 1:02d}", "location_type": kind, "zone": "FLOOR", "aisle": None,
                "rack_level": None, "bin": None, "width_cm": 350, "depth_cm": 900, "height_cm": None, "max_weight_kg": None,
                "is_blocked": 0, "block_reason": None, "x_m": round(left + span * (i + .5) / count, 2), "y_m": y, "z_m": 0,
                "pick_sequence": None})
    floor("DOCK", "DOCK-IN", DOCKS, 3.0, 2, right * .42)
    floor("STAGING", "STAGE", STAGES, 3.0, right * .5, right * .4)
    floor("RETURNS", "RETURNS", 1, 3.0, right * .92, right * .08 + 3)
    for i, loc in enumerate(locations, 1):
        loc["location_id"] = i
    return aisles, locations
