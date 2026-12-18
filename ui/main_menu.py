
from ursina import Entity, Button, color, camera, application

MENU_ART = 'assets/textures/ui/main_menu/'

PX_TO_UI = 0.44 / 693

BUTTON_Y = {
    'new_game': 0.015,
    'tutorial': -0.115,
    'quit_game': -0.245,
}


class MainMenu(Entity):
    def __init__(self, on_start, on_tutorial=None, **kwargs):
        super().__init__(parent=camera.ui, **kwargs)

        self.on_start = on_start
        self.on_tutorial = on_tutorial

        # Original background: unchanged
        self.background = Entity(
            parent=self,
            model='quad',
            texture='assets/textures/ui/HellBoundTitle.png',
            scale=(2, 1.13),
            z=1,
        )

        self.start_button = self._make_button(
            'new_game', self.start_game
        )

        self.tutorial_button = self._make_button(
            'tutorial', self.start_tutorial
        )

        self.quit_button = self._make_button(
            'quit_game', application.quit
        )

    @staticmethod
    def _fit(entity):
        if not entity.texture:
            return

        entity.texture.filtering = None

        entity.scale = (
            entity.texture.width * PX_TO_UI,
            entity.texture.height * PX_TO_UI,
        )

    def _show(self, button, selected=False):
        suffix = '_selected' if selected else ''

        texture_path = (
            f'{MENU_ART}{button.art_name}{suffix}.png'
        )

        button.texture = texture_path
        self._fit(button)

    def _make_button(self, name, on_click):
        button = Button(
            parent=self,
            texture=f'{MENU_ART}{name}.png',
            color=color.white,
            highlight_color=color.white,
            pressed_color=color.white,
            position=(0, BUTTON_Y[name]),
        )

        button.art_name = name
        self._fit(button)

        button.on_mouse_enter = lambda: self._show(
            button, True
        )

        button.on_mouse_exit = lambda: self._show(
            button, False
        )

        button.on_click = on_click

        return button

    def start_game(self):
        self.enabled = False
        self.on_start()

    def start_tutorial(self):
        if self.on_tutorial is None:
            return

        self.enabled = False
        self.on_tutorial()

