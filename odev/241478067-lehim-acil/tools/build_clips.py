"""Özgün klipleri üretir: catalog.json metni -> TTS ses + Pillow kare -> ffmpeg mp4.

Gerekenler (yalnızca klipleri yeniden üretmek için): pip install edge-tts pillow, PATH'te ffmpeg.
"""

import json
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WEB = Path(__file__).resolve().parent.parent / "web"
W, H = 960, 540
BG, INK, MUTED = (18, 22, 24), (240, 236, 224), (160, 168, 164)
COLORS = {"joint": (255, 184, 76), "tool": (94, 196, 255), "rework": (196, 150, 255),
          "safety": (255, 107, 94), "component": (112, 220, 150), "fallback": (170, 170, 170), "loop": (255, 184, 76)}
SILVER, COPPER, BOARD = (196, 204, 210), (200, 128, 70), (26, 92, 66)


def font(size: int, bold: bool = False):
    for name in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise SystemExit("Uygun TrueType yazı tipi bulunamadı.")


def iron(d, x, y, accent):
    d.line([(x + 150, y - 150), (x + 62, y - 62)], fill=accent, width=34)
    d.line([(x + 62, y - 62), (x + 22, y - 22)], fill=SILVER, width=16)
    d.polygon([(x + 28, y - 34), (x, y), (x + 34, y - 28)], fill=SILVER)


def pad(d, x, y, solder=True):
    d.ellipse([x - 52, y - 14, x + 52, y + 18], fill=COPPER)
    d.line([(x, y - 110), (x, y + 6)], fill=SILVER, width=9)
    if solder:
        d.polygon([(x - 42, y), (x - 8, y - 54), (x + 8, y - 54), (x + 42, y)], fill=SILVER)


def art(d, clip_id, accent):
    """Her klibe ait basit teknik çizim (x: 600-920, y: 140-370)."""
    d.rounded_rectangle([600, 140, 920, 370], 18, fill=BOARD)
    cx, cy = 760, 310
    if clip_id == "JOINT_01":
        pad(d, cx, cy, False)
        for dx, dy, r in ((-22, -10, 20), (6, -22, 24), (24, -6, 17), (-4, -44, 15)):
            d.ellipse([cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r], fill=(122, 126, 128), outline=(80, 82, 84))
    elif clip_id == "JOINT_02":
        pad(d, cx - 65, cy); pad(d, cx + 65, cy)
        d.line([(cx - 52, cy - 24), (cx + 52, cy - 24)], fill=accent, width=20)
    elif clip_id == "TOOL_01":
        iron(d, 680, 330, accent); d.polygon([(708, 296), (680, 330), (714, 302), (742, 268), (726, 258)], fill=(40, 34, 28))
    elif clip_id == "TOOL_02":
        d.text((640, 200), "320 / 350 °C", font=font(40, True), fill=INK); iron(d, 690, 350, accent)
    elif clip_id == "TOOL_03":
        pad(d, cx - 30, cy, False); d.rounded_rectangle([800, 180, 860, 300], 10, fill=accent)
        d.polygon([(815, 300), (845, 300), (832, 335)], fill=INK)
        for x, y in ((740, 285), (770, 300), (722, 302)):
            d.ellipse([x, y, x + 12, y + 12], fill=(240, 200, 90))
    elif clip_id == "REWORK_01":
        pad(d, cx, cy)
        for i in range(8):
            d.line([(620 + i * 16, 238), (640 + i * 16, 262)], fill=COPPER, width=7)
        iron(d, 765, 245, accent)
    elif clip_id == "REWORK_02":
        d.ellipse([cx - 60, cy - 10, cx + 60, cy + 30], outline=(90, 60, 40), width=6)
        d.polygon([(cx - 50, cy - 70), (cx + 62, cy - 120), (cx + 70, cy - 98), (cx - 40, cy - 48)], fill=COPPER)
    elif clip_id == "REWORK_03":
        for x in (690, 830):
            d.rectangle([x - 34, 305, x + 34, 330], fill=COPPER)
        d.polygon([(668, 305), (705, 305), (790, 190), (755, 175)], fill=(40, 40, 44), outline=SILVER)
    elif clip_id == "SAFE_01":
        d.polygon([(760, 165), (865, 340), (655, 340)], outline=accent, width=12)
        d.text((747, 215), "!", font=font(90, True), fill=accent)
    elif clip_id == "SAFE_02":
        iron(d, 640, 355, accent)
        for off in (0, 55, 110):
            d.line([(660 + off, 300), (690 + off, 265), (660 + off, 225), (690 + off, 185)], fill=MUTED, width=8)
    elif clip_id == "SAFE_03":
        d.ellipse([680, 175, 840, 335], outline=SILVER, width=22); d.text((727, 227), "Pb", font=font(50, True), fill=accent)
    elif clip_id == "CARE_01":
        d.polygon([(780, 160), (700, 270), (755, 270), (720, 355), (830, 230), (770, 230), (815, 160)], fill=accent)
    elif clip_id == "CARE_02":
        d.rounded_rectangle([690, 165, 830, 345], 14, fill=(230, 180, 40))
        d.rectangle([708, 185, 812, 235], fill=BG); d.text((722, 192), "0.00", font=font(34, True), fill=accent)
        d.ellipse([735, 255, 785, 305], fill=BG)
    elif clip_id == "CARE_03":
        d.pieslice([710, 175, 810, 275], 180, 360, fill=accent); d.rectangle([710, 225, 810, 280], fill=accent)
        d.line([(735, 280), (735, 345)], fill=SILVER, width=8); d.line([(785, 280), (785, 320)], fill=SILVER, width=8)
        d.text((640, 190), "+", font=font(54, True), fill=INK); d.text((850, 190), "−", font=font(54, True), fill=INK)
    elif clip_id == "LOOP":
        iron(d, 690, 345, accent); d.text((785, 235), "?", font=font(90, True), fill=INK)
    else:
        d.text((732, 190), "?", font=font(120, True), fill=INK)


