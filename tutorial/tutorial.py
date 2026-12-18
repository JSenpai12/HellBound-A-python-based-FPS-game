"""In-game tutorial for Hellbound.

Runs inside the normal game: real Player, real weapons, real HUD, a real level
(levels/level_data/tutorial.json) and a real Imp for the final fight.
main.py creates one Tutorial after loading the tutorial level.
"""
from ursina import BoxCollider, Entity, Vec3, camera, color, destroy, distance, invoke, load_texture, time

from entities.enemy_base import EnemyBase
from entities.enemies.imp import Imp
from entities.pickups.ammo import AmmoPickup
from entities.pickups.health import HealthPickup
from levels.levels_objects import ExitTrigger

# World positions in tutorial.json (cell size 4). The hall is wide like e1m52 so
# the minimap keeps the same shape as the other levels; it runs along +x.
SHOOT_DUMMIES = [(48, 1, 24), (56, 1, 40), (64, 1, 32)]
PUNCH_DUMMY = (80, 1, 32)
AMMO_POS = (96, 1, 26)
HEALTH_POS = (108, 1, 38)
IMP_POS = (118, 1, 32)
TUTORIAL_EXIT = (136, 1, 32)

# Panel art made by tools/make_tutorial_panels.py (step_01.png ... step_11.png, complete.png)
UI_PATH = "assets/textures/ui/tutorial/"
PANEL_WIDTH = 0.6      # screen units (the screen is 1 tall); change this to resize the panel


class TrainingDummy(EnemyBase):
    """A red target that stands still, never attacks and dies in one hit."""

    def __init__(self, **kwargs):
        super().__init__(health=1, **kwargs)
        self.sprite.color = color.red
        self.sprite.scale = (1.2, 2)
        self.collider = BoxCollider(self, size=Vec3(1.2, 2, 1.2))
        self.pain_chance = 0

    def update(self):
        if self.dying:
            self.update_death_animation()


