from microbit import *
import radio

radio.on()
radio.config(length=128, group=1)

MESSAGE = '{"target_url":"http://192.168.1.100:8000/api/scores","player_id":"mb-a8f1","score":150}'

while True:
    if button_a.was_pressed():
        radio.send(MESSAGE)
        display.show(Image.HEART)
        sleep(1000)
        display.clear()
    sleep(50)