import random
import math

from ursina.collider import BoxCollider
from ursina import load_texture, distance, time, Vec3, scene, raycast
from entities.enemy_base import EnemyBase
from entities.projectiles import EnemyBullet

class FinalBoss(EnemyBase):
    boss_title = 'boss MASTERMIND'

    def __init__(self, position=(0, 1, 0)):
        super().__init__(health=1000, position=position, scale=(15, 4))
        self.y = self.scale_y / 2   # keeps its feet on the floor
        self.scale_z = self.scale_x                                   # stops the thin image
        self.collider = BoxCollider(self, size=(1, 1, 1 / self.scale_z))   # keeps the same hitbox
        self.sprite.setBillboardPointEye(0)                           # keeps the image in place
        self.drops_pickups = True

        self._setup_stats()
        self._setup_walk_frames()
        self._setup_shoot_frames()
        self._setup_death_frames()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def _setup_stats(self):
        self.speed = 0.5
        self.attack_range = 18
        self.sight_range = 18         # same as attack_range, so it never chases
        self.roam_radius = 15
        self.attack_speed = 2.0       # pause between bursts
        self.pain_chance = 0.0        # a big boss shouldn't get stunlocked

        # chaingun
        self.burst_size = 12
        self.shot_interval = 0.1
        self.shot_damage = 6
        self.aim_spread = 2.4         # bigger = less accurate
        self.bullet_speed = 35
        self.muzzle_height = 0.5      # bullet spawn height above the boss's center
        self.muzzle_forward = 3       # how far in front of the boss bullets appear

        # burst state
        self.is_shooting = False
        self.shots_left = 0
        self.shot_timer = 0
        self.shoot_frame_index = 0

    def _setup_walk_frames(self):
        base_path = 'assets/textures/sprites/enemies/boss'

        self.walk_rotation_frames = {
        'A': {
            1: load_texture(f'{base_path}/SPIDA1.png'),
            2: load_texture(f'{base_path}/SPIDA2.png'),
            3: load_texture(f'{base_path}/SPIDA3.png'),
            4: load_texture(f'{base_path}/SPIDA4.png'),
            5: load_texture(f'{base_path}/SPIDA5.png'),
            6: load_texture(f'{base_path}/SPIDA6.png'),
            7: load_texture(f'{base_path}/SPIDA7.png'),
            8: load_texture(f'{base_path}/SPIDA8.png'),
        },
        'B': {
            1: load_texture(f'{base_path}/SPIDB1.png'),
            2: load_texture(f'{base_path}/SPIDB2.png'),
            3: load_texture(f'{base_path}/SPIDB3.png'),
            4: load_texture(f'{base_path}/SPIDB4.png'),
            5: load_texture(f'{base_path}/SPIDB5.png'),
            6: load_texture(f'{base_path}/SPIDB6.png'),
            7: load_texture(f'{base_path}/SPIDB7.png'),
            8: load_texture(f'{base_path}/SPIDB8.png'),
        },
        'C': {
            1: load_texture(f'{base_path}/SPIDC1.png'),
            2: load_texture(f'{base_path}/SPIDC2.png'),
            3: load_texture(f'{base_path}/SPIDC3.png'),
            4: load_texture(f'{base_path}/SPIDC4.png'),
            5: load_texture(f'{base_path}/SPIDC5.png'),
            6: load_texture(f'{base_path}/SPIDC6.png'),
            7: load_texture(f'{base_path}/SPIDC7.png'),
            8: load_texture(f'{base_path}/SPIDC8.png'),
        },
        'D': {
            1: load_texture(f'{base_path}/SPIDD1.png'),
            2: load_texture(f'{base_path}/SPIDD2.png'),
            3: load_texture(f'{base_path}/SPIDD3.png'),
            4: load_texture(f'{base_path}/SPIDD4.png'),
            5: load_texture(f'{base_path}/SPIDD5.png'),
            6: load_texture(f'{base_path}/SPIDD6.png'),
            7: load_texture(f'{base_path}/SPIDD7.png'),
            8: load_texture(f'{base_path}/SPIDD8.png'),
        },
        'E': {
            1: load_texture(f'{base_path}/SPIDE1.png'),
            2: load_texture(f'{base_path}/SPIDE2.png'),
            3: load_texture(f'{base_path}/SPIDE3.png'),
            4: load_texture(f'{base_path}/SPIDE4.png'),
            5: load_texture(f'{base_path}/SPIDE5.png'),
            6: load_texture(f'{base_path}/SPIDE6.png'),
            7: load_texture(f'{base_path}/SPIDE7.png'),
            8: load_texture(f'{base_path}/SPIDE8.png'),
        },
        'F': {
            1: load_texture(f'{base_path}/SPIDF1.png'),
            2: load_texture(f'{base_path}/SPIDF2.png'),
            3: load_texture(f'{base_path}/SPIDF3.png'),
            4: load_texture(f'{base_path}/SPIDF4.png'),
            5: load_texture(f'{base_path}/SPIDF5.png'),
            6: load_texture(f'{base_path}/SPIDF6.png'),
            7: load_texture(f'{base_path}/SPIDF7.png'),
            8: load_texture(f'{base_path}/SPIDF8.png'),
        },
        }

        self.walk_pose_order = ['A', 'B', 'C', 'D', 'E', 'F']
        self.frame_duration = 0.12

        # Initial walking frame, facing direction 1
        self.sprite.texture = self.walk_rotation_frames['A'][1]

    def _setup_shoot_frames(self):
        self.shoot_rotation_frames = {
        'G': {
            1: load_texture('assets/textures/sprites/enemies/boss/SPIDG1.png'),
            2: load_texture('assets/textures/sprites/enemies/boss/SPIDG2.png'),
            3: load_texture('assets/textures/sprites/enemies/boss/SPIDG3.png'),
            4: load_texture('assets/textures/sprites/enemies/boss/SPIDG4.png'),
            5: load_texture('assets/textures/sprites/enemies/boss/SPIDG5.png'),
        },
        'H': {
            1: load_texture('assets/textures/sprites/enemies/boss/SPIDH1.png'),
            2: load_texture('assets/textures/sprites/enemies/boss/SPIDH2.png'),
            3: load_texture('assets/textures/sprites/enemies/boss/SPIDH3.png'),
            4: load_texture('assets/textures/sprites/enemies/boss/SPIDH4.png'),
            5: load_texture('assets/textures/sprites/enemies/boss/SPIDH5.png'),
            },
        }

        self.shoot_pose_order = ['G', 'H']


    def _setup_death_frames(self):
        self.die_frames = [
        load_texture('assets/textures/sprites/enemies/boss/SPIDJ1.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDJ2.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDJ3.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDJ4.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDJ5.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDJ6.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDJ7.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDJ8.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDK0.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDL0.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDM0.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDN0.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDO0.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDP0.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDQ0.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDR0.png'),
        load_texture('assets/textures/sprites/enemies/boss/SPIDS0.png'),
        ]

        self.die_frame_duration = 0.12


    # ------------------------------------------------------------------
    # Behavior
    # ------------------------------------------------------------------
    def update(self):
        if self.dying or self.health <= 0:
            super().update()
            return

        if self.is_shooting:
            self._step_burst()
            return

        if self.target:
            dist = distance(self.position, self.target.position)

            # never chase: out of range means back to patrolling
            if self.state == 'chase' and dist > self.attack_range:
                self.state = 'roam'

            # stay planted, but keep facing the player between bursts
            if self.state == 'attack':
                self.look_at_2d(self.target.position)

        super().update()

    def perform_attack(self):
        # EnemyBase calls this when in range and the cooldown is ready
        self.is_shooting = True
        self.is_moving = False
        self.shots_left = self.burst_size
        self.shot_timer = 0
        self.shoot_frame_index = 0
        self._set_shoot_texture()

    # ------------------------------------------------------------------
    # Chaingun burst
    # ------------------------------------------------------------------
    def _step_burst(self):
        if self.target is None:
            self.is_shooting = False
            return

        self.look_at_2d(self.target.position)

        self.shot_timer += time.dt
        if self.shot_timer < self.shot_interval:
            return
        self.shot_timer = 0

        self.shots_left -= 1
        self.shoot_frame_index = 1 - self.shoot_frame_index   # flip G <-> H
        self._set_shoot_texture()
        self._fire_shot()

        if self.shots_left <= 0:
            self.is_shooting = False

    def _set_shoot_texture(self):
        letter = self.shoot_pose_order[self.shoot_frame_index]
        slot, flip = self.get_rotation_slot()
        texture = self.shoot_rotation_frames[letter].get(slot)
        if texture:
            self.sprite.texture = texture
            self.sprite.texture_scale = (-1, 1) if flip else (1, 1)

    def _fire_shot(self):
        if self.target is None:
            return

        to_target = self.target.position - self.position
        to_target.y = 0
        flat_dir = to_target.normalized() if to_target.length() > 0.001 else self.forward

        start = self.position + Vec3(0, self.muzzle_height, 0) + flat_dir * self.muzzle_forward
        EnemyBullet(
            start_pos=start,
            target=self.target,
            shooter=self,
            aim_spread=self.aim_spread,
            speed=self.bullet_speed,
            damage=self.shot_damage,
        )

    def _has_clear_shot(self):
        origin = self.position + Vec3(0, 1.5, 0)
        target_point = self.target.position + Vec3(0, 1.0, 0)
        direction = (target_point - origin).normalized()

        # other enemies shouldn't block the bullets
        ignore_list = [self, self.sprite, self.target]
        for e in scene.entities:
            if e is not self and hasattr(e, 'take_damage'):
                ignore_list.append(e)

        hit = raycast(
            origin=origin,
            direction=direction,
            distance=distance(origin, target_point),
            ignore=ignore_list,
        )
        return not hit.hit

    def do_roam(self):
        # waiting at a spot
        if self.roam_target is None:
            if self.roam_wait_time > 0:
                self.roam_wait_time -= time.dt
                self.is_moving = False
                return
            self.pick_new_roam_target()
            return

        # arrived? compare on the floor plane only, ignoring height
        flat_distance = distance(
            Vec3(self.x, 0, self.z),
            Vec3(self.roam_target.x, 0, self.roam_target.z),
        )
        if flat_distance < 1.0:
            self.roam_target = None
            self.roam_wait_time = random.uniform(0.2, 0.6)   # short pause
            return

        self.move_toward(self.roam_target)

        # blocked by a wall: pick a new spot right away, no pause
        if not self.is_moving:
            self.roam_target = None
            self.roam_wait_time = 0

    def pick_new_roam_target(self):
        angle = random.uniform(0, 360)
        reach = random.uniform(5, self.roam_radius)   # random distance, not always the max
        rad = math.radians(angle)
        self.roam_target = self.roam_center + Vec3(
            math.cos(rad) * reach, 0, math.sin(rad) * reach
        )