class Tutorial(Entity):
    def __init__(self, player, get_weapons, on_complete, exit_position=TUTORIAL_EXIT):
        super().__init__()
        self.player = player
        self.get_weapons = get_weapons
        self.on_complete = on_complete
        self.exit_position = exit_position

        self.spawned = []
        self.kills = 0
        self.finished = False
        self.index = -1
        self.look_total = 0.0
        self.sprint_time = 0.0
        player.rotation_y = 90          # face down the hall (+x)
        player.camera_pivot.rotation_x = 0
        self.start_pos = Vec3(*player.position)
        self.base_y = player.y
        self.last_yaw = player.rotation_y
        self.last_pitch = player.camera_pivot.rotation_x

        self.panel = Entity(parent=camera.ui, model="quad", z=-1)
        self.banner = Entity(parent=camera.ui, model="quad", z=-1, enabled=False,
                             texture=load_texture(f"{UI_PATH}complete.png"))
        self._fit(self.banner, 0.5, 0.08)

        # (title, hint, start function, done function, skip function or None)
        self.steps = [
            ("LOOK AROUND", "Move the mouse to look around.",
             None, lambda: self.look_total >= 120, None),
            ("MOVE", "Walk forward with W A S D.",
             self._start_move, lambda: distance(self.player.position, self.start_pos) >= 10, None),
            ("SPRINT", "Hold SHIFT while moving to sprint. Watch the stamina bar.",
             self._start_sprint, lambda: self.sprint_time >= 1.0, None),
            ("JUMP", "Press SPACE to jump.",
             self._start_jump, lambda: self.player.y > self.base_y + 0.5, None),
            ("SHOOT", "Left click to fire the pistol. Destroy the 3 red targets.",
             self._start_shoot, lambda: self.kills >= 3, None),
            ("SWITCH WEAPON", "Press Q or scroll to switch to your fists.",
             None, lambda: self._current_name() == "Fist", None),
            ("PUNCH", "Walk up to the red target and punch it.",
             self._start_punch, lambda: self.kills >= 1, None),
            ("AMMO", "Your ammo is low. Walk into the ammo pickup.",
             self._start_ammo, lambda: self._pistol().ammo > 2, self._pistol_is_infinite),
            ("HEALTH", "Your health is low. Walk into the health pickup.",
             self._start_health, lambda: self.player.health > 40, None),
            ("FIGHT", "A real Imp is coming. Kill it before it kills you.",
             self._start_fight, lambda: self.kills >= 1, None),
            ("EXIT", "Walk to the exit at the end of the hall.",
             self._start_exit, lambda: False, None),
        ]
        self.textures = [load_texture(f"{UI_PATH}step_{i + 1:02d}.png") for i in range(len(self.steps))]
        self._advance()

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _fit(entity, width, y):
        """Size a picture to `width` keeping its proportions, centred at the top of the screen."""
        tex = entity.texture
        height = width * tex.height / tex.width
        entity.scale = (width, height)
        entity.position = (0, y, entity.z)
        return height

    def _weapon(self, name):
        return next((w for w in self.get_weapons() if type(w).__name__ == name), None)

    def _pistol(self):
        return self._weapon("Pistol")

    def _pistol_is_infinite(self):
        pistol = self._pistol()
        return pistol is None or getattr(pistol, "infinite_ammo", False)

    def _current_name(self):
        current = next((w for w in self.get_weapons() if w.enabled), None)
        return type(current).__name__ if current else ""

    def _track(self, entity):
        self.spawned.append(entity)
        return entity

    def _spawn_dummy(self, position):
        dummy = self._track(TrainingDummy(position=position))
        dummy.on_death = lambda pos: self._add_kill()
        return dummy

    def _add_kill(self):
        self.kills += 1

    # ------------------------------------------------------------ step starts
    def _start_move(self):
        self.start_pos = Vec3(*self.player.position)

    def _start_sprint(self):
        self.sprint_time = 0.0

    def _start_jump(self):
        self.base_y = self.player.y

    def _start_shoot(self):
        self.kills = 0
        for pos in SHOOT_DUMMIES:
            self._spawn_dummy(pos)

    def _start_punch(self):
        self.kills = 0
        self._spawn_dummy(PUNCH_DUMMY)

    def _start_ammo(self):
        pistol = self._pistol()
        pistol.ammo = 2
        pickup = self._track(AmmoPickup(position=AMMO_POS, amount=getattr(pistol, "pickup_ammo", 12),
                                        weapon=pistol))
        pickup.set_player(self.player)

    def _start_health(self):
        self.player.health = 40
        pickup = self._track(HealthPickup(position=HEALTH_POS, amount=25, player=self.player))
        pickup.set_player(self.player)

    def _start_fight(self):
        self.kills = 0
        self.player.health = self.player.max_health
        imp = self._track(Imp(position=IMP_POS))
        imp.target = self.player
        imp.on_death = lambda pos: self._add_kill()

    def _start_exit(self):
        self._track(ExitTrigger(on_trigger=self._finish, player=self.player,
                                position=self.exit_position))

    # ------------------------------------------------------------ flow
    def _advance(self):
        self.index += 1
        while self.index < len(self.steps) and self.steps[self.index][4] and self.steps[self.index][4]():
            self.index += 1          # skip steps that don't apply (e.g. infinite pistol ammo)
        start = self.steps[self.index][2]
        self.panel.texture = self.textures[self.index]
        height = self._fit(self.panel, PANEL_WIDTH, 0)
        self.panel.y = 0.5 - height / 2 - 0.01
        if start:
            start()

    def _finish(self):
        if self.finished:
            return
        self.finished = True
        self._hide_ui()
        self.on_complete()

    def _hide_ui(self):
        self.panel.enabled = False
        self.banner.enabled = False

    def _flash_banner(self):
        self.banner.enabled = True
        invoke(setattr, self.banner, "enabled", False, delay=1.0)

    def update(self):
        if self.finished:
            return
        player = self.player

        # hide the panel while the death screen is up
        self.panel.enabled = player.health > 0

        yaw, pitch = player.rotation_y, player.camera_pivot.rotation_x
        self.look_total += abs(yaw - self.last_yaw) + abs(pitch - self.last_pitch)
        self.last_yaw, self.last_pitch = yaw, pitch
        if getattr(player, "sprinting", False):
            self.sprint_time += time.dt

        title = self.steps[self.index][0]
        if title == "SHOOT":
            pistol = self._pistol()
            if (pistol and not getattr(pistol, "infinite_ammo", False)
                    and pistol.ammo <= 0 and self.kills < 3):
                pistol.ammo = 3      # never leave the player stuck without ammo

        if self.steps[self.index][3]():
            self._flash_banner()
            self._advance()

    def cleanup(self):
        for e in self.spawned:
            destroy(e)
        self.spawned = []
        destroy(self.panel)
        destroy(self.banner)
        destroy(self)
