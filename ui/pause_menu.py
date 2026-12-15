from ursina import Entity, Button, camera, color, mouse, application, window, load_texture

PATH = 'assets/textures/pause/'
ITEMS = ['resume', 'quit']


class PauseMenu(Entity):
    """Dark overlay with image buttons. Opens and closes with Esc."""

    def __init__(self, on_resume=None, on_quit=None, can_open=None, **kwargs):
        self.can_open = can_open
        self.just_opened = False
        super().__init__(parent=camera.ui, ignore_paused=True, enabled=False, z=-5, **kwargs)
        self.callbacks = {'resume': self.close, 'quit': on_quit}
        self.on_resume = on_resume

        self.dim = Entity(parent=self, model='quad', color=color.rgba32(0, 0, 0, 170),
                          scale=(window.aspect_ratio * 2, 2), z=1, ignore_paused=True)

        self.buttons = []
        self.arrow = Entity(parent=self, model='quad', texture=load_texture(PATH + 'arrow.png'),
                            scale=(0.07, 0.075), z=-1, ignore_paused=True, enabled=False)
        for i, name in enumerate(ITEMS):
            b = Button(parent=self, model='quad', texture=load_texture(f'{PATH}{name}.png'),
                       color=color.white, highlight_color=color.white, pressed_color=color.white,
                       scale=(0.5, 0.5 * 140 / 686), position=(0, ((len(ITEMS) - 1) / 2 - i) * 0.14, -0.5),
                       ignore_paused=True)
            b.name = name
            b.normal_tex = load_texture(f'{PATH}{name}.png')
            b.hover_tex = load_texture(f'{PATH}{name}_hover.png')
            b.on_click = lambda n=name: self.press(n)
            self.buttons.append(b)

    @property
    def is_open(self):
        return self.enabled

    def open(self):
        self.just_opened = True
        self.enabled = True
        application.paused = True
        mouse.locked = False

    def close(self):
        self.just_opened = False
        self.enabled = False
        application.paused = False
        mouse.locked = True
        if self.on_resume:
            self.on_resume()

    def toggle(self):
        self.close() if self.enabled else self.open()

    def press(self, name):
        if name == 'resume':
            self.close()
            return
        # leaving the game: unpause first so the menu can clean up
        self.enabled = False
        application.paused = False
        cb = self.callbacks.get(name)
        if cb:
            cb()

    def update(self):
        hovered = None
        for b in self.buttons:
            over = b.hovered
            b.texture = b.hover_tex if over else b.normal_tex
            if over:
                hovered = b
        self.arrow.enabled = hovered is not None
        if hovered:
            self.arrow.position = (hovered.x - 0.31, hovered.y, -1)

    def input(self, key):
        if key != 'escape' or not self.enabled:
            return
        if self.just_opened:      # this same key press just opened the menu
            self.just_opened = False
            return
        self.close()
