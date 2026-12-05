from engine.economy import tile_cost


class ExpansionController:
    """Manages highlightable/buyable expansion tiles around a selected tile."""

    def __init__(self, radius=2):
        self.radius = radius
        self.allowed = []

    def clear(self):
        for tile in self.allowed:
            tile.set_expand_candidate(False)
        self.allowed = []

    def refresh(self, selected_tile, generator, active):
        self.clear()
        if not active or selected_tile is None:
            return self.allowed

        for tile in generator.neighbors(selected_tile, self.radius):
            if not tile.owned:
                tile.set_expand_candidate(True)
                self.allowed.append(tile)
        return self.allowed

    def is_allowed(self, tile):
        return tile in self.allowed

    def cost_for(self, tile):
        return tile_cost(tile.ring())

    def try_buy(self, tile, economy):
        """Attempt to buy `tile`. Returns (success, cost)."""
        if not self.is_allowed(tile):
            return False, 0
        cost = self.cost_for(tile)
        if not economy.spend(cost):
            return False, cost
        tile.set_owned(True)
        self.allowed.remove(tile)
        return True, cost
