"""Assemble original clips with local narration, labelled replays and visual cues."""

import argparse, hashlib, json, subprocess as sp, sys, wave
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from prepare import ff, probe, save

FPS = 25
RATE = 48000
DEFAULT_VOICES = {"ru": "Milena", "en": "Samantha"}
COBALT = "#1534c3"
PAPER = "#f7f7f5"
FONT = Path(__file__).resolve().parents[1] / "fonts" / "MartianGrotesk-VF.ttf"


def tag(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]


def load(script):
    def local(item):
        src = (script.parent / item).resolve()
        if not src.is_file():
            raise FileNotFoundError(src)
        return str(src)

    doc = json.loads(script.read_text(encoding="utf-8-sig"))
    language = doc.setdefault("language", "ru")
    if language not in DEFAULT_VOICES:
        raise ValueError("Plan language must be 'ru' or 'en'")
    doc.setdefault("voice", DEFAULT_VOICES[language])
    for k, item in doc["sources"].items():
        doc["sources"][k] = local(item)
    for line in doc.get("narration", []):
        if "audio" in line:
            line["audio"] = local(line["audio"])
    for style in ("regular", "bold"):
        if style in doc:
            doc[style] = local(doc[style])
    return doc


def duration(scene):
    if "freeze" in scene:
        value = scene["freeze"]
    else:
        value = (scene["end"] - scene["start"]) / scene.get("speed", 1)
    if value <= 0 or scene["start"] < 0:
        raise ValueError(scene)
    if round(FPS * value) < 1:
        raise ValueError("Shot shorter than one frame")
    return round(FPS * value) / FPS


