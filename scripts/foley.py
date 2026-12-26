"""Synthesize original, scene-timed sound effects without external recordings."""
import math
import random
import struct
import wave
from array import array


def make_foley(path, scenes, duration, events, sr=24000):
    rng = random.Random(81)
    samples = array("f", [0.0]) * (round(duration * sr) * 2)
    for event in events:
        scene_index = int(event["scene"])
        if not 0 <= scene_index < len(scenes):
            raise ValueError("Foley scene index is out of range")
        start = scenes[scene_index]["start"] + float(event.get("offset", 0))
        kind = event["kind"]
        if kind not in {"footstep", "knock", "handle", "cloth", "rain", "impact"}:
            raise ValueError(f"Unknown foley kind: {kind}")
        length = {"footstep": .24, "knock": .22, "handle": .32,
                  "cloth": .35, "rain": float(event.get("duration", 1)), "impact": .4}[kind]
        if length <= 0:
            raise ValueError("Foley duration must be positive")
        gain = max(0, min(1, float(event.get("gain", .12))))
        pan = max(-1, min(1, float(event.get("pan", 0))))
        low = 0.0
        for j in range(max(1, round(length * sr))):
            t = j / sr
            i = round(start * sr) + j
            if not 0 <= i < len(samples) // 2:
                continue
            noise = rng.uniform(-1, 1)
            low = .92 * low + .08 * noise
            if kind == "rain":
                value = (noise - low) * min(1, t / .08, max(0, length - t) / .08)
            elif kind == "cloth":
                value = (noise - low) * math.sin(math.pi * t / length) ** 2
            elif kind == "handle":
                value = (.55 * noise + .45 * math.sin(2 * math.pi * (420 * t - 180 * t * t))) * math.exp(-9*t)
            else:
                freq = {"footstep": 78, "knock": 150, "impact": 58}[kind]
                value = (math.sin(2 * math.pi * (freq*t - 35*t*t)) + .5 * noise) * math.exp(-24*t)
            samples[2*i] += value * gain * (1 - .6 * pan)
            samples[2*i+1] += value * gain * (1 + .6 * pan)
    pcm = array("h", (int(max(-1, min(1, v))*32767) for v in samples))
    import sys
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, sr, 0, "NONE", "not compressed"))
        f.writeframes(pcm.tobytes())
