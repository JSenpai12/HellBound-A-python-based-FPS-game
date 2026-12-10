import random
from ursina import Entity, color, camera, raycast, load_texture, time
from entities.weapons.weapon_base import WeaponBase
from entities.projectiles import ImpactEffect

TEX = 'assets/textures/sprites/weapons/fist/'

PX = 0.0065      # same scale as the shotgun
X_SHIFT = 0.0    # nudge the fists left/right
Y_SHIFT = 0.0    # nudge the fists up/down

# letter: (width_px, height_px, left_px, lift_px), worked out from the WAD's sprite offsets
FIST_FRAMES = {
    'A': (96, 46, 97, -6),
    'B': (256, 32, 65, -8),
    'C': (110, 72, 193, -12),
    'D': (208, 96, 145, -12),
}
FIRE_ORDER = ['B', 'C', 'D', 'C', 'B']
HIT_FRAME = 1    # the punch lands on the second frame (C)


class Fist(WeaponBase):
    infinite_ammo = True

    def __init__(self, player=None):
        super().__init__(damage=12, range=3.5, ammo=0, player=player)
        self.min_damage = 8
        self.max_damage = 16
        self.fire_cooldown = 0.5
        self.cooldown_timer = 0
        self.fire_frame_duration = 0.09

        self.textures = {k: load_texture(f'{TEX}PUNG{k}0.png') for k in FIST_FRAMES}
        self.idle_texture = self.textures['A']
        self.fire_frames = [self.textures[k] for k in FIRE_ORDER]

        self.sprite = Entity(
            parent=self,
            model='quad',
            origin=(-0.5, -0.5),
            color=color.white,
            texture=self.idle_texture,
        )
        self.place_gun('A')

    def place_gun(self, letter):
        w, h, left, lift = FIST_FRAMES[letter]
        self.sprite.scale = (w * PX, h * PX)
        self.sprite.position = ((left - 160) * PX + X_SHIFT, -0.5 + lift * PX + Y_SHIFT, 0)
        self.base_position = self.sprite.position   # keeps the walking bob centred on this frame

    def fire(self):
        if self.cooldown_timer > 0:
            return
        self.cooldown_timer = self.fire_cooldown
        self.start_fire_animation()

    def update(self):
        if self.cooldown_timer > 0:
            self.cooldown_timer -= time.dt
        super().update()

    def on_fire_frame_changed(self, index):
        # index is None when the animation ends (or the weapon is put away)
        self.place_gun('A' if index is None else FIRE_ORDER[index])
        if index == HIT_FRAME:
            self._punch()

    def _punch(self):
        hit = raycast(
            origin=camera.world_position,
            direction=camera.forward,
            distance=self.range,
            ignore=[camera],
        )
        if not hit.hit:
            return
        if hasattr(hit.entity, 'take_damage'):
            hit.entity.take_damage(random.randint(self.min_damage, self.max_damage))
        ImpactEffect(position=hit.world_point - camera.forward * 0.3)