@lru_cache(maxsize=64)
def caption_font(path, bold, size):
    if path:
        return ImageFont.truetype(path, size)
    if FONT.is_file():
        face = ImageFont.truetype(str(FONT), size)
        face.set_variation_by_axes([550 if bold else 440, 94])
        return face
    candidates = [
        "/Library/Fonts/SF-Pro-Display-" + ("Bold" if bold else "Medium") + ".otf",
        "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if bold else "") + ".ttf",
        "arialbd.ttf" if bold else "arial.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf",
        "NotoSans-Bold.ttf" if bold else "NotoSans-Regular.ttf",
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise ValueError("Set bold and regular to local fonts that support the caption language")


def scene_badge(scene, language):
    if "freeze" in scene:
        return "FREEZE FRAME" if language == "en" else "СТОП-КАДР"
    if scene.get("speed", 1) != 1:
        speed = str(scene["speed"])
        if language == "en":
            return "REPLAY   × " + speed
        return "ПОВТОР   × " + speed.replace(".", ",")
    return scene.get("badge", "")


def make_graphic(scene, doc, path):
    W, H = doc["size"]
    portrait = H > W
    ratio = min(W, H) / 720
    pad = round(47 * ratio)

    def font(n, bold=True):
        return caption_font(doc.get("bold" if bold else "regular"), bold, max(1, round(n * ratio)))

    im = Image.new("RGBA", (W, H))
    badge = scene_badge(scene, doc["language"])
    if scene.get("title") or scene.get("kicker"):
        big = scene.get("hero")
        n = scene.get("fontSize", (76 if portrait else 78) if big else (45 if portrait else 48))
        title = scene.get("title", "")
        lines = title.splitlines()
        bold = not scene.get("light")
        while n >= 22 and max([font(n, bold).getlength(s) for s in lines] or [0]) > W - 2 * pad:
            n -= 1
        if n < 22:
            raise ValueError(title)
        lh = round(n * 1.1 * ratio)
        above = scene.get("above")
        kicker = scene.get("kicker", "")
        header = round((70 if big or kicker else 0) * ratio)
        edge = round((94 if portrait else 51) * ratio)
        if above and badge:
            edge = max(edge, round(114 * ratio))
        height = edge + header + lh * len(lines)
        if height > H - pad:
            raise ValueError("Too many lines for this shot")
        ytop = edge if above else H - height
        top = ytop + header
        d = ImageDraw.Draw(im)
        if big:
            # Solid chapter band. Keep the subject outside it when choosing the shot.
            depth = height + pad
            d.rectangle((0, 0 if above else H - depth, W, depth if above else H), fill=COBALT)
            if not kicker:
                kicker = "Body language" if doc["language"] == "en" else "Язык тела"
        else:
            depth = min(H, height + round(155 * ratio))
            grad = Image.new("RGBA", (1, depth))
            grad.putdata([(8, 12, 22, round(235 * (1 - (1 - i / depth) ** 2))) for i in range(depth)])
            overlay = grad.resize((W, depth))
            if above:
                overlay = overlay.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            im.alpha_composite(overlay, (0, 0 if above else H - depth))
        if kicker:
            nlab = 23 if portrait else 21
            while nlab >= 15 and font(nlab, False).getlength(kicker) > W - 2 * pad:
                nlab -= 1
            if nlab < 15:
                raise ValueError(kicker)
            d.text((pad, ytop + 13 * ratio), kicker, font=font(nlab, False), anchor="lm", fill=PAPER)
            y = ytop + 43 * ratio
            d.line((pad, y, W - pad, y), PAPER, width=max(1, round(1.5 * ratio)))
        for i, s in enumerate(lines):
            d.text(
                (pad, top + i * lh),
                s,
                font=font(n, bold),
                fill=PAPER,
                anchor="lt",
            )
    d = ImageDraw.Draw(im)
    if badge:
        ft = font(21)
        w = ft.getlength(badge)
        if w + 35 * ratio > W - 2 * pad:
            raise ValueError(badge)
        inverse = scene.get("hero") and scene.get("above")
        d.rectangle(
            (pad, pad, pad + w + 35 * ratio, pad + 43 * ratio),
            fill=PAPER if inverse else COBALT,
        )
        d.text((pad + 17 * ratio, pad + 21 * ratio), badge, font=ft, anchor="lm",
               fill=COBALT if inverse else PAPER)
    for x, y, r in scene.get("marks", []):
        if not (0 <= x <= 1 and 0 <= y <= 1 and 0 < r < 1):
            raise ValueError(scene)
        x *= W
        y *= H
        r *= min(W, H)
        for width, color in ((6, (8, 12, 22, 185)), (4, PAPER)):
            d.ellipse((x - r, y - r, x + r, y + r), outline=color, width=max(1, round(width * ratio)))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tick = min(8 * ratio, r / 4)
            points = [(x + dx * (r + offset), y + dy * (r + offset)) for offset in (-tick, tick)]
            d.line(points, fill=PAPER, width=max(1, round(2 * ratio)))
    im.save(path)


def frames(doc, cache):
    W, H = doc["size"]
    paths = []
    info = {}
    for i, sc in enumerate(doc["scenes"]):
        src = doc["sources"][sc["src"]]
        if src not in info:
            info[src] = probe(src)
        stream = next(s for s in info[src]["streams"] if s["codec_type"] == "video")
        length = float(stream.get("duration") or info[src]["format"]["duration"])
        if sc["start"] >= length or sc.get("end", 0) > length + 0.02:
            raise ValueError(sc)
        seconds = duration(sc)
        n = round(seconds * FPS)
        key = tag(
            [
                sc,
                src,
                Path(src).stat().st_mtime_ns,
                W,
                H,
                doc["language"],
                doc.get("bold"),
                doc.get("regular"),
                Path(__file__).stat().st_mtime_ns,
            ]
        )
        png = cache / (key + ".png")
        mp4 = cache / (key + ".mp4")
        paths.append(mp4)
        if mp4.exists():
            continue
        make_graphic(sc, doc, png)
        freeze = "freeze" in sc
        take = 0.16 if freeze else sc["end"] - sc["start"]
        vf = [
            "trim=end_frame=1" if freeze else "null",
            f"setpts=(PTS-STARTPTS)/{sc.get('speed',1)}",
            f"scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2:reset_sar=1",
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x11161a",
            "setsar=1",
        ]
        if sc.get("lighten"):
            vf.append("eq=gamma=1.38")
        vf.extend(
            [
                f"tpad=stop_mode=clone:stop_duration={seconds+.3}",
                f"fps={FPS}",
                f"trim=end_frame={n}",
            ]
        )
        chain = (
            "[0:v]"
            + ",".join(vf)
            + "[v];[v][1:v]overlay=0:0:repeatlast=1:format=yuv420,format=yuv420p[out]"
        )
        part = mp4.with_suffix(".part.mp4")
        ff(
            "-threads",
            2,
            "-ss",
            sc["start"],
            "-t",
            take,
            "-i",
            src,
            "-i",
            png,
            "-filter_complex_threads",
            2,
            "-filter_complex",
            chain,
            "-map",
            "[out]",
            "-an",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-frames:v",
            n,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            4,
            "-crf",
            17,
            "-color_primaries",
            "bt709",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-video_track_timescale",
            25000,
            part,
        )
        if int(probe(part)["streams"][0]["nb_frames"]) != n:
            raise RuntimeError("Frame count mismatch " + str(i))
        part.replace(mp4)
        print("shot", i, seconds, flush=True)
    (cache / "cuts.txt").write_text("".join(f"file '{p.name}'\n" for p in paths))


def pcm(path, seek=None, dur=None):
    cmd = ["ffmpeg", "-nostdin", "-v", "error"]
    if seek is not None:
        cmd += ["-ss", str(seek), "-t", str(dur)]
    data = sp.check_output(
        cmd + ["-i", str(path), "-vn", "-sn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"]
    )
    return np.frombuffer(data, dtype="<f4").copy()


def voicefile(cache, line, doc):
    if "audio" in line:
        return Path(line["audio"])
    return cache / (
        tag([line["text"], doc["voice"], doc.get("rate", 172)]) + ".aiff"
    )


def make_voice(doc, cache):
    for line in doc.get("narration", []):
        if "audio" in line:
            continue
        p = voicefile(cache, line, doc)
        if p.exists() and p.stat().st_size > 5000:
            continue
        if sys.platform != "darwin":
            raise ValueError("Provide audio for each narration line or use titles with narration: []")
        spoken = line["text"].translate(str.maketrans("", "", '«»“”"'))
        sp.run(
            [
                "say",
                "-v",
                doc["voice"],
                "-r",
                str(doc.get("rate", 172)),
                "-o",
                p,
                "--",
                spoken,
            ],
            check=True,
        )
        if p.stat().st_size <= 5000:
            raise RuntimeError("Empty speech file. Check local voice access.")


def audio(doc, cache, check=False):
    scenes = doc["scenes"]
    starts = np.rint(np.cumsum([0] + [duration(s) for s in scenes]) * RATE).astype(int)
    bed = np.zeros(starts[-1], np.float32)
    speech = np.zeros_like(bed)
    gain = np.ones_like(bed)
    end = -1
    errors = []
    for line in doc.get("narration", []):
        if not 0 <= line["at"] < len(scenes):
            raise ValueError("Narration scene index out of bounds")
        clip = pcm(voicefile(cache, line, doc))
        nz = np.flatnonzero(abs(clip) > 0.003)
        if not len(nz):
            raise ValueError("Silent narration")
        clip = clip[max(0, nz[0] - 2000) : nz[-1] + 2200]
        clip *= min(0.15 / max(0.00001, np.sqrt(np.mean(clip**2))), 0.86 / np.max(abs(clip)))
        a = starts[line["at"]] + round(line.get("offset", 0.25) * RATE)
        b = a + len(clip)
        if check:
            print(
                line["at"],
                round(a / RATE, 2),
                round(b / RATE, 2),
                round((a - end) / RATE, 2),
                line.get("text", "audio")[:22],
            )
        if a < 0 or a < end or b > len(bed):
            errors.append(
                (line["at"], round((end - a) / RATE, 2), round((b - len(bed)) / RATE, 2))
            )
            end = b
            continue
        speech[a:b] = clip
        lo = max(0, a - int(0.24 * RATE))
        hi = min(len(bed), b + int(0.38 * RATE))
        g = 0.24
        gain[lo:hi] = np.minimum(
            gain[lo:hi], np.interp(np.arange(lo, hi), [lo, a, b, hi], [1, g, g, 1])
        )
        end = b
    if errors:
        raise ValueError("Narration overlap / end overrun " + str(errors))
    if check:
        return
    for i, s in enumerate(scenes):
        if "freeze" in s or s.get("speed", 1) != 1 or not s.get("volume", 1):
            continue
        src = doc["sources"][s["src"]]
        if not any(t["codec_type"] == "audio" for t in probe(src)["streams"]):
            continue
        a, b = starts[i : i + 2]
        clip = pcm(src, s["start"], duration(s))[: b - a]
        if len(clip) < 1:
            continue
        n = min(len(clip) // 2, round(0.055 * RATE))
        if n:
            clip[:n] *= np.linspace(0, 1, n)
            clip[-n:] *= np.linspace(1, 0, n)
        clip *= min(
            5.0,
            0.075 / max(0.00001, np.sqrt(np.mean(clip**2))),
            0.76 / max(0.00001, np.max(abs(clip))),
        )
        bed[a : a + len(clip)] = clip * s.get("volume", 1)
    mix = bed * gain + speech
    with wave.open(str(cache / "mix.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        w.writeframes((np.clip(mix, -0.97, 0.97) * 32767).astype("<i2").tobytes())


def main():
    a = argparse.ArgumentParser()
    a.add_argument("script", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--stage", choices=["voice", "check", "video", "mix", "all"], default="all")
    args = a.parse_args()
    doc = load(args.script)
    dest = args.output.resolve()
    if args.stage in ("mix", "all") and dest.exists():
        raise FileExistsError(dest)
    cache = dest.parent / (dest.stem + ".work")
    cache.mkdir(parents=True, exist_ok=True)
    starts = np.round(np.cumsum([0] + [duration(s) for s in doc["scenes"]]), 4)
    if args.stage in ("voice", "all"):
        make_voice(doc, cache)
    if args.stage in ("check", "all"):
        audio(doc, cache, True)
    if args.stage == "video":
        frames(doc, cache)
    if args.stage in ("mix", "all"):
        frames(doc, cache)
        audio(doc, cache)
        out = cache / "ready.mp4"
        ff(
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            cache / "cuts.txt",
            "-i",
            cache / "mix.wav",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "-1",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-metadata",
            "title=" + doc["title"],
            "-metadata",
            "comment=" + doc.get("credits", ""),
            "-movflags",
            "+faststart",
            out,
        )
        meta = probe(out)
        if abs(float(meta["format"]["duration"]) - starts[-1]) > 0.1 or len(meta["streams"]) != 2:
            raise ValueError("Playback mismatch")
        ff("-xerror", "-threads", 3, "-i", out, "-f", "null", "-")
        save(
            cache / "timeline.json",
            [
                dict(src=s["src"], start=s["start"], timeline=starts[i], end=starts[i + 1])
                for i, s in enumerate(doc["scenes"])
            ],
        )
        out.rename(dest)
        print(dest, starts[-1])


if __name__ == "__main__":
    main()
