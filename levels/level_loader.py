#level_loader.py file
import json, random
from ursina import Entity
from core.sky import GameSky


def load_level(path):
    # Load the JSON level
    with open(path) as f:
        data = json.load(f)

    # Get level information
    grid = data['grid']
    cell_size = data.get('cell_size', 4)
    entities = []

    width = len(grid[0])
    depth = len(grid)

    # Sky (optional per-level texture, falls back to a default)
    sky_texture = data.get('sky', 'SKY1.png')
    sky = GameSky(sky_texture)
    entities.append(sky)

    # Floor spans the whole grid
    floor = Entity(
        model='plane',
        scale=(width * cell_size, 1, depth * cell_size),
        position=(width * cell_size / 2, 0, depth * cell_size / 2),
        texture='assets/textures/floors/FLOOR4_8.png',
        texture_scale=(width, depth),
        collider='box'
    )
    entities.append(floor)

    # Walls: one merged mesh to draw, plus invisible boxes for collision
    wall_mesh = Entity()
    for z, row in enumerate(grid):
        for x, cell in enumerate(row):
            if cell != '1':
                continue

            # skip walls with no open space beside them
            neighbors = [(x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1)]
            if not any(0 <= nx < width and 0 <= nz < depth and grid[nz][nx] != '1'
                       for nx, nz in neighbors):
                continue

            pos = (x * cell_size, 2, z * cell_size)
            size = (cell_size, 4, cell_size)
            Entity(parent=wall_mesh, model='cube', position=pos, scale=size)
            entities.append(Entity(position=pos, scale=size, collider='box', ignore=True))

    wall_mesh.combine()
    wall_mesh.texture = 'assets/textures/walls/WALL40_1.png'
    wall_mesh.ignore = True
    entities.append(wall_mesh)

    # Convert player start from grid coordinates
    # to actual Ursina world coordinates
    start_x, start_z = data['player_start']
    player_start_pos = (
        start_x * cell_size,
        1,
        start_z * cell_size
    )

    return entities, player_start_pos



def get_random_open_positions(path, count, min_distance_from_start=6):
    with open(path) as f:
        data = json.load(f)

    grid = data['grid']
    cell_size = data.get('cell_size', 4)
    start_x, start_z = data['player_start']

    open_cells = []
    for z, row in enumerate(grid):
        for x, cell in enumerate(row):
            if cell == '0':
                dist = abs(x - start_x) + abs(z - start_z)
                if dist >= min_distance_from_start:
                    open_cells.append((x, z))

    chosen = random.sample(open_cells, min(count, len(open_cells)))
    return [(x * cell_size, 1, z * cell_size) for x, z in chosen]
