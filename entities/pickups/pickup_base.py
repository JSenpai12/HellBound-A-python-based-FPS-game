from ursina import Entity, Vec3, color, destroy, distance_xz, time


class PickupBase(Entity):
    gravity = 15

    def __init__(self, position=(0, 1, 0), pickup_range=1.5, player=None,
                 velocity=None, floor_y=None, lifetime=20, **kwargs):
        super().__init__(
            model='quad',
            billboard=True,
            color=color.white,
            position=position,
            **kwargs
        )
        self.pickup_range = pickup_range
        self.player = player
        self.velocity = velocity            # None = sits still (placed in the level)
        self.floor_y = self.y if floor_y is None else floor_y
        self.lifetime = lifetime if velocity is not None else None

    def set_player(self, player):
        self.player = player

    def update(self):
        # Still flying out of the boss: apply gravity, can't be collected yet
        if self.velocity is not None:
            dt = min(time.dt, 0.05)         # avoids tunnelling on lag spikes
            self.velocity.y -= self.gravity * dt
            self.position += self.velocity * dt
            if self.velocity.y < 0 and self.y <= self.floor_y:
                self.y = self.floor_y
                self.velocity = None
            return

        if self.lifetime is not None:
            self.lifetime -= time.dt
            if self.lifetime <= 0:
                destroy(self)
                return

        if self.player and distance_xz(self.position, self.player.position) <= self.pickup_range:
            self.on_pickup()
            destroy(self)

    def on_pickup(self):
        """Override in subclasses to apply the actual effect."""
        pass