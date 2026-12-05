from engine.time_of_day import DAY_DURATION

# Crops ordered best (highest value) to worst: Pumpkin, Tomato, Potato, Corn,
# Carrot, Wheat.  Lower-tier crops (toward Wheat) grow FASTER and yield MORE
# items, but each item is worth less; total value still descends best -> worst.
# Growth is a fraction of a day (`growth_ratio`) so it scales with day length;
# `growth_time` (seconds) is derived from DAY_DURATION.
# `model` is the OBJ filename (no extension) in assets/models; `scale` fits it.
CROP_DATA = {
    "pumpkin": {
        "name": "Pumpkin", "cost": 97, "yield": 3, "unit_price": 55,
        "growth_ratio": 0.35, "model": "Pumpkin Plant", "scale": 1.0,
    },
    "tomato": {
        "name": "Tomato", "cost": 85, "yield": 4, "unit_price": 34,
        "growth_ratio": 0.32, "model": "Tomato Plant", "scale": 0.9,
    },
    "potato": {
        "name": "Potato", "cost": 53, "yield": 6, "unit_price": 15,
        "growth_ratio": 0.29, "model": "Potato Plant", "scale": 0.95,
    },
    "corn": {
        "name": "Corn", "cost": 28, "yield": 9, "unit_price": 6,
        "growth_ratio": 0.26, "model": "Corn Stalk", "scale": 0.7,
    },
    "carrot": {
        "name": "Carrot", "cost": 19, "yield": 12, "unit_price": 3,
        "growth_ratio": 0.23, "model": "Carrot Plant", "scale": 1.0,
    },
    "wheat": {
        "name": "Wheat", "cost": 6, "yield": 16, "unit_price": 1,
        "growth_ratio": 0.20, "model": "Wheat Crop", "scale": 0.9,
    },
}

for _data in CROP_DATA.values():
    _data["growth_time"] = _data["growth_ratio"] * DAY_DURATION

# Display order for pickers: worst -> best (cheapest/fastest first, Wheat on top).
CROP_ORDER = ["wheat", "carrot", "corn", "potato", "tomato", "pumpkin"]

# Visual scale a crop starts at when first planted and the scale once mature.
SPROUT_SCALE = 0.45
MATURE_SCALE = 1.0


class Crop:
    def __init__(self, crop_id, elapsed=0.0):
        data = CROP_DATA.get(crop_id)
        if data is None:
            raise ValueError(f"Unknown crop: {crop_id}")
        self.id = crop_id
        self.name = data["name"]
        self.cost = data["cost"]
        self.base_yield = data["yield"]
        self.unit_price = data["unit_price"]
        self.growth_time = data["growth_time"]
        self.model = data["model"]
        self.model_scale = data["scale"]
        self.elapsed = float(elapsed)

    @property
    def sell_price(self):
        """Full value of a fully grown crop (base_yield * unit_price)."""
        return self.base_yield * self.unit_price

    @property
    def progress(self):
        if self.growth_time <= 0:
            return 1.0
        return min(1.0, self.elapsed / self.growth_time)

    @property
    def is_mature(self):
        return self.elapsed >= self.growth_time

    @property
    def yield_amount(self):
        """Items harvested, scaled by growth progress (rounded to nearest int)."""
        return round(self.base_yield * self.progress)

    def value(self, sell_multiplier=1.0):
        """Money earned for this crop at its current growth."""
        return round(self.yield_amount * self.unit_price * sell_multiplier)

    @property
    def scale(self):
        """Visual scale (model fit * growth progress) from sprout to mature."""
        growth = SPROUT_SCALE + (MATURE_SCALE - SPROUT_SCALE) * self.progress
        return self.model_scale * growth

    def grow(self, dt, grow_multiplier=1.0):
        if not self.is_mature:
            self.elapsed = min(self.growth_time, self.elapsed + dt * grow_multiplier)

    def to_dict(self):
        return {"id": self.id, "elapsed": self.elapsed}

    @classmethod
    def from_dict(cls, data):
        return cls(data["id"], elapsed=float(data.get("elapsed", 0.0)))

    @staticmethod
    def list_crops():
        return list(CROP_DATA.keys())
