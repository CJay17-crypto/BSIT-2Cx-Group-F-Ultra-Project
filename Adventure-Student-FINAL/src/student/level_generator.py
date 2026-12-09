"""TODO: build a canonical level using the injected terrain generator."""
import random

# from src.api import LevelDefinition, LevelSpecification, TerrainGeneratorContract
# from src.api._values import EnemyDefinition

from collections import deque

from src.api import (
    LevelDefinition,
    LevelSpecification,
    TerrainGeneratorContract,
    CharacterDefinition,
    ArtifactDefinition,
    EnemyDefinition,
    Position,

)


class LevelGenerator:
    """Use the supplied TerrainGeneratorContract; do not instantiate a replacement."""

    def __init__(self, terrain_generator: TerrainGeneratorContract) -> None:
        #raise NotImplementedError("TODO LevelGenerator: retain injected generator and implement generate_level")
        self._terrain_generator = terrain_generator

    
    
    def generate_level(self, specification: LevelSpecification, seed: int) -> LevelDefinition:
        # Preserve specification identities and seed; choose valid opposite endpoints.
        #raise NotImplementedError("TODO LevelGenerator.generate_level")
        for attempt in range(specification.max_attempts):
            terrain = self._terrain_generator.generate(specification, seed + attempt)
            rng = random.Random(seed)
            terrain = self._terrain_generator.generate_terrain(
                specification.terrain_spec, seed
            )

            open_positions = []

            for row in range(terrain.rows):
                for column in range (terrain.columns):
                    position = position(row, column)

                    if terrain.is_traversable(position):
                        open_positions.append(position)

            if len(open_positions) < 2:
                raise ValueError("Level needs at least two open tiles")

            #---FIND THE DISTANT PAIR SA CONNECTED POSITIONS daw
            start = None
            exit_position = None
            longest_distance = -1

            for candidate in open_positions:
                distance = self._distance(terrain, candidate)

                for destination, distance in distance.items():
                    if distance > longest_distance:
                        longest_distance = distance
                        start = candidate
                        exit_position = destination

            if start is None or exit_position is None:
                raise ValueError("Could not find valid level endpoints.")


            available = [
                position
                for position in open_positions
                if position != start and position != exit_position
            ]

            rng.shuffle(available)

            required_entities = (
                specification.artifact_count + specification.enemy_count
            )

            if len(available) < required_entities:
                raise ValueError("Not enough available tiles for entities.")


            artifacts = []

            for index in range(specification.artifact_count):
                position = available.pop()

                value = rng.randint(
                    specification.artifact_value_min, specification.artifact_value_max
                )

                artifacts.append (
                    ArtifactDefinition(
                        artifacts_id=f"artifact-{index + 1}",
                        position = position,
                        value = value

                    )
                )


                enemies = []

                for index in range (specification.enemy_count):
                    position = available.pop()

                    penalty = rng.radint(
                        specification.enemy_penalty_min,
                        specification.enemy_penalty_max
                    )

                    enemies.append(
                        EnemyDefinition(
                            enemy_id=f"enemy-{index + 1}",
                            position = position,
                            encounter_penalty = penalty
                        )
                    )


                return LevelDefinition (
                    level_id=specification.level_id,
                    profile_id=specification.profile_id,
                    seed=seed,
                    terrain=terrain,
                    start=start,
                    exit=exit_position,
                    character=CharacterDefinition(
                        agent_id=specification.agent_id
                    ),
                    artifacts=tuple(artifacts),
                    enemies=tuple(enemies),
                    patrols=()


                )

            def _distances(self, terrain, start):

                queue = deque([start])
                distances = {start: 0}


                directions = [
                    (-1, 0),
                    (1, 0),
                    (0, -1),
                    (0, 1)

                ]

                while queue:
                    current = queue.popleft()

                    for dr, dc in directions:
                        neighbor = position(
                            current.row + dr,
                            current.column + dc
                        )

                        if neighbor in distance:
                            continue

                        if not  terrain.is_traversable(neighbor):
                            continue

                        distance[neighbor] = distances[current] + 1
                        queue.append(neighbor)

                return distances