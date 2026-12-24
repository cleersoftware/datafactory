"""What you can tweak, with limits, and the ready-made sizes."""
from dataclasses import asdict, dataclass, field, fields
from datetime import date, timedelta

# name: (lowest, highest)
LIMITS = {
    "days": (7, 730), "aisles": (2, 40), "bins_per_aisle": (10, 999), "levels": (2, 10), "blocked_pct": (0, 30),
    "skus": (20, 10000), "clients": (1, 12), "orders_per_day": (5, 5000), "fill_pct": (20, 95),
    "growth_pct": (-50, 200), "seed": (0, 999_999_999),
}
CHOICES = {"staffing": ("lean", "normal", "generous"), "mistakes": ("few", "typical", "many")}
ZONES = ("SHELVING", "PALLET", "CHILLED", "HAZMAT")
MAX_LOCATIONS = 100_000
MAX_ORDERS = 1_500_000


class ConfigError(ValueError):
    """A setting that can't work. The message is written for the person using the app."""


@dataclass
class Config:
    name: str = "Warehouse"
    seed: int = 1
    start_date: str = ""          # empty: so that the data ends today
    days: int = 90
    aisles: int = 12
    bins_per_aisle: int = 100
    levels: int = 5
    irregular_aisles: bool = True  # some aisles shorter, some starting later, one closed
    blocked_pct: float = 2
    skus: int = 800
    clients: int = 8
    orders_per_day: int = 400
    fill_pct: float = 70           # how full the reserve racking should be
    staffing: str = "normal"
    growth_pct: float = 10         # change in daily orders from the first day to the last
    seasonality: bool = True
    mistakes: str = "typical"      # count differences, short deliveries, damage
    messy: bool = False            # leave data-entry problems in the master data
    aisle_plan: list = field(default_factory=list)  # one dict per aisle to replace the automatic layout

    @classmethod
    def from_dict(cls, data):
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known}).checked()

    def to_dict(self):
        return asdict(self)

    @property
    def first_day(self):
        return date.fromisoformat(self.start_date)

    @property
    def last_day(self):
        return self.first_day + timedelta(days=self.days - 1)

    def checked(self):
        """Validate, fill in the start date and return self."""
        self.name = " ".join(str(self.name).split())[:60] or "Warehouse"
        whole = {"days", "aisles", "bins_per_aisle", "levels", "skus", "clients", "orders_per_day", "seed"}
        for key, (low, high) in LIMITS.items():
            label = key.replace("_pct", " percentage").replace("_", " ")
            try:
                value = float(getattr(self, key))
                value = int(value) if key in whole else value
            except (TypeError, ValueError, OverflowError):
                raise ConfigError(f"{label.capitalize()} must be a number.") from None
            if not low <= value <= high:
                raise ConfigError(f"{label.capitalize()} must be between {low:,} and {high:,}.")
            setattr(self, key, value)
        for key, options in CHOICES.items():
            if getattr(self, key) not in options:
                raise ConfigError(f"{key.capitalize()} must be one of: {', '.join(options)}.")
        if not self.start_date:
            self.start_date = (date.today() - timedelta(days=self.days - 1)).isoformat()
        try:
            first = date.fromisoformat(str(self.start_date))
        except ValueError:
            raise ConfigError("Start date must look like 2026-01-31.") from None
        if not 2000 <= first.year <= 2100:
            raise ConfigError("Start date must be between 2000 and 2100.")
        self.start_date = first.isoformat()
        if self.days * self.orders_per_day > MAX_ORDERS:
            raise ConfigError(f"Days times orders per day can be at most {MAX_ORDERS:,}. Lower one of them.")
        self.aisle_plan = [self._check_aisle(i, row) for i, row in enumerate(self.aisle_plan or [], 1)]
        if self.aisle_plan:
            self.aisles = len(self.aisle_plan)
            if not LIMITS["aisles"][0] <= self.aisles <= LIMITS["aisles"][1]:
                raise ConfigError("Aisles must be between 2 and 40.")
            size = sum((a["last_bin"] - a["first_bin"] + 1) * a["levels"] for a in self.aisle_plan)
        else:
            size = self.aisles * self.bins_per_aisle * self.levels
        if size > MAX_LOCATIONS:
            raise ConfigError(f"That is {size:,} locations. The most is {MAX_LOCATIONS:,}.")
        if self.aisle_plan and not any(a["is_open"] and a["zone"] == "PALLET" for a in self.aisle_plan):
            raise ConfigError("Keep at least one open pallet aisle. Pallets need somewhere to go.")
        return self

    @staticmethod
    def _check_aisle(number, row):
        try:
            aisle = {"zone": str(row["zone"]), "first_bin": int(row["first_bin"]), "last_bin": int(row["last_bin"]),
                     "levels": int(row["levels"]), "is_open": bool(row.get("is_open", True))}
        except (KeyError, TypeError, ValueError):
            raise ConfigError(f"Aisle {number}: first bin, last bin and levels must be whole numbers.") from None
        if aisle["zone"] not in ZONES:
            raise ConfigError(f"Aisle {number}: the zone must be one of {', '.join(ZONES)}.")
        if not 1 <= aisle["first_bin"] < aisle["last_bin"] <= 9999:
            raise ConfigError(f"Aisle {number}: the last bin must be higher than the first, and at most 9999.")
        if not 2 <= aisle["levels"] <= 10:
            raise ConfigError(f"Aisle {number}: levels must be between 2 and 10.")
        return aisle


PRESETS = {
    "small": {"label": "Small", "about": "A first look. Opens in anything, even a spreadsheet.",
              "settings": dict(aisles=6, bins_per_aisle=60, levels=4, skus=200, clients=4, orders_per_day=80, days=30)},
    "medium": {"label": "Medium", "about": "A quarter of a busy year. Good for most work.",
               "settings": dict(aisles=12, bins_per_aisle=100, levels=5, skus=800, clients=8, orders_per_day=400, days=90)},
    "large": {"label": "Large", "about": "A full year with every season in it. Made for performance work.",
              "settings": dict(aisles=16, bins_per_aisle=120, levels=6, skus=2000, clients=12, orders_per_day=500, days=365)},
}
