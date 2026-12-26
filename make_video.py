#!/usr/bin/env python3
"""Render the 1 Prompt Art promo video, frame by frame, with PIL.

One framed canvas. Prompt chips land one at a time and each paints a
new element into the same picture: a purple moon, a tiny lighthouse,
whales in the clouds, a river of gold. Then an empty prompt slot
pulses under the finished painting -- your prompt could be next.

Output: video.mp4 (720x1280, H.264 + AAC), piped raw frames to ffmpeg.
Deterministic: every frame is a pure function of its index.
"""

import math
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 720, 1280
FPS = 24
SECONDS = 19
FRAMES = FPS * SECONDS

INK = (24, 22, 38)
PAPER = (246, 241, 230)
GOLD = (232, 184, 75)
PURPLE = (124, 92, 214)
TEAL = (38, 166, 154)
CORAL = (240, 113, 90)
SKY_TOP = (38, 44, 92)
SKY_LOW = (214, 138, 120)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_PLAIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_PLAIN, size)


def ease(x):
    """Smoothstep easing, clamped to [0, 1]."""
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def phase(t, start, length):
    """Progress 0..1 of an event that begins at `start` seconds."""
    return ease((t - start) / length)


def lerp(a, b, x):
    return a + (b - a) * x


def blend(color_a, color_b, x):
    return tuple(int(lerp(a, b, x)) for a, b in zip(color_a, color_b))


def rounded(draw, box, radius, **kwargs):
    draw.rounded_rectangle(box, radius=radius, **kwargs)


def centered(draw, text, y, fnt, fill, width=WIDTH):
    box = draw.textbbox((0, 0), text, font=fnt)
    draw.text(((width - (box[2] - box[0])) / 2, y), text, font=fnt, fill=fill)


# Canvas geometry inside the frame.
CX0, CY0, CX1, CY1 = 70, 300, 650, 940


def paint_sky(draw, t):
    """Gradient dusk sky plus a hill silhouette, revealed by a wipe."""
    reveal = phase(t, 0.4, 1.6)
    right = int(lerp(CX0, CX1, reveal))
    if right <= CX0:
        return
    for y in range(CY0, CY1):
        shade = blend(SKY_TOP, SKY_LOW, (y - CY0) / (CY1 - CY0))
        draw.line([(CX0, y), (right, y)], fill=shade)
    # Stars fade in with the sky.
    for i in range(46):
        sx = CX0 + (i * 137) % (CX1 - CX0 - 20) + 10
        sy = CY0 + (i * 89) % 300 + 16
        if sx < right:
            twinkle = 0.55 + 0.45 * math.sin(t * 2.4 + i * 1.7)
            star = blend(SKY_TOP, (255, 246, 214), reveal * twinkle)
            draw.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=star)
    # Rolling hills.
    hill = []
    for x in range(CX0, right + 1, 8):
        y = 800 + 46 * math.sin((x - CX0) / 130.0) + 18 * math.sin((x - CX0) / 47.0)
        hill.append((x, y))
    if len(hill) > 2:
        draw.polygon(hill + [(right, CY1), (CX0, CY1)], fill=(34, 52, 66))


def paint_moon(draw, t):
    """Prompt 1: a purple moon rises and grows."""
    grow = phase(t, 3.4, 1.4)
    if grow <= 0:
        return
    radius = lerp(8, 86, grow)
    cx, cy = 478, lerp(560, 452, grow)
    halo = blend(SKY_TOP, PURPLE, 0.35 * grow)
    draw.ellipse([cx - radius - 26, cy - radius - 26, cx + radius + 26, cy + radius + 26], fill=halo)
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=PURPLE)
    for dx, dy, r in ((-30, -18, 15), (24, 26, 11), (34, -34, 8)):
        crater = blend(PURPLE, INK, 0.28)
        draw.ellipse(
            [cx + dx * grow - r * grow, cy + dy * grow - r * grow,
             cx + dx * grow + r * grow, cy + dy * grow + r * grow],
            fill=crater,
        )


