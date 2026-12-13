import math
import random
from ursina import Vec3, camera, raycast
from entities.pickups.health import HealthPickup
from entities.pickups.ammo import AmmoPickup

DROP_CHANCE = 0.2       # chance that a boss hit drops anything
HEALTH_CHANCE = 0.5     # of those drops, health vs. ammo


def drop_random_pickup(position, player, weapon, boss=None):
    if random.random() >= DROP_CHANCE:
        return None

    position = Vec3(*position)

    # Find the floor under the hit point (fall back to the player's feet)
    ground = raycast(position, Vec3(0, -1, 0), distance=50,
                     ignore=[e for e in (camera, player, boss) if e])
    floor_y = (ground.world_point.y if ground.hit else player.y) + 0.4

    # Launch up and roughly toward the player, with some random spread
    angle = math.atan2(player.z - position.z, player.x - position.x)
    angle += random.uniform(-1.2, 1.2)
    speed = random.uniform(2, 4)
    velocity = Vec3(math.cos(angle) * speed, random.uniform(4, 6), math.sin(angle) * speed)

    options = dict(position=position, player=player, velocity=velocity, floor_y=floor_y)
    if random.random() < HEALTH_CHANCE:
        return HealthPickup(**options)
    return AmmoPickup(weapon=weapon, amount=getattr(weapon, 'pickup_ammo', 12), **options)