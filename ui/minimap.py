import json
import math
from ursina import Entity, camera, color, destroy, load_texture, window

WALL_TEX = 'assets/textures/walls/WALL04_2.png'
FLOOR_TEX = 'assets/textures/floors/FLOOR4_8.png'
EXIT_TEX = 'assets/textures/exit/exit_pack2.png'
ENEMY_TEX = 'assets/textures/enemy/enemy_pack1.png'
PLAYER_TEX = 'assets/textures/player/player_pack1.png'

class Minimap(Entity):
    def __init__(self, player, get_enemies=None, map_width=0.35, show_enemies=True, **kwargs):
        super().__init__(parent=camera.ui, **kwargs)
        self.player = player
        self.get_enemies = get_enemies
        self.map_width = map_width
        self.show_enemies = show_enemies

        self.cell_size = 4
        self.cu = 0.01  # UI units per grid cell, recalculated on load()

        self.wall_tex = load_texture(WALL_TEX)
        self.floor_tex = load_texture(FLOOR_TEX)
        self.exit_tex = load_texture(EXIT_TEX)
        self.enemy_tex = load_texture(ENEMY_TEX)
        self.player_tex = load_texture(PLAYER_TEX)

        # Everything lives under one container so it can be hidden as a unit
        self.container = Entity(parent=self)
        self.wall_quads = []
        self.floor_quads = []
        self.enemy_dots = []

        self.exit_marker = Entity(parent=self.container, model='quad', texture=self.exit_tex,
                                  z=-0.02, enabled=False)
        self.player_dot = Entity(parent=self.container, model='quad', texture=self.player_tex,
                                 z=-0.04)

    def load(self, path, exit_position=None):
        with open(path) as f:
            data = json.load(f)

        grid = data['grid']
        self.cell_size = data.get('cell_size', 4)

        width = len(grid[0])
        depth = len(grid)
        self.cu = self.map_width / width
        cu = self.cu
        map_w = width * cu
        map_h = depth * cu

        # Clear the previous level's drawing
        for mesh in self.wall_quads + self.floor_quads:
            destroy(mesh)

        # Top-right corner of the screen
        self.container.position = (window.right.x - 0.02 - map_w, 0.47 - map_h)

        # One mesh for all walls and one for all floor cells
        walls = Entity(parent=self.container)
        floors = Entity(parent=self.container)
        for gz, row in enumerate(grid):
            for gx, cell in enumerate(row):
                is_wall = cell == '1'
                Entity(
                    parent=walls if is_wall else floors,
                    model='quad',
                    scale=(cu, cu),
                    position=((gx + 0.5) * cu, (gz + 0.5) * cu, -0.01 if is_wall else 0),
                )

        for mesh, tex in ((walls, self.wall_tex), (floors, self.floor_tex)):
            mesh.combine()
            mesh.texture = tex
            mesh.ignore = True
        self.wall_quads = [walls]
        self.floor_quads = [floors]
        
        # Marker sizes depend on cu
        self.player_dot.scale = (2.2 * cu, 2.2 * cu)

        if exit_position:
            self.exit_marker.scale = (2.4 * cu, 2.4 * cu)
            self.exit_marker.position = self.to_map(exit_position, -0.02)
            self.exit_marker.enabled = True
        else:
            self.exit_marker.enabled = False

    def to_map(self, pos, z):
        # World position -> position inside the container (x right, z up)
        return (
            (pos[0] / self.cell_size + 0.5) * self.cu,
            (pos[2] / self.cell_size + 0.5) * self.cu,
            z,
        )

    def update(self):
        visible = self.player.health > 0 and not self.player.stage_cleared
        if self.container.enabled != visible:
            self.container.enabled = visible
        if not visible:
            return

        cu = self.cu

        # Player icon, rotated to match the facing direction
        self.player_dot.position = self.to_map(self.player.position, -0.04)
        self.player_dot.rotation_z = self.player.rotation_y

        # Enemies: reuse a pool of dots
        enemies = []
        if self.show_enemies and self.get_enemies:
            enemies = [e for e in self.get_enemies() if not e.dying]

        while len(self.enemy_dots) < len(enemies):
            self.enemy_dots.append(
                Entity(parent=self.container, model='quad', texture=self.enemy_tex, z=-0.03)
            )

        for i, dot in enumerate(self.enemy_dots):
            if i < len(enemies):
                dot.scale = (1.6 * cu, 1.6 * cu)
                dot.position = self.to_map(enemies[i].position, -0.03)
                dot.enabled = True
            else:
                dot.enabled = False
