from microbit import *
import radio
import random

# Konfiguracja radia zgodna z bramka odbiorcza (przekaznik/microbit.py)
radio.on()
radio.config(length=128, group=1)

# Adres docelowy backendu (dla wdrozenia na Vercel podmien na https://<twoja-domena>.vercel.app/api/scores)
TARGET_URL = "http://192.168.1.100:8000/api/scores"

TICK_MS = 40
STARTING_LIVES = 3
COUNTDOWN_STEP_MS = 750
BASE_STEP_MS = 480
MIN_STEP_MS = 180


def get_player_id():
    try:
        import machine

        uid = machine.unique_id()
        return "mb-" + "".join("%02x" % b for b in uid[-2:])
    except Exception:
        return "mb-a8f1"


PLAYER_ID = get_player_id()


def build_payload(player_id, score):
    return '{"target_url":"%s","player_id":"%s","score":%d}' % (
        TARGET_URL,
        player_id,
        score,
    )


def send_score(score):
    payload = build_payload(PLAYER_ID, score)
    radio.send(payload)
    display.show(Image.HEART)
    sleep(1200)
    display.clear()


def flush_buttons():
    button_a.was_pressed()
    button_b.was_pressed()


def wait_for_start():
    flush_buttons()
    frames = [Image.DIAMOND_SMALL, Image.DIAMOND]
    idx = 0
    while True:
        display.show(frames[idx])
        idx = 1 - idx
        for _ in range(8):
            if button_a.was_pressed() or button_b.was_pressed():
                return
            sleep(40)


def countdown():
    for n in ("3", "2", "1"):
        display.show(n)
        sleep(COUNTDOWN_STEP_MS)
    display.clear()
    sleep(200)
    flush_buttons()


def show_lives(lives):
    display.clear()
    start_x = (5 - lives) // 2
    for i in range(lives):
        display.set_pixel(start_x + i, 2, 9)
    sleep(1500)
    display.clear()
    sleep(250)


def spawn_wave(score, star):
    if score < 80:
        count = 1
    elif score < 200:
        count = random.randint(1, 2)
    else:
        count = random.randint(2, 3)

    cols = [0, 1, 2, 3, 4]
    new_meteors = []
    for _ in range(count):
        pos = random.randrange(len(cols))
        col = cols.pop(pos)
        new_meteors.append([col, 0])

    new_star = star
    if new_star is None and cols and random.randint(1, 4) == 1:
        star_col = cols[random.randrange(len(cols))]
        new_star = [star_col, 0]

    return new_meteors, new_star


def draw_frame(player_x, meteors, star, frame_idx):
    display.clear()
    for mx, my in meteors:
        if 0 <= my <= 4:
            display.set_pixel(mx, my, 5)
    if star is not None and 0 <= star[1] <= 4:
        star_brightness = 9 if (frame_idx // 2) % 2 == 0 else 3
        display.set_pixel(star[0], star[1], star_brightness)
    display.set_pixel(player_x, 4, 9)


def play_game():
    player_x = 2
    lives = STARTING_LIVES
    score = 0
    meteors = []
    star = None
    elapsed_ms = 0
    wave_step = 0
    frame_idx = 0

    countdown()

    while lives > 0:
        if button_a.was_pressed() and player_x > 0:
            player_x -= 1
        if button_b.was_pressed() and player_x < 4:
            player_x += 1

        step_ms = max(MIN_STEP_MS, BASE_STEP_MS - (score // 25) * 15)
        if elapsed_ms >= step_ms:
            elapsed_ms = 0

            for m in meteors:
                m[1] += 1
            if star is not None:
                star[1] += 1

            hit = False
            survived = 0
            remaining_meteors = []
            for m in meteors:
                if m[1] == 4:
                    if m[0] == player_x:
                        hit = True
                    else:
                        survived += 1
                elif m[1] < 4:
                    remaining_meteors.append(m)
            meteors = remaining_meteors

            if star is not None:
                if star[1] == 4:
                    if star[0] == player_x:
                        score += 25
                    star = None
                elif star[1] > 4:
                    star = None

            if hit:
                lives -= 1
                meteors = []
                star = None
                wave_step = 0
                elapsed_ms = 0

                display.show(Image.NO)
                sleep(600)

                if lives > 0:
                    show_lives(lives)
                    countdown()
            elif survived > 0:
                score += 10

            if lives > 0 and not hit:
                wave_step += 1
                if wave_step % 2 == 1:
                    new_meteors, star = spawn_wave(score, star)
                    meteors.extend(new_meteors)

        draw_frame(player_x, meteors, star, frame_idx)
        frame_idx += 1
        sleep(TICK_MS)
        elapsed_ms += TICK_MS

    display.show(Image.SKULL)
    sleep(1100)
    display.scroll("SCORE:%d" % score, delay=120)
    send_score(score)
    sleep(400)


while True:
    wait_for_start()
    play_game()
