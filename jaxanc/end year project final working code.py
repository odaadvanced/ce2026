import time
import fcntl
import RPi.GPIO as GPIO

BUTTON_PIN = 18
BUZZER_PIN = 23
RED_LED = 16
GREEN_LED = 12
YELLOW_LED = 21
I2C_BUS = 1
I2C_ADDR = 0x27
DISPLAY_TYPE = "lcd"
BUZZER_IS_PASSIVE = True
WAIT_BUZZER_FREQ = 1800
WALK_BUZZER_FREQ = 2600
BEEP_DURATION = 0.16
WAIT_SECONDS = 15
WALK_SECONDS = 15
YELLOW_SECONDS = 3

I2C_SLAVE = 0x0703
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

for pin in (RED_LED, GREEN_LED, YELLOW_LED, BUZZER_PIN):
    GPIO.setup(pin, GPIO.OUT)
    GPIO.output(pin, GPIO.LOW)

GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)

buzzer_pwm = None
if BUZZER_IS_PASSIVE:
    buzzer_pwm = GPIO.PWM(BUZZER_PIN, WALK_BUZZER_FREQ)
    buzzer_pwm.start(0)

fd = open(f"/dev/i2c-{I2C_BUS}", "rb+", buffering=0)
fcntl.ioctl(fd, I2C_SLAVE, I2C_ADDR)

BACKLIGHT, ENABLE = 0x08, 0x04


def lcd_pulse(val):
    fd.write(bytes([val | ENABLE | BACKLIGHT]))
    time.sleep(0.0005)
    fd.write(bytes([(val & ~ENABLE) | BACKLIGHT]))
    time.sleep(0.0005)


def lcd_send(val, mode=0):
    lcd_pulse(mode | (val & 0xF0))
    lcd_pulse(mode | ((val << 4) & 0xF0))


def lcd_init():
    for nib in (0x30, 0x30, 0x30, 0x20):
        lcd_pulse(nib)
        time.sleep(0.005)
    lcd_send(0x28, 0)
    lcd_send(0x0C, 0)
    lcd_send(0x01, 0)
    time.sleep(0.005)


def lcd_show(line1, line2=""):
    lcd_send(0x80, 0)
    for ch in f"{line1:<16}"[:16]:
        lcd_send(ord(ch), 1)
    lcd_send(0xC0, 0)
    for ch in f"{line2:<16}"[:16]:
        lcd_send(ord(ch), 1)


FONT = {
    "0": [0x3E, 0x51, 0x49, 0x45, 0x3E], "1": [0x00, 0x42, 0x7F, 0x40, 0x00],
    "2": [0x42, 0x61, 0x51, 0x49, 0x46], "3": [0x21, 0x41, 0x45, 0x4B, 0x31],
    "4": [0x18, 0x14, 0x12, 0x7F, 0x10], "5": [0x27, 0x45, 0x45, 0x45, 0x39],
    "6": [0x3C, 0x4A, 0x49, 0x49, 0x30], "7": [0x01, 0x71, 0x09, 0x05, 0x03],
    "8": [0x36, 0x49, 0x49, 0x49, 0x36], "9": [0x06, 0x49, 0x49, 0x29, 0x1E],
    "A": [0x7E, 0x11, 0x11, 0x11, 0x7E], "C": [0x3E, 0x41, 0x41, 0x41, 0x22],
    "D": [0x7F, 0x41, 0x41, 0x22, 0x1C], "E": [0x7F, 0x49, 0x49, 0x49, 0x41],
    "M": [0x7F, 0x02, 0x0C, 0x02, 0x7F], "N": [0x7F, 0x04, 0x08, 0x10, 0x7F],
    "O": [0x3E, 0x41, 0x41, 0x41, 0x3E], "R": [0x7F, 0x09, 0x19, 0x29, 0x46],
    "S": [0x46, 0x49, 0x49, 0x49, 0x31], "T": [0x01, 0x01, 0x7F, 0x01, 0x01],
    "Y": [0x07, 0x08, 0x70, 0x08, 0x07], "a": [0x20, 0x54, 0x54, 0x54, 0x78],
    "c": [0x38, 0x44, 0x44, 0x44, 0x20], "d": [0x38, 0x44, 0x44, 0x48, 0x7F],
    "e": [0x38, 0x54, 0x54, 0x54, 0x18], "n": [0x7C, 0x08, 0x04, 0x04, 0x78],
    "o": [0x38, 0x44, 0x44, 0x44, 0x38], "r": [0x7C, 0x08, 0x04, 0x04, 0x08],
    "s": [0x48, 0x54, 0x54, 0x54, 0x20], "t": [0x04, 0x3F, 0x44, 0x40, 0x20],
    "u": [0x3C, 0x40, 0x40, 0x20, 0x7C], "y": [0x0C, 0x50, 0x50, 0x50, 0x3C],
    ":": [0x00, 0x36, 0x36, 0x00, 0x00],
    " ": [0x00, 0x00, 0x00, 0x00, 0x00],
}


