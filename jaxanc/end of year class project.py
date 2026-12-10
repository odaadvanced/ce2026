import board
import busio
import adafruit_ssd1306
from PIL import Image, ImageDraw, ImageFont
from gpiozero import LED
from time import sleep
red = LED(16)
i2c = busio.I2C(board.SCL, board.SDA)
oled = adafruit_ssd1306.SSD1306_I2C(128, 64, i2c)
image = Image.new("1", (oled.width, oled.height))
draw = ImageDraw.Draw(image)
font = ImageFont.load_default()
red.on()

while True:
    draw.rectangle((0, 0, oled.width, oled.height), outline=0, fill=0)
    if red.is_lit:
        draw.text((25, 25), "DO NOT CROSS", font=font, fill=255)
    else:
            draw.text((30, 25), "SAFE TO WALK", font=font, fill=255)
            oled.image(image)
            oled.show()
            sleep(0.5)











from gpiozero import LED
from signal import pause

red = LED(21)
red.on()