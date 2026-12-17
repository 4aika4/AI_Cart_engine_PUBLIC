"""Průjezd jednosměrným okruhem od startu doleva. Souřadnice jsou (řádek, sloupec)."""
from constants import tilesides, TILESIZE

Cell = tuple[int, int]
DIRECTIONS = {"L": (0, -1, "R"), "R": (0, 1, "L"), "T": (-1, 0, "B"), "B": (1, 0, "T")}


def lap_route(grid, finish: Cell) -> list[Cell]:
    """Projít navazující otevřené strany dlaždic a vyžádat cíl těsně před startem."""
    starts = [(r, c) for r, line in enumerate(grid) for c, name in enumerate(line) if name == "road_dirt42"]
    if len(starts) != 1:
        raise ValueError("Chybí jednoznačný start.")
    start = current = starts[0]
    route: list[Cell] = []
    direction = "L"
    while True:
        dr, dc, incoming = DIRECTIONS[direction]
        r, c = current = current[0] + dr, current[1] + dc
        if not (0 <= r < len(grid) and 0 <= c < len(grid[r])):
            raise ValueError(f"Okruh opouští mapu u {current}.")
        exits = DIRECTIONS.keys() - set(tilesides[grid[r][c]])
        if incoming not in exits or len(exits) != 2 or current in route:
            raise ValueError(f"Okruh nenavazuje na {current}. Zkontrolujte mapu.")
        if current == start:
            break
        route.append(current)
        direction, = exits - {incoming}
    if not route or route[-1] != finish:
        raise ValueError(f"Cíl okruhu musí být před startem na {route[-1]}. Pro jiný cíl zvolte POLÍČKO.")
    return route


def cell(pos) -> Cell:
    return int(pos[1] // TILESIZE), int(pos[0] // TILESIZE)

