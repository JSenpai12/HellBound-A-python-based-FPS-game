from ursina import Entity, distance_xz, load_texture, time


class ExitTrigger(Entity):
    FPS = 12

    def __init__(self, on_trigger, player, trigger_range=1.5, position=(0, 1, 0),
                 size=3, floor_y=0, **kwargs):
        super().__init__(
            model='quad',
            billboard=True,
            unlit=True,
            scale=size,
            origin_y=-0.38,     # puts the bottom of the ring on the floor
            position=(position[0], floor_y, position[2]),
            **kwargs
        )
        self.on_trigger = on_trigger
        self.player = player
        self.trigger_range = trigger_range
        self.triggered = False

        self.frames = [load_texture(f'assets/textures/exit/exit_frames/portal_{i:02d}.png')
                       for i in range(1, 13)]
        self.texture = self.frames[0]
        self.anim_time = 0

    def update(self):
        self.anim_time += time.dt
        self.texture = self.frames[int(self.anim_time * self.FPS) % len(self.frames)]

        if self.triggered:
            return
        # flat distance: ignores the height difference between portal and player
        if distance_xz(self.position, self.player.position) <= self.trigger_range:
            self.triggered = True
            self.on_trigger()