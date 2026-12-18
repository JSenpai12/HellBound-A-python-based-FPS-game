import random

from ursina import *

from entities.weapons.weapon_base import WeaponBase
from entities.enemies.demon import Demon
from entities.enemies.final_boss import FinalBoss  # NEW
from entities.enemies.imp import Imp
from entities.pickups.ammo import AmmoPickup
from entities.pickups.health import HealthPickup
from entities.player import Player
from entities.weapons.pistol import Pistol
from entities.weapons.shotgun import Shotgun
from entities.weapons.fist import Fist
from levels.level_loader import get_random_open_positions, load_level
from levels.levels_objects import ExitTrigger
from ui.hud import HUD
from ui.main_menu import MainMenu
from entities.enemies.mini_boss import MiniBoss
from ui.minimap import Minimap
from ui.pause_menu import PauseMenu
from tutorial.tutorial import Tutorial, TUTORIAL_EXIT


app = Ursina()
window.fullscreen = True


GAME_LEVELS = [
    {
        "path": "levels/level_data/e1m1.json",
        "exit_position": (120, 1, 44),
        "mode": "exit",
        "enemy_count": 15,
    },
    {
        "path": "levels/level_data/e1m2.json",
        "exit_position": (144, 1, 56),
        "mode": "exit",
        "enemy_count": 30,
    },
    {
        "path": "levels/level_data/e1m3.json",
        "exit_position": (32, 1, 28),
        "mode": "exit",
        "enemy_count": 15,
        "enemy_classes": [Imp, Demon],
    },
    {
        "path": "levels/level_data/e1m4.json",
        "exit_position": (28, 1, 44),
        "mode": "exit",
        "enemy_count": 15,
        "enemy_classes": [Imp, Demon],
        "reward_weapon": Shotgun,
    },
    {  # CHANGED: no exit, one Baron at a fixed spot
        "path": "levels/level_data/e1m5.json",
        "mode": "boss",
        "enemy_positions": [(120, 1, 32)],
        "enemy_classes": [MiniBoss],
        # TEST: swap MiniBoss for FinalBoss above to reach the Spider quickly
    },
    {  # CHANGED: no exit, Spider Mastermind at the open spot
        "path": "levels/level_data/e1m52.json",
        "mode": "boss",
        "enemy_positions": [(120, 1, 32)],
        "enemy_classes": [FinalBoss],
    },
]

TUTORIAL_LEVELS = [
    {
        "path": "levels/level_data/tutorial.json",
        "exit_position": TUTORIAL_EXIT,
        "mode": "tutorial",
    },
]
LEVELS = GAME_LEVELS  # swapped to TUTORIAL_LEVELS while the tutorial is running
tutorial_run = None

current_level_entities = []
exit_trigger = None
current_enemies = []
player = None
weapon = None
owned_weapons = []
hud = None
pause_menu = None
minimap = None
active_pickups = []
AMMO_DROP_CHANCE = 0.35
HEALTH_DROP_CHANCE = 0.20

current_level_index = 0
boss_remaining = 0  # NEW



def load_current_level():
    global current_level_entities, exit_trigger, active_pickups, boss_remaining, tutorial_run  # CHANGED

    level = LEVELS[current_level_index]
    is_last = current_level_index == len(LEVELS) - 1

    for e in current_level_entities:
        destroy(e)
    for p in active_pickups:
        destroy(p)
    active_pickups = []
    if exit_trigger:
        destroy(exit_trigger)
        exit_trigger = None

    entities, start_pos = load_level(level["path"])
    current_level_entities = entities
    player.position = start_pos

    if minimap:
        minimap.load(level["path"], level.get("exit_position"))

    if not is_last and level.get("exit_position"):
        exit_trigger = ExitTrigger(
            on_trigger=lambda: complete_stage(),
            player=player,
            position=level["exit_position"],
        )

    # CHANGED: fixed positions for boss levels, random positions otherwise
    enemy_classes = level.get("enemy_classes", [Imp])
    positions = level.get("enemy_positions")
    if positions is None:
        count = level.get("enemy_count", 0)
        positions = get_random_open_positions(level["path"], count=count) if count > 0 else []

    boss_remaining = len(positions) if level.get("mode") == "boss" else 0
    spawn_enemies(positions, enemy_classes=enemy_classes)

    if tutorial_run:
        tutorial_run.cleanup()
        tutorial_run = None
    if level.get("mode") == "tutorial":
        tutorial_run = Tutorial(
            player=player,
            get_weapons=lambda: owned_weapons,
            on_complete=complete_stage,
            exit_position=level["exit_position"],
        )


