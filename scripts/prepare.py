"""Inventory originals without writing to them. Store copies under content IDs."""

import argparse, hashlib, json, subprocess as sp
from pathlib import Path
from fractions import Fraction


def probe(f):
    return json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", f]
        )
    )


def ff(*args):
    sp.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-y", *map(str, args)], check=True
    )


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def tone_curve(dest):
    """Approximate HLG -> SDR preview. Keep the master untouched for grading."""
    p = dest / "hlg.cube"
    if not p.exists():
        import math

        def decode(x):
            return (
                x * x / 3
                if x <= 0.5
                else (math.exp((x - 0.55991073) / 0.17883277) + 0.28466892) / 12
            )

        def encode(x):
            return max(0, min(1, x)) ** (1 / 2.2)

        with p.open("w") as f:
            print("LUT_3D_SIZE 33", file=f)
            for b in range(33):
                for g in range(33):
                    for r in range(33):
                        R, G, B = [decode(n / 32) for n in (r, g, b)]
                        y = 0.2627 * R + 0.678 * G + 0.0593 * B
                        gain = 4 / (1 + 3 * y)
                        print(
                            *(
                                round(encode(x * gain), 6)
                                for x in (
                                    1.6605 * R - 0.5876 * G - 0.0728 * B,
                                    -0.1246 * R + 1.1329 * G - 0.0083 * B,
                                    -0.0182 * R - 0.1006 * G + 1.1187 * B,
                                )
                            ),
                            file=f,
                        )
    return p


def prepare(folder, dest, side):
    if side < 2 or side % 2:
        raise ValueError("Size must be a positive even integer")
    if folder == dest or folder in dest.parents or dest in folder.parents:
        raise ValueError("Choose an output directory outside the source folder")
    dest.mkdir(parents=True, exist_ok=True)
    records = []
    seen = {}
    index = dest / "inventory.json"
    if index.exists():
        prior = json.loads(index.read_text(encoding="utf-8-sig"))
        if prior["folder"] != str(folder) or prior["short_side"] != side:
            raise ValueError("Choose a fresh workspace for another input or resolution")
    if not folder.is_dir():
        raise ValueError("Missing source directory")
    for f in sorted(folder.rglob("*")):
        if (
            f.suffix.lower()
            not in {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v", ".mts", ".ogv"}
            or any(n.startswith(".") for n in f.relative_to(folder).parts)
            or not f.is_file()
            or f.is_symlink()
            or folder not in f.resolve().parents
        ):
            continue
        row = dict(source=str(f))
        records.append(row)
        try:
            with f.open("rb") as fp:
                digest = hashlib.file_digest(fp, "sha256").hexdigest()
            row["sha256"] = digest
            if digest in seen:
                row.update(status="duplicate", duplicate_of=seen[digest])
                continue
            key = digest[:12]
            row["id"] = key
            p = probe(f)
            v = next(
                s
                for s in p["streams"]
                if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
            )
            duration = float(v.get("duration") or p["format"]["duration"])
            fps = (
                float(Fraction(v.get("avg_frame_rate") or "0/1"))
                if v.get("avg_frame_rate") != "0/0"
                else 0
            )
            transfer = v.get("color_transfer")
            row.update(
                seconds=duration,
                source_fps=fps,
                transfer=transfer,
                audio=any(s["codec_type"] == "audio" for s in p["streams"]),
            )
            if transfer == "smpte2084":
                raise ValueError("PQ HDR needs an SDR conversion first")
            out = dest / (key + ".mp4")
            if not out.exists():
                vf = [
                    f"fps={min(30,fps or 30):.6f}",
                    f"scale=w='if(gt(iw,ih),-2,min({side},iw))':h='if(gt(iw,ih),min({side},ih),-2)':reset_sar=1",
                    "setsar=1",
                ]
                if transfer == "arib-std-b67":
                    curve = tone_curve(dest)
                    vf += [
                        "format=gbrp16le",
                        "lut3d=file='" + str(curve).replace("'", "'\\''") + "'",
                    ]
                vf += ["scale=out_color_matrix=bt709", "format=yuv420p"]
                t = dest / (key + ".part.mp4")
                ff(
                    "-filter_threads",
                    2,
                    "-threads",
                    3,
                    "-i",
                    f,
                    "-map",
                    f"0:{v['index']}",
                    "-map",
                    "0:a:0?",
                    "-map_metadata",
                    "-1",
                    "-map_chapters",
                    "-1",
                    "-vf",
                    ",".join(vf),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "17",
                    "-threads",
                    "5",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-colorspace",
                    "bt709",
                    "-af",
                    "aresample=48000:async=1:first_pts=0",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "160k",
                    "-ac",
                    "2",
                    "-movflags",
                    "+faststart",
                    t,
                )
                t.replace(out)
            meta = probe(out)
            stream = meta["streams"][0]
            if abs(float(stream["duration"]) - duration) > 0.25:
                raise ValueError("Check time mapping manually")
            row.update(status="ok", proxy=out.name, width=stream["width"], height=stream["height"])
            seen[digest] = key
        except (
            ValueError,
            StopIteration,
            KeyError,
            ZeroDivisionError,
            OSError,
            sp.CalledProcessError,
        ) as e:
            row.update(status="check", error=str(e) or "No video")
        finally:
            print(f.name, row.get("id"), row.get("status"), row.get("seconds"), flush=True)
            save(index, dict(folder=str(folder), short_side=side, clips=records))
    if not records:
        raise SystemExit("No supported videos")
    return records


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folder", type=Path)
    a.add_argument("work", type=Path)
    a.add_argument("--size", type=int, default=720, help="Short side of proxy")
    args = a.parse_args()
    prepare(args.folder.resolve(), args.work.resolve(), args.size)
