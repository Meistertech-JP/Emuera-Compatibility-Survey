"""Check transformed EMF text against a blank control for each graphics mode."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "review05-wmf-text-mapping"))
from replay_mapped_glyphs import ink_count
from replay_rectangles import main


def compare(name, native, observed):
    prefix, kind = name.removesuffix(".emf").rsplit("-", 1)
    blank = prefix + "-blank.emf"
    if native[blank] != observed[blank]:
        return False
    if kind == "blank":
        return True
    if kind != "letters":
        raise ValueError(f"Unexpected transformed glyph case: {name}")
    native_pixels = ink_count(native[blank], native[name])
    engine_pixels = ink_count(native[blank], observed[name])
    print(f"{prefix}: Native ink {native_pixels}, tested engine ink {engine_pixels} pixels")
    return True


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]), compare=compare)