def spawn_enemies(positions, enemy_classes=None):
    global current_enemies

    if enemy_classes is None:
        enemy_classes = [Imp]

    for e in current_enemies:
        destroy(e)
    current_enemies = []

    for pos in positions:
        enemy_class = random.choice(enemy_classes)
        enemy = enemy_class(position=pos)
        enemy.target = player
        enemy.on_death = handle_enemy_death
        current_enemies.append(enemy)


def handle_enemy_death(position):
    global boss_remaining  # NEW

    roll = random.random()

    if roll < AMMO_DROP_CHANCE:
        ammo_weapons = [w for w in owned_weapons if not getattr(w, "infinite_ammo", False)]
        target_weapon = random.choice(ammo_weapons)
        pickup = AmmoPickup(
            position=position,
            amount=getattr(target_weapon, "pickup_ammo", 12),
            weapon=target_weapon,
        )
        pickup.set_player(player)
        active_pickups.append(pickup)

    elif roll < AMMO_DROP_CHANCE + HEALTH_DROP_CHANCE:
        pickup = HealthPickup(position=position, amount=25, player=player)
        pickup.set_player(player)
        active_pickups.append(pickup)
 
    # NEW: boss levels end when the last boss finishes dying
    if boss_remaining > 0:
        boss_remaining -= 1
        if boss_remaining == 0:
            complete_stage()


def complete_stage():
    is_last = current_level_index == len(LEVELS) - 1
    player.stage_cleared = True
    player.has_next_level = not is_last
    player.enabled = False

    reward = LEVELS[current_level_index].get("reward_weapon")
    if reward and give_weapon(reward):
        hud.notice = f"NEW WEAPON: {type(weapon).__name__.upper()}"


def advance_to_next_stage():
    global current_level_index

    hud.notice = ""

    player.stage_cleared = False
    player.has_next_level = False
    player.enabled = True

    current_level_index += 1
    load_current_level()


def restart_game():
    global current_level_index

    reset_weapons()
    player.health = player.max_health
    player.won = False
    player.stage_cleared = False
    player.has_next_level = False
    player.enabled = True
    grant_rewards_before(current_level_index)
    load_current_level()

def equip_weapon(index):
    global weapon
    if index < 0 or index >= len(owned_weapons):
        return
    if owned_weapons[index] is weapon:
        return
    weapon.unequip()
    weapon = owned_weapons[index]
    weapon.equip()
    hud.weapon = weapon

    for e in list(camera.ui.children):
        if isinstance(e, WeaponBase) and e is not weapon:
            e.unequip()


def give_weapon(weapon_class):
    if any(isinstance(w, weapon_class) for w in owned_weapons):
        return False
    owned_weapons.append(weapon_class(player=player))
    equip_weapon(len(owned_weapons) - 1)
    return True


def cycle_weapon(step):
    if len(owned_weapons) < 2:
        return
    if player.health <= 0 or player.stage_cleared:
        return
    equip_weapon((owned_weapons.index(weapon) + step) % len(owned_weapons))


STARTING_WEAPONS = (Pistol, Fist)


def reset_weapons():
    global weapon, owned_weapons
    keep = [w for w in owned_weapons if isinstance(w, STARTING_WEAPONS)]
    for w in owned_weapons:
        if w not in keep:
            destroy(w)
    owned_weapons = keep
    for w in owned_weapons:
        w.unequip()
        if not getattr(w, "infinite_ammo", False):
            w.ammo = w.max_ammo
    weapon = next(w for w in owned_weapons if isinstance(w, Pistol))
    weapon.equip()
    hud.weapon = weapon


def grant_rewards_before(index):
    # Used by the number-key level jump, so jumping to e1m5 still gives you the shotgun
    for level in LEVELS[:index]:
        reward = level.get("reward_weapon")
        if reward:
            give_weapon(reward)


