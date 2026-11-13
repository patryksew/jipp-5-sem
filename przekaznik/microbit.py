from microbit import *
import radio

radio.on()
radio.config(length=128, group=1)

# Inicjalizacja portu szeregowego UART do komunikacji z Arduino (115200 baud)
uart.init(baudrate=115200)

while True:
    msg = radio.receive()
    if msg is not None:
        # 1. Przekazanie ramki JSON do Arduino przez UART (zakończone znakiem nowej linii \n)
        uart.write(msg + "\n")
        
        # 2. Wyświetlenie na ekranie Micro:bita
        display.scroll(msg)
        
    sleep(50)
