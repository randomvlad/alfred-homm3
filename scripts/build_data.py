#!/usr/bin/env python3
"""Convert workflow/data/artifacts.json into rows for the AlfredUI dataview.

Run after editing the source data:  python3 scripts/build_data.py

Keys containing a dot ("name.text") set a property on the cell component with
that id. The other keys are plain data: "match" is what the search filter reads,
the rest is there for a future artifact detail screen.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "workflow" / "data"
UI_DIR = ROOT / "workflow" / "homm3.alfredui"
OUTPUT = UI_DIR / "resources" / "artifacts.json"

SKILLS = [
    ("attack", "ATK", "Attack"),
    ("defense", "DEF", "Defense"),
    ("power", "POW", "Power"),
    ("knowledge", "KNO", "Knowledge"),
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
    stat_line = "   ".join(f"{s} {stats[k]:+d}" for k, s, _ in SKILLS if k in stats)
    stat_words = " ".join(f"{w} {stats[k]:+d}" for k, _, w in SKILLS if k in stats)
    effect_line = " · ".join(effects)
    part_of = item["combo"].removeprefix(PART_PREFIX) if item["combo"].startswith(PART_PREFIX) else ""

    match = " ".join(
        filter(None, [name, item["slot"], item["class"], stat_words, *effects, item["combo"]])
    )
    if "'" in match:  # let "centaurs" find "Centaur's"
        match += " " + " ".join(w.replace("'", "") for w in match.split() if "'" in w)

    return {
        "image.image": {"type": "file", "src": f"../data/{item['imageFile']}"},
        "name.text": name,
        # Artifacts without stats move their effect up instead of leaving a gap.
        "primary.text": stat_line or effect_line,
        "secondary.text": effect_line if stat_line else "",
        "kind.text": f"{item['class']} · {item['slot']}",
        "cost.text": f"{item['cost']:,} gold",
        "partOf.text": item["combo"] if part_of else "",
        "match": match,
        "artifactName": name,
        "url": item["url"],
        "stats": stats,
        "effects": effects,
        "setName": part_of,
        "setParts": parts_by_set.get(name, []),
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
