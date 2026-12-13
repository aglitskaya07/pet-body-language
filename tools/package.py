"""Build both standalone skill archives with python3 -B tools/package.py OUTPUT."""

import argparse
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
LOCALIZED = (
    "SKILL.md", "agents/openai.yaml", "references/cat.md", "references/dog.md",
    "references/production.md", "references/method.md", "references/experiment.md",
)
SHARED = (
    "scripts/prepare.py", "scripts/render.py", "scripts/trials.py", "scripts/score.py",
    "requirements.txt", "fonts/MartianGrotesk-VF.ttf", "fonts/OFL-MartianGrotesk.txt",
)


def build(path, locale):
    with ZipFile(path, "w") as archive:
        for name in sorted(LOCALIZED + SHARED):
            source = (locale if name in LOCALIZED else ROOT) / name
            if not source.resolve().is_relative_to(ROOT):
                raise ValueError(f"File outside repository: {source}")
            data = source.read_bytes()
            if name.endswith(".md"):
                data = re.sub(rb"<!-- repo-only -->.*?<!-- /repo-only -->\r?\n?", b"", data, flags=re.S)
                if b"repo-only -->" in data:
                    raise ValueError(f"Unpaired repo-only marker in {name}")
            # ZipInfo uses a fixed date and avoids local filesystem metadata.
            entry = ZipInfo(f"pet-body-language/{name}")
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        for language, locale in (("ru", ROOT), ("en", ROOT / "locales/en")):
            build(Path(temp) / f"pet-body-language-{language}.zip", locale)
        for path in sorted(Path(temp).glob("*.zip")):
            print(path.replace(output / path.name))


if __name__ == "__main__":
    main()
