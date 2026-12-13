"""Pygame endless platformer."""

from pathlib import Path
import random
import sys

import pygame
from pygame.locals import K_a, K_d, K_DOWN, K_ESCAPE, K_LEFT, K_RIGHT, K_s
from pygame.locals import K_UP, K_w, KEYDOWN, KEYUP, QUIT


FPS = 60
WINDOW_WIDTH = 960
WINDOW_HEIGHT = 640
PLAYER_SIZE = 75
BLOCK_SIZE = 30
MOVE_SPEED = 4.5
JUMP_VELOCITY = -8.0
GRAVITY = 0.55
FLIGHT_ENERGY_FRAMES = FPS * 2
FLIGHT_LIFT = 1.0
MAX_RISE_SPEED = 9.0
MAX_BLOCK_SPEED = 6.0
MIN_SPAWN_INTERVAL = 60
MAX_FALL_SPEED = 14.0
CONTROLLER_DEADZONE = 0.5

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


BASE_DIR = Path(__file__).resolve().parent


def load_image(name, size=None):
    image = pygame.image.load(str(BASE_DIR / name)).convert_alpha()
    if size is not None:
        image = pygame.transform.scale(image, size)
    return image


def draw_text(text, font, surface, x, y):
    text_object = font.render(text, True, WHITE)
    surface.blit(text_object, (x, y))


def wait_for_key():
    while True:
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit()
                sys.exit()
            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                return
            if event.type == pygame.JOYDEVICEADDED:
                connect_controller(event.device_index)
            if event.type == pygame.JOYBUTTONDOWN:
                return


controller = None


def connect_controller(device_index):
    global controller
    if controller is None:
        controller = pygame.joystick.Joystick(device_index)
        controller.init()


pygame.init()
pygame.joystick.init()
for device_index in range(pygame.joystick.get_count()):
    connect_controller(device_index)
pygame.display.set_caption("Frogger")
pygame.mouse.set_visible(False)
window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
clock = pygame.time.Clock()

font = pygame.font.SysFont(None, 48)
small_font = pygame.font.SysFont(None, 30)

pygame.mixer.music.load(str(BASE_DIR / "background.mp3"))
background = pygame.transform.scale(
    pygame.image.load(str(BASE_DIR / "background.jpg")).convert(),
    (WINDOW_WIDTH * 2, WINDOW_HEIGHT * 2),
)
platform_image = load_image("platform.png", (BLOCK_SIZE * 4, BLOCK_SIZE))
player_images = {
    "neutral_left": load_image("Sprite (Neutral).png", (PLAYER_SIZE, PLAYER_SIZE)),
    "down_left": load_image("Sprite (Down).png", (PLAYER_SIZE, PLAYER_SIZE)),
    "left_right": load_image("Sprite (Right Left).png", (PLAYER_SIZE, PLAYER_SIZE)),
    "air_down_left": load_image("Sprite (Down Air).png", (PLAYER_SIZE, PLAYER_SIZE)),
    "air_up_left": load_image("Sprite (Up Air).png", (PLAYER_SIZE, PLAYER_SIZE)),
}
for name, image in list(player_images.items()):
    player_images[name + "_flipped"] = pygame.transform.flip(image, True, False)

