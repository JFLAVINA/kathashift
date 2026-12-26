"""Build a narrated vertical film from a scene-by-scene story JSON."""
import argparse
from array import array
import asyncio
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import wave

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from foley import make_foley

ROOT = Path(__file__).resolve().parents[1]
FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS, SR = 720, 1280, 24, 24000
SETTINGS = {"coast", "street", "forest", "room", "space"}


def ff(*args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def font(size, bold=False):
    names = (["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if bold else
             ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/System/Library/Fonts/Supplemental/Arial.ttf"])
    for name in names:
        if Path(name).is_file():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default(size=size)


def read_story(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not data.get("title") or not isinstance(data.get("scenes"), list) or not data["scenes"]:
        raise ValueError("Story requires a title and at least one scene.")
    for scene in data["scenes"]:
        if not scene.get("narration", "").strip() or scene.get("setting") not in SETTINGS:
            raise ValueError("Each scene needs narration and a valid setting.")
    return data


async def speak(text, story, dest):
    words = []
    service = edge_tts.Communicate(text, story.get("voice", "en-GB-RyanNeural"),
                                  rate=story.get("rate", "-4%"),
                                  pitch=story.get("pitch", "-2Hz"), boundary="WordBoundary")
    with dest.open("wb") as audio:
        async for part in service.stream():
            if part["type"] == "audio":
                audio.write(part["data"])
            elif part["type"] == "WordBoundary":
                words.append({"text": part["text"], "start": part["offset"] / 10_000_000,
                              "end": (part["offset"] + part["duration"]) / 10_000_000})
    if not words or not dest.stat().st_size:
        raise RuntimeError("The speech service returned no audio or word timings.")
    return words


def make_voice(story, out):
    folder = out / "audio"
    folder.mkdir()
    frames = bytearray(b"\0\0" * int(.35 * SR))
    scenes = []
    for i, scene in enumerate(story["scenes"]):
        mp3, wav = folder / f"line-{i:02}.mp3", folder / f"line-{i:02}.wav"
        words = asyncio.run(speak(scene["narration"], story, mp3))
        ff("-i", mp3, "-ac", 1, "-ar", SR, "-c:a", "pcm_s16le", wav)
        with wave.open(str(wav), "rb") as f:
            samples = f.readframes(f.getnframes())
        start = len(frames) / (2 * SR)
        frames.extend(samples)
        frames.extend(b"\0\0" * int(.42 * SR))
        end = len(frames) / (2 * SR)
        for word in words:
            word["start"] += start
            word["end"] += start
        scenes.append({**scene, "start": start, "end": end, "words": words})
    with wave.open(str(folder / "voice.wav"), "wb") as f:
        f.setparams((1, 2, SR, 0, "NONE", "not compressed"))
        f.writeframes(frames)
    return scenes, len(frames) / (2 * SR)


def music(path, duration):
    """Original quiet synthesized pads and sparse plucked notes."""
    rng = random.Random(42)
    chords = [(146.83, 174.61, 220), (130.81, 164.81, 196),
              (110, 146.83, 174.61), (130.81, 164.81, 220)]
    notes = [rng.choice((0, 1, 2)) for _ in range(math.ceil(duration * 2))]
    pcm = array("h")
    for n in range(int(duration * SR)):
        t = n / SR
        chord = chords[int(t / 4) % len(chords)]
        local = t % 4
        envelope = min(1, local / .6, (4 - local) / .6, t / 1.2, (duration - t) / 1.5)
        pad = sum(math.sin(2 * math.pi * f * t) + .24 * math.sin(2 * math.pi * f * 2 * t)
                  for f in chord) / 3
        beat = int(t * 2)
        dt = t - beat / 2
        f = chord[notes[beat % len(notes)]] * 2
        pluck = math.sin(2 * math.pi * f * dt) * math.exp(-dt * 8) * min(1, dt * 90)
        pcm.append(int(2200 * max(0, envelope) * (pad * .65 + pluck * .28)))
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, SR, 0, "NONE", "not compressed"))
        f.writeframes(pcm.tobytes())


def captions(scenes):
    groups = []
    for scene in scenes:
        words = scene["words"]
        for i in range(0, len(words), 5):
            group = words[i:i + 5]
            groups.append({"start": group[0]["start"], "end": group[-1]["end"] + .12,
                           "words": group, "text": " ".join(w["text"] for w in group)})
    return groups


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def guide(draw, t, speaking, gesture, x, y, h):
    # Coordinates are local to the feet. Limb joints follow the speaking beat.
    scale = h / 200
    def p(a, b): return (x + a * scale, y + b * scale)
    def stroke(points, color, width):
        pts = [p(*v) for v in points]
        draw.line(pts, fill="#24383d", width=round((width + 3) * scale), joint="curve")
        draw.line(pts, fill=color, width=round(width * scale), joint="curve")
    draw.ellipse((x - 31 * scale, y - 4, x + 31 * scale, y + 6), fill=(12, 24, 28, 145))
    for side in (-1, 1):
        foot = side * 12
        stroke([(side * 7, -91), (side * 10 + 2, -46), (foot, -3)], "#6e8586", 5)
        stroke([(foot - 3, -2), (foot + 6, -2)], "#7e9794", 5)
    draw.polygon([p(-16, -140), p(13, -140), p(18, -91), p(-18, -91)],
                 fill="#4e7885", outline="#24383d", width=3)
    wave = math.sin(t * 2.4)
    open_hand = .5 + .4 * wave if gesture == "explain" else 0
    stroke([(-12, -135), (-24 - 5 * open_hand, -116),
            (-25 - 14 * open_hand, -99 - 19 * open_hand)], "#d4c5a8", 4.5)
    point = (.35 + .6 * (wave + 1) / 2) if gesture == "point" else .35 + .18 * wave
    hand = (26 + 22 * point, -105 - 46 * point)
    stroke([(10, -134), (21 + 7 * point, -119 - 13 * point), hand], "#d4c5a8", 4.5)
    draw.polygon([p(-11, -143), p(-40, -140), p(-51, -135 + math.sin(t * 3) * 2),
                  p(-38, -147), p(-8, -149)], fill="#c69b52")
    cx, cy = p(0, -164)
    r = 22 * scale
    draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill="#e1d2af", outline="#24383d", width=3)
    blink = (t + .7) % 4.3 > 4.12
    for ex in (-6, 7):
        a, b = p(ex + 2, -168)
        draw.ellipse((a-3, b-(1 if blink else 5), a+3, b+(1 if blink else 5)), fill="#24383d")
        aa, bb = p(ex, -176)
        draw.line((aa-4, bb+1, aa+4, bb-1), fill="#756953", width=2)
    mx, my = p(2, -154)
    if speaking:
        r = 2 + 3 * abs(math.sin(t * 15))
        draw.ellipse((mx-5, my-r, mx+5, my+r), fill="#704b41")
    else:
        draw.arc((mx-7, my-4, mx+7, my+4), 0, 180, fill="#704b41", width=2)


@lru_cache(maxsize=1)
def mist_layer():
    layer = Image.new("RGBA", (W + 160, H))
    d = ImageDraw.Draw(layer)
    for y in range(250, 600):
        alpha = round(40 * math.sin(math.pi * (y - 250) / 350) ** 2)
        d.line((0, y, W + 160, y), fill=(220, 231, 226, alpha))
    return layer.filter(ImageFilter.GaussianBlur(16))


def frame(plate, t, u, scene, groups, title, fonts, index):
    # Smooth, shot-specific camera travel with a little overscan.
    w, h = plate.size
    base = max(W / w, H / h) * (1.035 + .045 * (u * u * (3 - 2 * u)))
    if scene.get("framing") == "harbor":
        base *= 1.3
    cw, ch = W / base, H / base
    direction = 1 if index % 2 == 0 else -1
    x = (w - cw) * (.5 + direction * (.5 * u - .25))
    y = (h - ch) * (.48 + .08 * u)
    if scene.get("framing") == "harbor":
        y = (h - ch) * (.25 + .04 * u)
    image = plate.crop((x, y, x + cw, y + ch)).resize((W, H), Image.Resampling.BICUBIC).convert("RGBA")
    if Path(scene.get("plate", "")).name.lower() == "ship.jpg":
        # Gentle water and hull displacement, with the horizon held nearly still.
        mesh = []
        for top in range(0, H, 32):
            bottom = min(H, top + 32)
            def shift(yy):
                v = yy / H
                return 3 * math.sin(t * 1.6) * math.exp(-((v - .32) / .19) ** 4)
            a, b = shift(top), shift(bottom)
            mesh.append(((0, top, W, bottom), (0, top+a, 0, bottom+b, W, bottom+b, W, top+a)))
        image = image.transform((W, H), Image.Transform.MESH, mesh, Image.Resampling.BICUBIC)
    overlay = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(overlay)
    # Optional illustrated layers are drawn before the presenter and captions.
    effect = scene.get("effect")
    if effect == "mist":
        layer = mist_layer().crop((int(80 + 65 * math.sin(t * .35)), 0,
                                   int(80 + 65 * math.sin(t * .35)) + W, H))
        image = Image.alpha_composite(image, layer)
    if effect == "route":
        points = [(320, 775), (390, 735), (445, 790), (515, 753), (605, 820)]
        progress = min(4, max(0, u * 4))
        for j in range(4):
            amount = min(1, max(0, progress - j))
            if amount:
                a, b = points[j], points[j + 1]
                end = (a[0] + (b[0] - a[0]) * amount, a[1] + (b[1] - a[1]) * amount)
                d.line([a, end], fill=(102, 48, 28, 225), width=5)
                d.ellipse((end[0]-5, end[1]-5, end[0]+5, end[1]+5), fill="#8b4328")
    elif effect == "birds":
        for j in range(3):
            bx = (65 + j * 105 + t * (7 + j * 2)) % (W + 80) - 40
            by = 185 + j * 24 + 6 * math.sin(t * 1.4 + j)
            wing = 5 + 4 * math.sin(t * 5 + j)
            d.line([(bx-13, by-wing), (bx-6, by-2), (bx, by+2),
                    (bx+6, by-2), (bx+13, by-wing)], fill=(39, 50, 54, 200), width=2)
    elif effect == "lanterns":
        for j, (lx, ly) in enumerate(((390, 690), (440, 720), (493, 758), (555, 800))):
            glow = round(90 + 22 * math.sin(t * 3 + j))
            d.ellipse((lx-14, ly-14, lx+14, ly+14), fill=(255, 174, 61, glow))
            d.rounded_rectangle((lx-5, ly-7, lx+5, ly+7), radius=3,
                                fill=(255, 219, 121, 240), outline=(116, 71, 35, 235), width=2)
    label = title.upper()
    while len(label) > 1 and d.textlength(label, font=fonts[0]) > 610:
        label = label[:-2].rstrip() + "…" if not label.endswith("…") else label[:-2].rstrip() + "…"
    label_width = min(660, int(d.textlength(label, font=fonts[0])) + 36)
    d.rounded_rectangle((30, 36, 30 + label_width, 86), radius=22, fill=(15, 34, 39, 225))
    d.text((48, 46), label, font=fonts[0], fill="#f3d49a")
    speaking = any(w["start"] <= t < w["end"] for w in scene["words"])
    plate_name = Path(scene.get("plate", "")).name.lower()
    studio = plate_name in ("ship.jpg", "desk.jpg") or scene.get("presenter") == "panel" or scene.get("framing") == "harbor"
    if studio:
        d.rounded_rectangle((28, 635, 282, 1025), radius=22, fill=(207, 164, 94, 235))
        d.rounded_rectangle((31, 638, 279, 1022), radius=20, fill=(26, 53, 57, 245))
        guide(d, t, speaking, scene.get("gesture", "point"), 151 + 2 * math.sin(t), 1003, 330)
    else:
        guide(d, t, speaking, scene.get("gesture", "point"), 325 + 3 * math.sin(t), 1005, 360)
    cap = next((g for g in groups if g["start"] <= t < g["end"]), None)
    if cap:
        f = fonts[1]
        words = cap["words"]
        widths = [d.textlength(w["text"] + " ", font=f) for w in words]
        lines, line, width = [], [], 0
        for word, size in zip(words, widths):
            if line and width + size > 610:
                lines.append(line); line, width = [], 0
            line.append((word, size)); width += size
        if line: lines.append(line)
        top = 1060
        d.rounded_rectangle((28, top, 690, top + len(lines) * 49 + 28), radius=18, fill=(13, 30, 35, 235))
        for j, row in enumerate(lines):
            total = sum(v for _, v in row) - d.textlength(" ", font=f)
            xx = (W - total) / 2
            for word, size in row:
                color = "#ffd073" if word["start"] <= t <= word["end"] else "#fff2da"
                d.text((xx, top + 10 + j * 49), word["text"], font=f, fill=color)
                xx += size
    return Image.alpha_composite(image, overlay).convert("RGB")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--story", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--preview", action="store_true")
    p.add_argument("--save-blend", action="store_true")
    args = p.parse_args()
    story = read_story(args.story)
    out = args.output.resolve()
    if out.exists() and any(out.iterdir()):
        raise SystemExit("Output folder must be empty. Choose a new project folder.")
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.story, out / "story.json")
    config = json.loads((ROOT / ".runtime/config.json").read_text(encoding="utf-8"))
    scenes, duration = make_voice(story, out)
    groups = captions(scenes)
    (out / "timeline.json").write_text(json.dumps(scenes, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "captions.srt").write_text("\n\n".join(
        f"{i+1}\n{stamp(g['start'])} --> {stamp(g['end'])}\n{g['text']}" for i, g in enumerate(groups)) + "\n",
        encoding="utf-8")
    plates = []
    for i, scene in enumerate(scenes):
        if scene.get("plate"):
            path = Path(scene["plate"])
            if not path.is_absolute():
                path = ROOT / "assets/plates" / path
        else:
            path = out / f"set-{i:02}.png"
            command = [config["blender"], "-b", "--python-exit-code", "1", "-P",
                       str(ROOT / "scripts/blender_set.py"), "--", "--setting", scene["setting"],
                       "--seed", str(i + 1), "--output", str(path)]
            if args.save_blend: command.append("--save-blend")
            subprocess.run(command, check=True)
        with Image.open(path) as im:
            plates.append(ImageOps.exif_transpose(im).convert("RGB"))
    fonts = (font(19, True), font(34, True))
    def at(t):
        index = next((i for i, s in enumerate(scenes) if t < s["end"]), len(scenes) - 1)
        scene = scenes[index]
        u = min(1, max(0, (t - scene["start"]) / (scene["end"] - scene["start"])))
        return frame(plates[index], t, u, scene, groups, story["title"], fonts, index)
    if args.preview:
        for i, scene in enumerate(scenes):
            at((scene["start"] + scene["end"]) / 2).save(out / f"preview-{i:02}.png")
        print("Preview frames ready:", out)
        return
    silent = out / "picture.mp4"
    command = [FF, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
               "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "-", "-vf",
               "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "fast", "-crf", "20",
               "-pix_fmt", "yuv420p", str(silent)]
    with (out / "encode.log").open("wb") as log:
        proc = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
        try:
            for f in range(math.ceil(duration * FPS)):
                proc.stdin.write(at(f / FPS).tobytes())
        finally:
            proc.stdin.close()
            code = proc.wait()
        if code: raise RuntimeError("Video encoding failed; see encode.log")
    audio = out / "audio"
    if story.get("foley"):
        make_foley(audio / "foley.wav", scenes, duration, story["foley"])
    if story.get("foley"):
        inputs = ["-i", silent, "-i", audio / "voice.wav"]
        filters = ["[1:a]highpass=f=75,acompressor,loudnorm=I=-17:TP=-2:LRA=10[v]"]
        labels = ["[v]"]
        if story.get("music", True):
            music(audio / "score.wav", duration)
            inputs += ["-i", audio / "score.wav"]
            filters.append("[2:a]volume=0.35[m]")
            labels.append("[m]")
        idx = 2 + int(story.get("music", True))
        inputs += ["-i", audio / "foley.wav"]
        labels.append("[fx]")
        filters.append(f"[{idx}:a]anull[fx]")
        filters.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,alimiter=limit=0.85:level=0:latency=1[a]")
        ff(*inputs, "-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[a]",
           "-c:v", "copy", "-c:a", "aac", "-ar", 48000, "-b:a", "192k", "-t", duration,
           "-movflags", "+faststart", out / "final.mp4")
    elif story.get("music", True):
        music(audio / "score.wav", duration)
        ff("-i", silent, "-i", audio / "voice.wav", "-i", audio / "score.wav",
           "-filter_complex", "[1:a]highpass=f=75,acompressor,loudnorm=I=-17:TP=-2:LRA=10[v];"
           "[2:a]volume=0.35[m];[v][m]amix=inputs=2:normalize=0,alimiter=limit=0.85:level=0:latency=1[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "192k",
           "-t", duration, "-movflags", "+faststart", out / "final.mp4")
    else:
        ff("-i", silent, "-i", audio / "voice.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
           "-c:a", "aac", "-ar", "48000", "-t", duration, "-movflags", "+faststart", out / "final.mp4")
    print("Finished:", out / "final.mp4")


if __name__ == "__main__":
    main()