def paint_lighthouse(draw, t):
    """Prompt 2: a tiny lighthouse on the left hill, beam sweeping."""
    rise = phase(t, 6.6, 1.2)
    if rise <= 0:
        return
    base_y = 838
    top_y = lerp(base_y, 640, rise)
    x = 168
    draw.polygon([(x - 30, base_y), (x + 30, base_y), (x + 17, top_y + 34), (x - 17, top_y + 34)], fill=PAPER)
    for i, frac in enumerate((0.24, 0.52, 0.80)):
        stripe_y = lerp(base_y, top_y + 34, frac)
        half = lerp(30, 17, frac)
        if stripe_y > top_y + 30:
            draw.rectangle([x - half, stripe_y - 13, x + half, stripe_y + 13], fill=CORAL)
    draw.rectangle([x - 20, top_y + 8, x + 20, top_y + 36], fill=INK)
    draw.polygon([(x - 26, top_y + 10), (x + 26, top_y + 10), (x, top_y - 26)], fill=CORAL)
    glow = 0.5 + 0.5 * math.sin(t * 3.0)
    lamp = blend((255, 214, 120), (255, 244, 200), glow)
    draw.ellipse([x - 10, top_y + 13, x + 10, top_y + 33], fill=lamp)
    if rise >= 1:
        sweep = math.sin(t * 0.9)
        beam_end = (x + 330, top_y + 23 + sweep * 90)
        draw.polygon([(x + 8, top_y + 16), (x + 8, top_y + 32), beam_end], fill=(255, 226, 150))


def paint_whale(draw, cx, cy, scale, flip, color):
    """One simple whale silhouette: body, tail fluke, eye, belly line."""
    body = [
        (cx - 88 * scale * flip, cy),
        (cx - 40 * scale * flip, cy - 34 * scale),
        (cx + 34 * scale * flip, cy - 30 * scale),
        (cx + 78 * scale * flip, cy - 6 * scale),
        (cx + 84 * scale * flip, cy + 12 * scale),
        (cx + 30 * scale * flip, cy + 30 * scale),
        (cx - 44 * scale * flip, cy + 26 * scale),
    ]
    draw.polygon(body, fill=color)
    tail_x = cx - 88 * scale * flip
    draw.polygon(
        [(tail_x, cy), (tail_x - 42 * scale * flip, cy - 30 * scale),
         (tail_x - 34 * scale * flip, cy + 4 * scale),
         (tail_x - 44 * scale * flip, cy + 34 * scale)],
        fill=color,
    )
    draw.ellipse(
        [cx + 52 * scale * flip - 4, cy - 8 * scale - 4,
         cx + 52 * scale * flip + 4, cy - 8 * scale + 4],
        fill=PAPER,
    )


def paint_whales(draw, t):
    """Prompt 3: whales swim through the clouds, drifting slowly."""
    appear = phase(t, 9.8, 1.4)
    if appear <= 0:
        return
    for i, (base_x, base_y, scale, flip, color) in enumerate((
        (250, 470, 0.92, 1, TEAL),
        (470, 585, 0.62, -1, blend(TEAL, PURPLE, 0.45)),
        (315, 660, 0.5, 1, blend(TEAL, PAPER, 0.25)),
    )):
        drift = math.sin(t * 0.55 + i * 2.1) * 16
        bob = math.cos(t * 0.8 + i * 1.4) * 7
        paint_whale(draw, base_x + drift, base_y + bob, scale * appear, flip, color)
    # Cloud puffs under the whales.
    for i in range(7):
        cx = 130 + i * 78 + math.sin(t * 0.4 + i) * 8
        cy = 700 + (i % 3) * 26
        r = 30 + (i % 4) * 7
        cloud = blend(SKY_LOW, PAPER, 0.55 * appear)
        draw.ellipse([cx - r, cy - r * 0.55, cx + r, cy + r * 0.55], fill=cloud)


def paint_river(draw, t):
    """Prompt 4: a river of gold winds down the hills to the frame."""
    flow = phase(t, 13.0, 1.6)
    if flow <= 0:
        return
    points = []
    steps = 60
    for i in range(int(steps * flow) + 1):
        frac = i / steps
        y = lerp(812, CY1, frac)
        x = 360 + 120 * math.sin(frac * 5.2) * (0.35 + frac)
        width = lerp(7, 46, frac)
        points.append((x, y, width))
    for x, y, width in points:
        draw.ellipse([x - width, y - 9, x + width, y + 9], fill=GOLD)
    for x, y, width in points[::4]:
        sparkle = 0.5 + 0.5 * math.sin(t * 5 + x * 0.05)
        dot = blend(GOLD, (255, 250, 220), sparkle)
        draw.ellipse([x - 5, y - 3, x + 5, y + 3], fill=dot)


PROMPTS = [
    (2.6, "a purple moon"),
    (5.8, "a tiny lighthouse"),
    (9.0, "whales swimming through clouds"),
    (12.2, "a river of gold"),
]