draw_text("Frogger", font, window, WINDOW_WIDTH // 3, WINDOW_HEIGHT // 4)
draw_text(
    "Press a key or controller button to start",
    font,
    window,
    WINDOW_WIDTH // 3 - 30,
    WINDOW_HEIGHT // 4 + 50,
)
draw_text(
    "Controls: arrows/WASD or controller left stick/D-pad to move",
    small_font,
    window,
    WINDOW_WIDTH // 7,
    WINDOW_HEIGHT // 2,
)
draw_text(
    "Objective: stay on moving platforms as long as possible",
    small_font,
    window,
    WINDOW_WIDTH // 8,
    WINDOW_HEIGHT // 2 + 50,
)
draw_text(
    "Hold Up/W or controller A to jump and fly",
    small_font,
    window,
    WINDOW_WIDTH // 8,
    WINDOW_HEIGHT // 2 + 80,
)
pygame.display.update()
wait_for_key()

pygame.mixer.music.play(-1, 0.0)

score = 0
top_score = 0
blocks = []
block_counter = 0
speed_counter = 0
direction_counter = 0
spawn_interval = 160
block_speed = 1.0
direction = 3

vertical_velocity = 0.0
flight_energy = FLIGHT_ENERGY_FRAMES
keyboard_pressed = set()
controller_pressed = set()
pressed = set()

starting_platform = pygame.Rect(
    (WINDOW_WIDTH - BLOCK_SIZE * 4) // 2,
    WINDOW_HEIGHT // 2,
    BLOCK_SIZE * 4,
    BLOCK_SIZE,
)
blocks.append(starting_platform)
player_x = starting_platform.left + (starting_platform.width - PLAYER_SIZE) // 2
player_y = starting_platform.top - PLAYER_SIZE
supported_platform = starting_platform

while True:
    score += 1
    jump_pressed = False

    for event in pygame.event.get():
        if event.type == QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.JOYDEVICEADDED:
            connect_controller(event.device_index)
        if (
            event.type == pygame.JOYDEVICEREMOVED
            and controller is not None
            and event.instance_id == controller.get_instance_id()
        ):
            controller.quit()
            controller = None
            controller_pressed.clear()

        if event.type == KEYDOWN:
            if event.key == K_ESCAPE:
                pygame.quit()
                sys.exit()
            if event.key in (K_LEFT, ord("a")):
                keyboard_pressed.add("left")
            if event.key in (K_RIGHT, ord("d")):
                keyboard_pressed.add("right")
            if event.key in (K_UP, ord("w")):
                keyboard_pressed.add("up")
                jump_pressed = True
            if event.key in (K_DOWN, ord("s")):
                keyboard_pressed.add("down")

        if event.type == KEYUP:
            if event.key in (K_LEFT, ord("a")):
                keyboard_pressed.discard("left")
            if event.key in (K_RIGHT, ord("d")):
                keyboard_pressed.discard("right")
            if event.key in (K_UP, ord("w")):
                keyboard_pressed.discard("up")
            if event.key in (K_DOWN, ord("s")):
                keyboard_pressed.discard("down")

    previous_controller_pressed = controller_pressed.copy()
    controller_pressed.clear()
    if controller is not None:
        if controller.get_numaxes() >= 2:
            axis_x = controller.get_axis(0)
            axis_y = controller.get_axis(1)
            if axis_x < -CONTROLLER_DEADZONE:
                controller_pressed.add("left")
            elif axis_x > CONTROLLER_DEADZONE:
                controller_pressed.add("right")
            if axis_y < -CONTROLLER_DEADZONE:
                controller_pressed.add("up")
            elif axis_y > CONTROLLER_DEADZONE:
                controller_pressed.add("down")

        if controller.get_numhats() > 0:
            hat_x, hat_y = controller.get_hat(0)
            if hat_x < 0:
                controller_pressed.add("left")
            elif hat_x > 0:
                controller_pressed.add("right")
            if hat_y > 0:
                controller_pressed.add("up")
            elif hat_y < 0:
                controller_pressed.add("down")

        if controller.get_numbuttons() > 0 and controller.get_button(0):
            controller_pressed.add("up")

    if (
        "up" in controller_pressed
        and "up" not in previous_controller_pressed
    ):
        jump_pressed = True
    pressed = keyboard_pressed | controller_pressed

    if "left" in pressed:
        player_x -= MOVE_SPEED
    if "right" in pressed:
        player_x += MOVE_SPEED
    if "down" in pressed:
        player_y += MOVE_SPEED
        supported_platform = None
        vertical_velocity = max(vertical_velocity, 0.0)

    if jump_pressed and supported_platform is not None:
        vertical_velocity = JUMP_VELOCITY
        supported_platform = None

    previous_bottom = player_y + PLAYER_SIZE

    if supported_platform is not None:
        vertical_velocity = 0.0
    else:
        vertical_velocity += GRAVITY
        if "up" in pressed and flight_energy > 0:
            vertical_velocity = max(
                -MAX_RISE_SPEED,
                vertical_velocity - FLIGHT_LIFT,
            )
            flight_energy -= 1
        vertical_velocity = min(MAX_FALL_SPEED, vertical_velocity)

    player_y += vertical_velocity

    block_counter += 2 if direction == 1 else 1
    if block_counter >= spawn_interval:
        block_counter = 0
        if direction == 1:
            block_x = random.randint(BLOCK_SIZE, WINDOW_WIDTH - BLOCK_SIZE * 4)
            block_y = -BLOCK_SIZE
        elif direction == 2:
            block_x = WINDOW_WIDTH
            block_y = random.randint(BLOCK_SIZE * 4, WINDOW_HEIGHT - BLOCK_SIZE * 3)
        else:
            block_x = -BLOCK_SIZE * 4
            block_y = random.randint(BLOCK_SIZE * 4, WINDOW_HEIGHT - BLOCK_SIZE * 3)
        blocks.append(
            pygame.Rect(block_x, block_y, BLOCK_SIZE * 4, BLOCK_SIZE)
        )

    for block in blocks[:]:
        old_x = block.left
        old_y = block.top

        if direction == 1:
            block.top += block_speed
        elif direction == 2:
            block.left -= block_speed
        else:
            block.left += block_speed

        if supported_platform is block:
            player_x += block.left - old_x
            player_y += block.top - old_y

        if (
            (direction == 1 and block.top >= WINDOW_HEIGHT)
            or (direction == 2 and block.right <= 0)
            or (direction == 3 and block.left >= WINDOW_WIDTH)
        ):
            if supported_platform is block:
                supported_platform = None
            blocks.remove(block)

    speed_counter += 1
    if speed_counter >= 1000:
        speed_counter = 0
        block_speed = min(MAX_BLOCK_SPEED, block_speed + 0.5)
        spawn_interval = max(MIN_SPAWN_INTERVAL, spawn_interval - 2)

    direction_counter += 1
    if direction_counter >= 500:
        direction_counter = 0
        direction = random.randint(1, 3)

    if supported_platform is not None:
        block = supported_platform
        horizontally_aligned = (
            player_x + PLAYER_SIZE > block.left
            and player_x < block.right
        )
        vertically_aligned = (
            abs((player_y + PLAYER_SIZE) - block.top) <= 2.0
        )
        if not horizontally_aligned or not vertically_aligned:
            supported_platform = None

    if vertical_velocity >= 0 and supported_platform is None:
        player_bottom = player_y + PLAYER_SIZE
        player_rect = pygame.Rect(
            round(player_x),
            round(player_y),
            PLAYER_SIZE,
            PLAYER_SIZE,
        )

        for block in blocks:
            if (
                previous_bottom <= block.top + 2.0
                and player_bottom >= block.top
                and player_rect.right > block.left
                and player_rect.left < block.right
            ):
                player_y = block.top - PLAYER_SIZE
                vertical_velocity = 0.0
                supported_platform = block
                flight_energy = FLIGHT_ENERGY_FRAMES
                break

    window.fill(BLACK)
    window.blit(background, (0, 0))
    draw_text("Score: %s" % score, font, window, 10, 0)
    draw_text("Top: %s" % top_score, small_font, window, 10, 50)

    if "down" in pressed:
        player_image = (
            player_images["down_left_flipped"]
            if "right" in pressed
            else player_images["down_left"]
        )
    elif vertical_velocity < 0:
        player_image = (
            player_images["air_up_left_flipped"]
            if "right" in pressed
            else player_images["air_up_left"]
        )
    elif vertical_velocity > 0:
        player_image = (
            player_images["air_down_left_flipped"]
            if "right" in pressed
            else player_images["air_down_left"]
        )
    elif "left" in pressed:
        player_image = player_images["left_right"]
    elif "right" in pressed:
        player_image = player_images["left_right_flipped"]
    else:
        player_image = player_images["neutral_left"]

    if "left" in pressed and "right" not in pressed:
        pass

    window.blit(player_image, (round(player_x), round(player_y)))

    for block in blocks:
        window.blit(platform_image, block)

    pygame.display.update()

    player_rect = pygame.Rect(
        round(player_x),
        round(player_y),
        PLAYER_SIZE,
        PLAYER_SIZE,
    )
    if (
        player_rect.right < 0
        or player_rect.left > WINDOW_WIDTH
        or player_rect.top > WINDOW_HEIGHT
        or player_rect.bottom < 0
    ):
        top_score = max(top_score, score)
        break

    clock.tick(FPS)

pygame.mixer.music.stop()
window.fill(BLACK)
window.blit(background, (0, 0))
draw_text("GAME OVER", font, window, WINDOW_WIDTH // 3, WINDOW_HEIGHT // 3)
draw_text(
    "Score: %s  Top: %s" % (score, top_score),
    small_font,
    window,
    WINDOW_WIDTH // 3,
    WINDOW_HEIGHT // 3 + 60,
)
pygame.display.update()
wait_for_key()
