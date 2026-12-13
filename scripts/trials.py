"""Create matched, blinded stimuli for visual and multimodal assessment."""

from pathlib import Path
import argparse, json, secrets
from prepare import ff, probe, save

QUESTION = """Опиши только различимые действия главного животного в пределах предъявленного материала. Что оно делает, с чем взаимодействует, меняет ли позу или направление? Укажи по порядку до шести конкретных наблюдений. Если по материалу нельзя определить движение или видна только поза, скажи об этом. Если доступен звук, укажи слышимые события и их возможные источники отдельно. Какое состояние допустимо предположить, на каком основании и есть ли другое объяснение? Допустимо ответить «неясно». Не додумывай действия за пределами материала."""


QUESTIONS = {
    "ru": QUESTION,
    "en": (
        "Describe only the actions of the main animal that you can clearly see in the material provided. "
        "What is the animal doing? What does it interact with? Does it change posture or direction? "
        "List up to six specific observations in order. If you cannot tell how the animal moves or can "
        "only see a posture, say so. If audio is available, list the sounds and their possible sources "
        "separately. What might the animal be experiencing? What supports that interpretation? Is there "
        "another explanation? It is fine to answer “unclear”. Do not invent actions outside the material."
    ),
}


def build(items, out, language="ru"):
    if not items or len({i["case"] for i in items}) != len(items):
        raise ValueError("Supply one or more distinct case IDs")
    out.mkdir(parents=True, exist_ok=False)
    mapping = []
    for arm in "ABC":
        (out / arm).mkdir()
        (out / arm / "question.txt").write_text(QUESTIONS[language], encoding="utf-8")
    for it in items:
        f = Path(it["file"]).resolve()
        start = float(it["start"])
        end = float(it["end"])
        p = probe(f)
        seconds = float(p["format"]["duration"])
        if not (0 <= start < end <= seconds + 0.001):
            raise ValueError(it)
        row = {**it, "file": str(f)}
        for arm, suffix in [("A", ".png"), ("B", ".mp4"), ("C", ".mp4")]:
            row[arm] = secrets.token_hex(4) + suffix
        c = out / "C" / row["C"]
        ff(
            "-ss",
            start,
            "-i",
            f,
            "-t",
            end - start,
            "-map",
            "0:v:0",
            "-map",
            "0:a:0?",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-vf",
            "fps=24:start_time=0,scale=512:512:force_original_aspect_ratio=decrease:force_divisible_by=2:reset_sar=1,setsar=1",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ac",
            "1",
            "-ar",
            "44100",
            c,
        )
        ff(
            "-i",
            c,
            "-map",
            "0:v:0",
            "-c:v",
            "copy",
            "-an",
            "-map_metadata",
            "-1",
            out / "B" / row["B"],
        )
        streams = probe(c)["streams"]
        row["audio"] = any(s["codec_type"] == "audio" for s in streams)
        frame = int(streams[0]["nb_frames"]) // 2
        row["center_seconds"] = start + frame / 24
        ff("-i", c, "-vf", f"select=eq(n\\,{frame})", "-frames:v", "1", out / "A" / row["A"])
        if not (out / "A" / row["A"]).is_file():
            raise ValueError("Missing center")
        mapping.append(row)
        save(out / "key.json", mapping)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("episodes", type=Path)
    args.add_argument("output", type=Path)
    args.add_argument("--language", choices=QUESTIONS, default="ru", help="Question language (default: ru)")
    a = args.parse_args()
    build(json.loads(a.episodes.read_text(encoding="utf-8-sig")), a.output, a.language)
