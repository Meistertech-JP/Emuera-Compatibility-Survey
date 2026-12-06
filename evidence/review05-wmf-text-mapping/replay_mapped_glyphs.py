"""Check actual text color and clipping against a font-independent control."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "review05-wmf-placeable-rectangles"))
from replay_rectangles import main


BLANK = "rotated-clipped-blank.wmf"
LETTERS = "rotated-clipped-letters.wmf"
BACKGROUND = 0xFF2030C0
INK = 0xFFFF0000


def ink_count(blank, letters):
    if letters["return"] != 1 or letters["size"] != blank["size"]:
        raise ValueError("Text image is missing or its dimensions changed")
    changed = [(earlier, current) for earlier, current in zip(blank["colors"], letters["colors"])
               if earlier != current]
    if not changed or any(earlier != BACKGROUND or current != INK for earlier, current in changed):
        raise ValueError("Glyphs must render in the specified color and inside the text clip")
    return len(changed)


def compare(name, native, observed):
    if native[BLANK] != observed[BLANK]:
        return False
    if name == BLANK:
        return True
    if name != LETTERS:
        raise ValueError(f"Unexpected glyph case: {name}")
    native_pixels = ink_count(native[BLANK], native[LETTERS])
    engine_pixels = ink_count(native[BLANK], observed[LETTERS])
    print(f"Native ink pixels: {native_pixels}; tested engine ink pixels: {engine_pixels}")
    return True


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]), compare=compare)