def draw_chip(draw, text, y, appear, active):
    """A prompt chip sliding in under the canvas."""
    if appear <= 0:
        return
    fnt = font(30, bold=False)
    label = '> "' + text + '"'
    box = draw.textbbox((0, 0), label, font=fnt)
    width = box[2] - box[0] + 52
    x0 = (WIDTH - width) / 2
    slide = lerp(46, 0, appear)
    fill = INK if active else blend(PAPER, INK, 0.16)
    text_fill = PAPER if active else INK
    rounded(draw, [x0, y + slide, x0 + width, y + slide + 58], 29, fill=fill)
    draw.text((x0 + 26, y + slide + 12), label, font=fnt, fill=text_fill)


def draw_headline(draw, t):
    """Hook line at the top, then the invitation at the end."""
    intro = phase(t, 0.15, 0.7)
    if intro > 0 and t < 15.2:
        centered(draw, "One painting.", 92, font(62), INK)
        centered(draw, "Everyone paints it.", 168, font(62), PURPLE)
    outro = phase(t, 15.4, 0.8)
    if outro > 0:
        centered(draw, "Your prompt", 92, font(62), INK)
        centered(draw, "could be next.", 168, font(62), CORAL)


def draw_footer(draw, t):
    """Prompt chips during the painting; rules + address at the end."""
    if t < 15.2:
        shown = [(start, text) for start, text in PROMPTS if t >= start]
        for index, (start, text) in enumerate(shown[-2:]):
            appear = phase(t, start, 0.55)
            draw_chip(draw, text, 992 + index * 78, appear, index == len(shown[-2:]) - 1)
        if t < 2.6:
            centered(draw, "Watch what one prompt does...", 1018, font(34, bold=False), INK)
        return
    appear = phase(t, 15.6, 0.8)
    if appear <= 0:
        return
    pulse = 0.5 + 0.5 * math.sin(t * 4.2)
    slot_fill = blend(PAPER, GOLD, 0.25 + 0.45 * pulse)
    rounded(draw, [110, 978, 610, 1046], 34, fill=slot_fill, outline=INK, width=3)
    centered(draw, '> "your idea here"', 994, font(34, bold=False), INK)
    centered(draw, "One prompt a day. Every stage saved.", 1082, font(33, bold=False), INK)
    centered(draw, "1prompt.art", 1146, font(58), PURPLE)


def render_frame(index):
    t = index / FPS
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    # Golden frame with a soft inner mat.
    rounded(draw, [46, 276, 674, 964], 18, fill=GOLD)
    rounded(draw, [58, 288, 662, 952], 12, fill=blend(PAPER, GOLD, 0.35))
    draw.rectangle([CX0, CY0, CX1, CY1], fill=blend(SKY_TOP, PAPER, 0.25))
    paint_sky(draw, t)
    paint_moon(draw, t)
    paint_whales(draw, t)
    paint_lighthouse(draw, t)
    paint_river(draw, t)
    # Frame edge over any paint that spilled.
    draw.rectangle([CX0, CY0, CX1, CY1], outline=INK, width=4)
    draw_headline(draw, t)
    draw_footer(draw, t)
    return image


def write_audio(path):
    """A gentle synthesized pad: slow chords, no samples, no network."""
    import struct
    import wave

    rate = 44100
    chords = [
        (261.63, 329.63, 392.00),   # C major
        (220.00, 261.63, 329.63),   # A minor
        (174.61, 220.00, 261.63),   # F major
        (196.00, 246.94, 293.66),   # G major
    ]
    frames = []
    total = rate * SECONDS
    for n in range(total):
        t = n / rate
        chord = chords[int(t // 4.75) % len(chords)]
        fade = min(1.0, t / 0.8, (SECONDS - t) / 1.2)
        sample = 0.0
        for k, freq in enumerate(chord):
            sample += math.sin(2 * math.pi * freq * t + k) * 0.16
            sample += math.sin(2 * math.pi * freq * 2 * t) * 0.04
        # A soft pluck each time a prompt lands.
        for start, _text in PROMPTS:
            dt = t - start
            if 0 <= dt < 0.9:
                sample += math.sin(2 * math.pi * 880 * dt) * 0.12 * math.exp(-dt * 5)
        value = int(max(-1.0, min(1.0, sample * fade)) * 32767)
        frames.append(struct.pack("<h", value))
    with wave.open(path, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"".join(frames))


def main():
    audio_path = "soundtrack.wav"
    write_audio(audio_path)
    command = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", "%dx%d" % (WIDTH, HEIGHT), "-r", str(FPS), "-i", "-",
        "-i", audio_path,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        "-movflags", "+faststart",
        "video.mp4",
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        for index in range(FRAMES):
            process.stdin.write(render_frame(index).tobytes())
    finally:
        process.stdin.close()
    if process.wait() != 0:
        sys.exit("ffmpeg failed")
    print("wrote video.mp4", FRAMES, "frames")


if __name__ == "__main__":
    main()
