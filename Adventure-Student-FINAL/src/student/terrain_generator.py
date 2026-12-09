"""TODO: generate canonical terrain deterministically from specification and seed."""
import random

from src.api import Terrain, TerrainGenerationSpec, GenerationFailure
from src.api._values import TerrainTopology



class TerrainGenerator:
    """Keep state local; identical inputs must also agree across fresh instances."""

    def __init__(self) -> None:
        #raise NotImplementedError("TODO TerrainGenerator: implement constructor and generate_terrain")
        pass

    def generate_terrain(self, specification: TerrainGenerationSpec, seed: int) -> Terrain:
        # This workbench accepts only its documented public introductory family.
        # raise NotImplementedError("TODO TerrainGenerator.generate_terrain")

        rng = random.Random(seed)

        rows = specification.rows
        columns = specification.columns
        minimum = specification.min_open_tiles
        maximum = specification._max_open_tiles

        topology = specification.topology

        #determine teh required # of open tiles

        if topology == TerrainTopology.STRAIGHT_PATH:
            minimum = max(minimum, 2)

        elif topology == TerrainTopology.BENT_PATH:
            minimum = max(minimum, 3)

        elif topology == TerrainTopology.BRANCHING_TREE:
            minimum = max(minimum, 4)

        if minimum > maximum:
            raise GenerationFailure("TerrainGenerator", "Impossible open-tile requirements.")

        count = rng.randit(minimum, maximum)

        #start w blocked map, like tanan jd blocked
        grid = [
            ["#" for _ in range(columns)]
        ]

        # ------STRIAGHT PATH---------
        if topology == TerrainTopology.STRAIGHT_PATH:

            choices = []

            if count <= columns:
                choices.append("horizontal")

            if count <= rows:
                choices.append("vertical")

            if not choices:
                raise GenerationFailure("TerrainGenerator", "Straight path does not fit the board.")


            direction = rng.choice(choices)

            if direction == "horizontal":
                row = rng.randrange(rows)
                start = rng.randrange(columns - count + 1)

                for column in range (start, start + count):
                    grid[row][column] = "."

            else:
                column = rng.randrange(columns)
                start = rng.randrange(rows - count + 1)

                for row in range(start, start + count):
                    grid[row][column] = "."

            #---------BENT PATH-------------
        elif topology == TerrainTopology.BENTH_PATH:
            #create L shaped path with 1 bend daw
            possible = []

            for horizontal in range(1, count - 1):
                vertical = count - 1 - horizontal

                if horizontal < columns and vertical < rows:
                    possible.append((horizontal, vertical))

            if not possible:
                raise GenerationFailure("TerrainGenerator", "Bent path does not fit the board.")

            horizontal, vertical= rng.choice(possible)

            horizontal_direction = rng.choice([-1, 1])
            vertical_direction = rng.choice([-1, 1])

            start_row = (rng.randrange(rows - vertical)) if vertical_direction == 1 else rng.randrange(vertical, rows) 

            start_column = (rng.randrange(columns - horizontal) if horizontal_direction == 1 else rng.randrange(horizontal, columns))

            row = start_row
            column = start_column

            grid[row][column] = "."

            #first horizontal na section
            for _ in range(horizontal):
                column += horizontal_direction
                grid[row][column] = "."

            #branching tree
        elif topology == TerrainTopology.BRANCHING_TREE:
            directions = [
                (-1, 0), #north
                (1, 0), #south
                (0, -1), #west
                (0, 1), #east
            ]

            candidates = []

            for row in range(rows):
                for column in range(columns):
                    for missing in range(4):
                        arms = [
                            directions[i]
                            for i in range(4)
                            if i != missing

                        ]

                        capacities = []

                        for dr, dc in arms:
                            if dr == -1:
                                capacity = row
                            elif dr == 1:
                                capacity = rows - 1 - row
                            elif dc == 1:
                                capacity = column
                            else: 
                                capacity = columns - 1 - column

                            capacities.append(capacity)

                        if all(capacity >= 1 for capacity in capacities):
                            if sum(capacities) >= count - 1:
                                candidates.append(
                                    (row, column, arms, capacities)
                                )
            if not candidates:
                raise GenerationFailure("TerrainGenerator", "Branching tree does not fit the board.")

            center_row, center_column, arms, capacities = rng.choice(candidates)

            # every branch kay need just shag at least 1 tile
            lengths = [1, 1, 1]
            remaining = count - 4

            #distribute amg remaining tiles
            while remaining > 0:
                available = [
                    i for i in range(3)
                    if lengths[i] < capacities[i]
                ]

                if not available:
                    raise GenerationFailure("TerrainGenerator", "Cannot complete branching tree.")

                index = rng.choice(available)
                lengths [index] += 1
                remaining -= 1

            grid[center_row][center_column] = "."

            #e draw ang 3 branches
            for (dr, dc), length in zip(arms, lengths):

                for step in range(1, length + 1):
                    row = center_row + dr * step
                    column = center_column + dc * step

                    grid[row][column] = "."

                    #general terrain
                else:
                    if count == 0:
                        return Terrain(
                            terrain_rows=tuple(
                                "".join(row) for row in grid
                            )
                        )

                    start = (rng.randrange(rows), (rng.randrange(columns)))

                    open_cells = {start}
                    grid[start[0]][start[1]] = "."

                    #grow a connected area.
                    while len(open_cells) < count:

                        frontier = set()
                        for row, column in open_cells:
                            for dr, dc in [
                                (-1, 0),
                                (1, 0),
                                (0, -1),
                                (0, 1)
                            ]:
                                nr = row + dc
                                nc = column + dc

                                if (
                                    0 <= nr < rows
                                    and 0 <= nc < columns
                                    and (nr, nc) not in open_cells
                                ):
                                    frontier.add((nr, nc))

                        if not frontier:
                            raise GenerationFailure("TerrainGenerator", "Cannot create connected terrain.")

                        next_cell = rng.choice(sorted(frontier))

                        open_cells.add(next_cell)

                        grid[next_cell][0][next_cell][1] = "."

                        #e convert ang map nga mahimo sha na immutable terrain

                terrain = Terrain(terrain_rows=tuple("".join(row) for row in grid))
                return terrain