def oled_cmd(*bs):
    fd.write(bytes([0x00, *bs]))


def oled_init():
    oled_cmd(0xAE, 0x20, 0x00, 0x8D, 0x14, 0xAF)


def oled_draw_line(page, text):
    oled_cmd(0x21, 0, 127, 0x22, page, page)
    buf = bytearray(128)
    x = 4
    for ch in text:
        for col in FONT.get(ch, FONT[" "]):
            if x < 127:
                buf[x] = col
                x += 1
        x += 1
    fd.write(bytes([0x40]) + buf)


def oled_show(line1, line2=""):
    oled_draw_line(1, line1)
    oled_draw_line(3, line2)


def show_status(line1, line2=""):
    if DISPLAY_TYPE == "oled":
        oled_show(line1, line2)
    else:
        lcd_show(line1, line2)


def set_leds(red=False, green=False, yellow=False):
    GPIO.output(RED_LED, GPIO.HIGH if red else GPIO.LOW)
    GPIO.output(GREEN_LED, GPIO.HIGH if green else GPIO.LOW)
    GPIO.output(YELLOW_LED, GPIO.HIGH if yellow else GPIO.LOW)


def beep(duration=BEEP_DURATION, freq=WALK_BUZZER_FREQ):
    if BUZZER_IS_PASSIVE:
        buzzer_pwm.ChangeFrequency(freq)
        buzzer_pwm.ChangeDutyCycle(50)
        time.sleep(duration)
        buzzer_pwm.ChangeDutyCycle(0)
    else:
        GPIO.output(BUZZER_PIN, GPIO.HIGH)
        time.sleep(duration)
        GPIO.output(BUZZER_PIN, GPIO.LOW)
def countdown_and_beep(status_text, seconds, freq):
    for sec in range(seconds, 0, -1):
        tick_start = time.monotonic()
        line2 = f"Time: {sec:2d}s"
        print(f"[{status_text}] {line2} ({freq}Hz)")
        show_status(status_text, line2)
        beep(BEEP_DURATION, freq)
        remaining = 1.0 - (time.monotonic() - tick_start)
        if remaining > 0:
            time.sleep(remaining)


def wait_for_button():
    print("Red countdown complete. Press button on GPIO 18 to start green...")
    show_status("Do not cross", "Press button")
    while GPIO.input(BUTTON_PIN) == GPIO.HIGH:
        time.sleep(0.02)
    time.sleep(0.05)
    while GPIO.input(BUTTON_PIN) == GPIO.LOW:
        time.sleep(0.02)
    time.sleep(0.05)


if DISPLAY_TYPE == "oled":
    oled_init()
    for p in range(8):
        oled_draw_line(p, "")
else:
    lcd_init()

print("Testing buzzer on GPIO", BUZZER_PIN)
beep(0.2, WALK_BUZZER_FREQ)

try:
    while True:
        set_leds(red=True, green=False, yellow=False)
        wait_for_button()

        countdown_and_beep("Do not cross", WAIT_SECONDS, WAIT_BUZZER_FREQ)


        set_leds(red=False, green=True, yellow=False)
        countdown_and_beep("May cross", WALK_SECONDS, WALK_BUZZER_FREQ)

        set_leds(red=False, green=False, yellow=True)
        line2 = f"Time: {YELLOW_SECONDS:2d}s"
        print(f"[Do not cross] {line2}")
        show_status("Do not cross", line2)
        countdown_and_beep("May cross", YELLOW_SECONDS, WALK_BUZZER_FREQ)


except KeyboardInterrupt:
    print("\nStopping crosswalk controller.")
finally:
    if buzzer_pwm is not None:
        buzzer_pwm.stop()
    set_leds(False, False, False)
    GPIO.cleanup()
    fd.close()