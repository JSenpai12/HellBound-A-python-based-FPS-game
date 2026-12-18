#hud.py file
from ursina import Entity, camera, color, destroy, load_texture, window

HUD_PATH = 'assets/textures/hud/'
DARK = color.rgb32(45, 45, 45)

# bar art: (image width, image height, fill left, fill right, fill height), in image pixels
BARS = {
    'health_bar': (323, 108, 32, 295, 46),
    'stamina_bar': (307, 106, 31, 278, 42),
    'ammo_bar': (277, 107, 32, 253, 43),
}


def tex(name):
    return load_texture(f'{HUD_PATH}{name}.png')


class Image(Entity):
    """A HUD picture with a set height that keeps its proportions."""
    def __init__(self, parent, name, height, x=0, y=0, z=0, origin=(0, 0)):
        super().__init__(parent=parent, model='quad', texture=tex(name), origin=origin, position=(x, y, z))
        self.height = height
        self.fit()

    def fit(self):
        self.scale = (self.height * self.texture.width / self.texture.height, self.height)

    def show(self, name):
        self.texture = tex(name)
        self.fit()


class Number(Entity):
    """Up to three digits made from the digit images."""
    def __init__(self, parent, x, y, height, tint, align_right=False):
        super().__init__(parent=parent, position=(x, y, -0.02))
        self.align_right = align_right
        self.value = None
        self.digits = [Image(self, 'digit_0', height, origin=(-0.5, 0)) for _ in range(3)]
        for digit in self.digits:
            digit.color = tint

    def set(self, value):
        value = max(0, min(999, int(value)))
        if value == self.value:
            return
        self.value = value
        text = str(value)
        for i, digit in enumerate(self.digits):
            digit.enabled = i < len(text)
            if digit.enabled:
                digit.show(f'digit_{text[i]}')
        width = sum(d.scale_x for d in self.digits[:len(text)])
        x = -width if self.align_right else 0
        for digit in self.digits[:len(text)]:
            digit.x = x
            x += digit.scale_x


class Bar(Entity):
    """Bar art with a dark cover over the empty part."""
    def __init__(self, parent, name, x, y, height):
        super().__init__(parent=parent, position=(x, y, 0))
        image_w, image_h, left, right, fill_h = BARS[name]
        unit = height / image_h
        Image(self, name, height, origin=(-0.5, 0))
        self.full_width = (right - left) * unit
        self.cover = Entity(parent=self, model='quad', color=DARK, origin=(0.5, 0),
                            position=(right * unit, 0, -0.01), scale=(0, fill_h * unit))

    def set(self, fraction):
        fraction = max(0, min(1, fraction))
        self.cover.scale_x = self.full_width * (1 - fraction)


class HUD(Entity):
    def __init__(self, player, weapon, **kwargs):
        # never leave an older HUD on screen
        for other in list(camera.ui.children):
            if isinstance(other, HUD):
                destroy(other)

        super().__init__(parent=camera.ui, **kwargs)
        self.player = player
        self.weapon = weapon
        self.get_weapons = lambda: [self.weapon]   # main.py can supply all owned weapons

        self.panel = Entity(parent=self, z=-0.5)
        left = window.left.x + 0.02
        right = window.right.x - 0.02

        # health and stamina, bottom left
        rows = (('health', -0.45, color.red), ('stamina', -0.385, color.yellow))
        bars, numbers = {}, {}
        for name, y, tint in rows:
            Image(self.panel, f'{name}_icon', 0.05, left + 0.025, y)
            Image(self.panel, f'{name}_label', 0.035, left + 0.055, y, origin=(-0.5, 0))
            bars[name] = Bar(self.panel, f'{name}_bar', left + 0.19, y, 0.055)
            numbers[name] = Number(self.panel, left + 0.37, y, 0.04, tint)
        self.health_bar, self.stamina_bar = bars['health'], bars['stamina']
        self.health_number, self.stamina_number = numbers['health'], numbers['stamina']

        # current weapon, bottom right
        self.weapon_icon = Image(self.panel, 'pistol_icon', 0.06, right - 0.22, -0.385, -0.01)
        self.weapon_label = Image(self.panel, 'pistol_label', 0.035, right, -0.385, -0.01, origin=(0.5, 0))
        self.ammo_bar = Bar(self.panel, 'ammo_bar', right - 0.27, -0.45, 0.055)
        self.ammo_number = Number(self.panel, right, -0.45, 0.045, color.azure, align_right=True)
        self.infinity = Image(self.panel, 'infinity', 0.045, right, -0.45, -0.02, origin=(0.5, 0))

        # weapon slots, top left
        self.slots = []
        for i, name in enumerate(('pistol', 'fist', 'shotgun')):
            x = left + 0.055 + i * 0.115
            box = Image(self.panel, 'slot_default', 0.07, x, 0.43)
            icon = Image(self.panel, f'{name}_small', 0.045, x, 0.43, -0.01)
            self.slots.append((name, box, icon))

        self.death_screen = self._screen('death_screen_ui')
        self.stage_clear_screen = self._screen('Stage_Clear')
        self.game_complete_screen = self._screen('Area_Secured')

    def _screen(self, name):
        return Entity(parent=self, model='quad', texture=f'assets/textures/ui/{name}.png',
                      color=color.white, scale=(window.aspect_ratio, 1), z=0.5, enabled=False)

    def update(self):
        is_dead = self.player.health <= 0
        stage_cleared = self.player.stage_cleared
        has_next = self.player.has_next_level

        self.death_screen.enabled = is_dead
        self.stage_clear_screen.enabled = stage_cleared and has_next
        self.game_complete_screen.enabled = stage_cleared and not has_next
        self.panel.enabled = not is_dead and not stage_cleared
        if not self.panel.enabled:
            return

        self.health_bar.set(self.player.health / self.player.max_health)
        self.health_number.set(self.player.health)
        self.stamina_bar.set(self.player.stamina / self.player.max_stamina)
        self.stamina_number.set(self.player.stamina)

        # trust the weapon that is actually switched on
        weapons = self.get_weapons()
        weapon = next((w for w in weapons if w.enabled), self.weapon)
        current = type(weapon).__name__.lower()
        infinite = getattr(weapon, 'infinite_ammo', False)

        if current != getattr(self, 'shown_weapon', None):
            self.shown_weapon = current
            self.weapon_icon.show(f'{current}_icon')
            self.weapon_label.show(f'{current}_label')
        self.ammo_bar.enabled = not infinite
        self.ammo_number.enabled = not infinite
        self.infinity.enabled = infinite
        if not infinite:
            self.ammo_bar.set(weapon.ammo / max(weapon.max_ammo, 1))
            self.ammo_number.set(weapon.ammo)

        owned = {type(w).__name__.lower() for w in weapons}
        for name, box, icon in self.slots:
            state = 'selected' if name == current else 'default' if name in owned else 'empty'
            if box.texture.name != f'slot_{state}.png':
                box.show(f'slot_{state}')
            icon.enabled = name in owned