def frame(path, clip_id, category, title, text):
    accent = COLORS[category]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=accent)
    d.text((48, 40), "LEHİM ACİL SERVİSİ", font=font(22, True), fill=accent)
    d.text((48, 72), f"{clip_id} · {category}", font=font(18), fill=MUTED)
    y = 130
    for line in textwrap.wrap(title, 22):
        d.text((48, y), line, font=font(40, True), fill=INK); y += 50
    y += 14
    for line in textwrap.wrap(text, 50)[:8]:
        d.text((48, y), line, font=font(20), fill=MUTED); y += 28
    art(d, clip_id, accent)
    img.save(path)
    return accent


def run(*cmd):
    subprocess.run(cmd, check=True)


def render(tmp, clip_id, category, title, text, voice, rate, out):
    png, mp3 = tmp / f"{clip_id}.png", tmp / f"{clip_id}.mp3"
    accent = frame(png, clip_id, category, title, text)
    run(sys.executable, "-m", "edge_tts", "--voice", voice, f"--rate={rate}", "--text", text, "--write-media", str(mp3))
    wave = "0x%02x%02x%02x" % accent
    graph = (f"[1:a]apad=pad_dur=0.6,asplit[a][w];[w]showwaves=s=864x80:mode=cline:rate=15:colors={wave},"
             "colorkey=black:0.1:0.1[sw];[0:v][sw]overlay=48:430:shortest=1,format=yuv420p[v]")
    run("ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "15", "-i", str(png), "-i", str(mp3),
        "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "30",
        "-c:a", "aac", "-b:a", "64k", "-shortest", "-movflags", "+faststart", str(out))
    print(out.name, out.stat().st_size // 1024, "KB")


def main():
    data = json.loads((WEB / "catalog.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        for c in data["clips"]:
            render(tmp, c["clip_id"], c["category"], c["title"], c["transcript"], "tr-TR-AhmetNeural", "+0%",
                   WEB / c["video"])
        render(tmp, "LOOP", "loop", "Triyaj sürüyor…", data["loop"]["transcript"], "tr-TR-EmelNeural", "-5%",
               WEB / data["loop"]["video"])


if __name__ == "__main__":
    main()
