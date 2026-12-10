from PIL import Image

image = Image.open("assets/textures/player/player_pack1.png").convert("RGBA")

pixels = image.load()

for y in range(image.height):
    for x in range(image.width):
        red, green, blue, alpha = pixels[x, y]

        if red < 20 and green < 20 and blue < 20:
            pixels[x, y] = (0, 0, 0, 0)

image.save("player_pack1.png")
