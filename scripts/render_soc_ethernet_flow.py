from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
OUT = ASSETS / "soc-ethernet-flow.gif"


def font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


TITLE = font(34, True)
SUB = font(17)
CARD = font(18, True)
SMALL = font(13)
MONO = font(14, True)


def draw_card(draw, box, title, detail, fill):
    x1, y1, _, _ = box
    draw.rounded_rectangle(box, radius=18, fill=fill, outline=(148, 163, 184), width=2)
    draw.text((x1 + 18, y1 + 18), title, font=CARD, fill=(15, 23, 42))
    draw.text((x1 + 18, y1 + 50), detail, font=SMALL, fill=(51, 65, 85))


def frame(active):
    img = Image.new("RGB", (960, 340), (15, 23, 42))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((24, 22, 936, 318), radius=26, fill=(248, 250, 252))
    draw.text((52, 44), "SoC Ethernet Controller", font=TITLE, fill=(15, 23, 42))
    draw.text((54, 88), "DE10-Standard Cyclone V: client payload, HPS Linux server, FPGA display.", font=SUB, fill=(71, 85, 105))

    cards = [
        ("Client", "PC or Android", (186, 218, 255)),
        ("TCP Port", "LAN 5000", (204, 251, 241)),
        ("HPS Linux", "Python server", (254, 249, 195)),
        ("FPGA Bridge", "PIO write", (254, 226, 226)),
        ("HEX Display", "HEX0-HEX5", (233, 213, 255)),
    ]
    x = 48
    for index, (name, detail, color) in enumerate(cards):
        fill = color if index == active else (241, 245, 249)
        draw_card(draw, (x, 146, x + 152, 245), name, detail, fill)
        x += 178

    draw.rounded_rectangle((52, 270, 908, 300), radius=12, fill=(15, 23, 42))
    snippets = [
        "Send the payload ABC123",
        "Receive the payload on TCP port 5000",
        "Normalize the text to six characters",
        "Write six PIO registers",
        "Display the text across HEX5 to HEX0",
    ]
    draw.text((74, 279), snippets[active], font=MONO, fill=(125, 211, 252))
    draw.text((700, 279), "Prototype scope: LAN only", font=MONO, fill=(226, 232, 240))
    return img


def main():
    frames = [frame(index) for index in range(5)]
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=1100, loop=0, optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
