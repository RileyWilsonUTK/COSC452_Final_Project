BASE_TILE_COST = 25.0
TILE_COST_GROWTH = 1.5
START_PLOT_RADIUS = 1


def tile_cost(ring):
    """Cost of buying a tile in the given ring (grid distance from origin).

    Rings at or inside the starting plot are not for sale; the first buyable
    ring (just outside the plot) costs BASE_TILE_COST and grows per ring.
    """
    steps = max(0, int(ring) - (START_PLOT_RADIUS + 1))
    return round(BASE_TILE_COST * (TILE_COST_GROWTH ** steps))


class Economy:
    def __init__(self, start_money=200.0):
        self.money = start_money

    def can_afford(self, cost):
        return self.money >= cost

    def spend(self, cost):
        if self.can_afford(cost):
            self.money -= cost
            return True
        return False

    def earn(self, amount):
        self.money += amount
