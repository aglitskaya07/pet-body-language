"""Offline end-to-end check using synthetic media. Run with python3 -B tests/smoke.py."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def smoke(tmp):
    sys.path.insert(0, str(SCRIPTS))
    import render

    assert render.caption_font(None, True, 36).getname()[0].startswith("Martian Grotesk")
    for language, title in (("ru", "Ушная раковина"), ("en", "Watch the ears")):
        cover = tmp / f"cover-{language}.png"
        render.make_graphic({"hero": True, "above": True, "title": title},
                            {"size": [720, 1280], "language": language}, cover)
        with Image.open(cover) as image:
            assert image.getpixel((12, 16)) == (21, 52, 195, 255)
            assert image.getpixel((360, 640))[3] == 0
            assert image.crop((47, 150, 673, 260)).getchannel("R").getextrema()[1] > 220

    def run(*cmd):
        return subprocess.check_output(cmd, cwd=tmp)

    def script(name, *args):
        return run(sys.executable, "-B", "-X", "utf8", SCRIPTS / f"{name}.py", *args)

    def streams(path):
        return json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", path))["streams"]

    def save(name, value):
        (tmp / name).write_text(json.dumps(value), encoding="utf-8")

    folder = tmp / "input clips"
    folder.mkdir()
    src = folder / "01.mp4"
    run(
        "ffmpeg", "-v", "error", "-nostdin",
        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25",
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
        "-t", "2", "-c:v", "libx264", "-c:a", "aac", src,
    )
    shutil.copyfile(src, folder / "02.mp4")
    original = hashlib.sha256(src.read_bytes()).hexdigest()
    script("prepare", folder, "proxy", "--size", "180")
    clips = json.loads((tmp / "proxy/inventory.json").read_text(encoding="utf-8"))["clips"]
    first, duplicate = clips
    assert first["status"] == "ok" and first["audio"]
    assert first["sha256"] == original
    assert duplicate["status"] == "duplicate" and duplicate["duplicate_of"] == first["id"]
    assert len(list((tmp / "proxy").glob("*.mp4"))) == 1
    proxy = "proxy/" + first["proxy"]
    plan = {
        "title": "Проверка", "size": [320, 180], "sources": {"a": proxy},
        "scenes": [
            {"src": "a", "start": 0, "end": 1, "title": "В движении"},
            {"src": "a", "start": 0.2, "end": 0.6, "speed": 0.5},
            {"src": "a", "start": 0.4, "freeze": 0.6, "marks": [[0.5, 0.5, 0.1]]},
        ],
    }
    save("plan.json", plan)
    ru = render.load(tmp / "plan.json")
    assert ru["language"] == "ru" and ru["voice"] == "Milena"
    assert render.scene_badge(ru["scenes"][1], "ru") == "ПОВТОР   × 0,5"
    assert render.scene_badge(ru["scenes"][2], "ru") == "СТОП-КАДР"
    script("render", "plan.json", "film.mp4")
    video, audio = streams("film.mp4")
    assert video["codec_name"] == "h264" and int(video["nb_frames"]) == 60
    assert audio["codec_name"] == "aac" and abs(float(audio["duration"]) - 2.4) < 0.05
    timeline = json.loads((tmp / "film.work/timeline.json").read_text(encoding="utf-8"))
    assert [shot["end"] for shot in timeline] == [1, 1.8, 2.4]
    overlays = list((tmp / "film.work").glob("*.png"))
    assert len(overlays) == 3
    for png in overlays:
        with Image.open(png) as marks:
            assert marks.getchannel("A").getbbox(), "Missing titles or replay labels"

    # Reuse the same work directory to catch stale overlays after a language switch.
    run("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=880:duration=0.3", "tone.wav")
    plan.update(language="en", title="Test", narration=[{"at": 1, "audio": "tone.wav"}])
    plan["scenes"][0]["title"] = "In motion"
    save("en.json", plan)
    en = render.load(tmp / "en.json")
    assert en["voice"] == "Samantha"
    assert render.scene_badge(en["scenes"][1], "en") == "REPLAY   × 0.5"
    assert render.scene_badge(en["scenes"][2], "en") == "FREEZE FRAME"
    assert render.scene_badge({"badge": "Custom"}, "en") == "Custom"
    script("render", "en.json", "film.mp4", "--stage", "video")
    new_overlays = set((tmp / "film.work").glob("*.png")) - set(overlays)
    assert len(new_overlays) == 3
    assert not {p.read_bytes() for p in new_overlays}.intersection(p.read_bytes() for p in overlays)
    script("render", "en.json", "english.mp4")
    en_video, en_audio = streams("english.mp4")
    assert int(en_video["nb_frames"]) == 60 and en_audio["codec_name"] == "aac"

    save("episodes.json", [{"case": "Q1", "file": proxy, "start": 0, "end": 1}])
    script("trials", "episodes.json", "blind")
    script("trials", "episodes.json", "blind-en", "--language", "en")
    for folder_name, first_word in [("blind", "Опиши"), ("blind-en", "Describe")]:
        prompts = {(tmp / folder_name / arm / "question.txt").read_text(encoding="utf-8") for arm in "ABC"}
        assert len(prompts) == 1 and prompts.pop().startswith(first_word)
    blind = tmp / "blind"
    case, = json.loads((blind / "key.json").read_text(encoding="utf-8"))
    assert case["center_seconds"] == 0.5
    with Image.open(blind / "A" / case["A"]) as frame:
        frame.verify()
    videos = []
    for arm, expected in [("B", ["video"]), ("C", ["video", "audio"])]:
        path = blind / arm / case[arm]
        tracks = streams(path)
        assert [track["codec_type"] for track in tracks] == expected
        assert int(tracks[0]["nb_frames"]) == 24
        videos.append(run("ffmpeg", "-v", "error", "-i", path, "-an", "-c:v", "copy", "-f", "hash", "-"))
    assert videos[0] == videos[1]
    empty = {arm: [] for arm in "ABC"}
    save("scores.json", [{
        "case": "Q1", "A": [1, 0], "B": [1, 1], "C": [1, 1],
        "mistakes": empty, "overclaims": empty, "note": "Fixture", "audio": "Tone",
    }])
    totals = json.loads(script("score", "scores.json"))
    assert totals["conditions"]["A"]["misses"] == 1
    assert totals["comparisons"]["B_vs_A"]["better"]["cases"] == ["Q1"]
    assert totals["comparisons"]["C_vs_B"]["same"]["cases"] == ["Q1"]
    assert all(hashlib.sha256(p.read_bytes()).hexdigest() == original for p in (src, folder / "02.mp4"))


if __name__ == "__main__":
    with TemporaryDirectory() as working_dir:
        smoke(Path(working_dir))
    print("OK: prepare, deduplicate, render (ru/en), trials (ru/en), score")
