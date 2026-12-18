from ursina import Entity, Button, color, camera, application


class MainMenu(Entity):
    def __init__(self, on_start, on_tutorial=None, **kwargs):
        super().__init__(parent=camera.ui, **kwargs)
        self.on_start = on_start
        self.on_tutorial = on_tutorial

        self.background = Entity(
            parent=self,
            model='quad',
            texture='assets/textures/ui/HellBoundTitle.png',
            scale=(2, 1.13),
            z=1,
        )

        self.start_button = Button(
            parent=self,
            texture='assets/textures/ui/M_NGAME.png',
            color=color.red,
            scale=(0.30, 0.06),
            position=(0, -0.1),
        )
        self.start_button.on_click = self.start_game

        # Plain text button until there is a matching image like M_NGAME.png
        self.tutorial_button = Button(
            parent=self,
            text='TUTORIAL',
            color=color.dark_gray,
            scale=(0.24, 0.05),
            position=(0, -0.17),
        )
        self.tutorial_button.on_click = self.start_tutorial

        self.quit_button = Button(
            parent=self,
            texture='assets/textures/ui/M_QUITG.png',
            color=color.gray,
            scale=(0.2, 0.08),
            position=(0, -0.27),
        )
        self.quit_button.on_click = application.quit

    def start_game(self):
        self.enabled = False
        self.on_start()

    def start_tutorial(self):
        if self.on_tutorial is None:
            return
        self.enabled = False
        self.on_tutorial()