def jump_to_level(index):
    global current_level_index

    if LEVELS is TUTORIAL_LEVELS:  # no level skipping in the tutorial
        return

    if index < 0 or index >= len(LEVELS):
        print(f"No level at index {index + 1} (valid range: 1-{len(LEVELS)})")
        return

    current_level_index = index
    player.health = player.max_health
    player.stage_cleared = False
    player.has_next_level = False
    player.enabled = True
    hud.notice = ""
    grant_rewards_before(index)
    load_current_level()
    print(f"Jumped to level {index + 1}: {LEVELS[index]['path']}")


def teleport_to_exit():
    if LEVELS is TUTORIAL_LEVELS:
        return

    level = LEVELS[current_level_index]
    exit_pos = level.get("exit_position")

    if exit_pos is None:
        print(f"Level {current_level_index + 1} has no exit position set")
        return

    offset_distance = 6
    ex, ey, ez = exit_pos
    player.position = (ex - offset_distance, ey, ez)
    print(f"Teleported near exit at {player.position} (exit itself at {exit_pos})")


def return_to_menu():
    global current_level_entities, exit_trigger, current_enemies, active_pickups, player, weapon, hud, minimap, owned_weapons, pause_menu, tutorial_run, LEVELS

    if tutorial_run:
        tutorial_run.cleanup()
        tutorial_run = None
    LEVELS = GAME_LEVELS

    for e in current_level_entities:
        destroy(e)
    current_level_entities = []

    for e in current_enemies:
        destroy(e)
    current_enemies = []

    for p in active_pickups:
        destroy(p)
    active_pickups = []

    for w in owned_weapons:
        destroy(w)
    owned_weapons = []
    weapon = None

    if exit_trigger:
        destroy(exit_trigger)
        exit_trigger = None

    if hud:
        destroy(hud)
        hud = None

    if pause_menu:
        destroy(pause_menu)
        pause_menu = None

    if minimap:
        destroy(minimap)
        minimap = None

    if player:
        destroy(player)
        player = None

    mouse.locked = False
    menu.enabled = True


def start_game(tutorial_mode=False):
    global player, weapon, hud, owned_weapons, minimap, current_level_index, pause_menu, LEVELS

    if player:          # a game is already running
        return

    LEVELS = TUTORIAL_LEVELS if tutorial_mode else GAME_LEVELS
    current_level_index = 0
    player = Player()
    player.gravity = 0.5
    weapon = Pistol(player=player)
    fist = Fist(player=player)
    fist.unequip()  # start with the pistol equipped()
    owned_weapons = [weapon, fist]
    hud = HUD(player, weapon)
    hud.get_bosses = lambda: current_enemies if boss_remaining > 0 else []  # NEW
    minimap = Minimap(player, get_enemies=lambda: current_enemies)

    pause_menu = PauseMenu(
        on_menu=return_to_menu,
        on_quit=return_to_menu,
        on_settings=lambda: print("Settings not made yet"),
        can_open=lambda: player.health > 0 and not player.stage_cleared,
    )

    load_current_level()

    mouse.locked = True


def start_tutorial():
    start_game(tutorial_mode=True)


menu = MainMenu(on_start=start_game, on_tutorial=start_tutorial)
# after menu = MainMenu(on_start=start_game)
mouse.locked = False


def input(key):
    if weapon is None:
        return

    if key == "escape" and pause_menu:
        if player.health > 0 and not player.stage_cleared:
            pause_menu.open()
        return

    if key == "left mouse down":
        if player.health > 0 and not player.stage_cleared:
            weapon.fire()
    if key == "r":
        if player.health <= 0:
            restart_game()
    if key == "q" or key == "scroll up":
        cycle_weapon(1)
    if key == "scroll down":
        cycle_weapon(-1)
    if key == "space":
        if player.stage_cleared:
            if player.has_next_level:
                advance_to_next_stage()
            else:
                return_to_menu()
    if key == "shift":
        player.start_sprint()
    if key == "shift up":
        player.stop_sprint()

    if key.isdigit():
        jump_to_level(int(key) - 1)

    if key == "e":
        teleport_to_exit()



app.run()
