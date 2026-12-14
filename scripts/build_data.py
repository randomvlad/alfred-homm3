#!/usr/bin/env python3
"""Convert workflow/data/artifacts.json into rows for the AlfredUI dataview.

Run after editing the source data:  python3 scripts/build_data.py

"image.image" sets the image of the grid cell and "match" is what the search
filter reads. The other keys are the values shown by item_details.json, copied
there by the "changed" event in items_list.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "workflow" / "data"
UI_DIR = ROOT / "workflow" / "homm3.alfredui"
OUTPUT = UI_DIR / "resources" / "artifacts.json"

SKILLS = [
    ("attack", "Attack"),
    ("defense", "Defense"),
    ("power", "Power"),
    ("knowledge", "Knowledge"),
]
PART_PREFIX = "Part of "


def join_effects(descriptions):
    """Merge lines that are one sentence split in the source into whole effects."""
    effects = []
    for text in descriptions:
        continues = effects and (
            effects[-1].endswith(",") or text[0].islower() or text[0] == "("
        )
        if continues:
            effects[-1] += " " + text
        else:
            effects.append(text)
    return effects


def build_row(item, parts_by_set):
    name = item["name"]
    image = DATA_DIR / item["imageFile"]
    if not image.is_file():
        raise ValueError(f"{name}: missing image {image}")

    stats, descriptions = {}, []
    for effect in item["effect"]:
        if effect["type"] == "primary_skill":
            stats.update({k: v for k, v in effect.items() if k != "type"})
        elif effect["type"] == "text":
            descriptions.append(effect["description"].strip())
        else:
            raise ValueError(f"{name}: unknown effect type {effect['type']!r}")

    effects = join_effects(descriptions)
    stat_words = " ".join(f"{w} {stats[k]:+d}" for k, w in SKILLS if k in stats)
    # Primary skills first, then the other effects; skills that don't apply are left out.
    effect_lines = [f"{stats[k]:+d} {w}" for k, w in SKILLS if k in stats] + effects
    part_of = item["combo"].removeprefix(PART_PREFIX) if item["combo"].startswith(PART_PREFIX) else ""
    parts = parts_by_set.get(name, [])
    # The details card has a single row for combo info, blank when neither applies.
    if part_of and parts:
        raise ValueError(f"{name}: both part of a set and a set itself")
    if part_of:
        set_label, set_text = "Part of", part_of
    elif parts:
        set_label, set_text = "Combines", "\n".join(parts)
    else:
        set_label, set_text = "", ""

    match = " ".join(
        filter(None, [name, item["slot"], item["class"], stat_words, *effects, item["combo"]])
    )
    if "'" in match:  # let "centaurs" find "Centaur's"
        match += " " + " ".join(w.replace("'", "") for w in match.split() if "'" in w)

    image_src = f"../data/{item['imageFile']}"
    return {
        "image.image": {"type": "file", "src": image_src},
        "imageSrc": image_src,
        "match": match,
        "name": name,
        "class": item["class"],
        "slot": item["slot"],
        "cost": f"{item['cost']:,} gold",
        "effects": "\n".join(effect_lines),
        "setLabel": set_label,
        "setText": set_text,
        "url": item["url"],
    }


def main():
    items = json.loads((DATA_DIR / "artifacts.json").read_text())["artifacts"]["items"]

    parts_by_set = {}
    for item in items:
        if item["combo"].startswith(PART_PREFIX):
            parts_by_set.setdefault(item["combo"].removeprefix(PART_PREFIX), []).append(item["name"])
    unknown = parts_by_set.keys() - {i["name"] for i in items if i["slot"] == "Combo"}
    if unknown:
        raise ValueError(f"parts refer to unknown sets: {sorted(unknown)}")

    rows = [build_row(item, parts_by_set) for item in items]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"
    )
    print(f"Wrote {len(rows)} artifacts to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(f"error: {error}")
