#!/usr/bin/env python3
"""Convert the source data in workflow/data into rows for the AlfredUI dataview.

Run after editing the source data:  python3 scripts/build_data.py

Every item type ends up with the same keys. "image.image" sets the image of the
grid cell and "match" is what the search filter reads. "card" picks which card
of item_details.json shows the item: "item" shows "imageSrc", "name" and the
markdown "details", so each type decides what it shows; "skill" shows "name" and
a level name, image and markdown text per skill level ("skillLevel1", "skillImage1",
"skillText1", ...); "dwelling" shows "name", then "imageSrc" at its own size
above "details"; "creature" shows "imageSrc" and "name", then a portrait, cost, stat
table and special abilities from the "creature..." keys. Spells use the "item" card.
"type" is shown above every card.
The "changed" event in items_list.json copies them into the cards. To add a type,
write a function that returns make_row(...) and call it in main().
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "workflow" / "data"
UI_DIR = ROOT / "workflow" / "homm3.alfredui"
OUTPUT = UI_DIR / "resources" / "items.json"

SKILLS = [
    ("attack", "Attack"),
    ("defense", "Defense"),
    ("power", "Power"),
    ("knowledge", "Knowledge"),
]
PART_PREFIX = "Part of "
SKILL_LEVELS = ["Basic", "Advanced", "Expert"]
MARKDOWN_SYNTAX = re.compile(r"[*_`|<>\[\]\\]")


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


def plain(name, text):
    """Return text for use in markdown, refusing characters that would be read as syntax."""
    if MARKDOWN_SYNTAX.search(text):
        raise ValueError(f"{name}: text contains markdown syntax: {text!r}")
    return text


def lines(*texts):
    """Join texts into one markdown paragraph with a line break after each."""
    return "  \n".join(texts)


def format_cost(cost):
    """Add thousands separators: "3000 gold, 1 gem" -> "3,000 gold, 1 gem"."""
    return re.sub(r"\d+", lambda m: f"{int(m[0]):,}", cost)


def data_image(name, image_file):
    """Return the path of a data image as the files in homm3.alfredui see it."""
    if not (DATA_DIR / image_file).is_file():
        raise ValueError(f"{name}: missing image {DATA_DIR / image_file}")
    return f"../data/{image_file}"


def make_row(item, type_name, match_terms, details, image_file=None, card="item"):
    name = item["name"]
    image_src = data_image(name, image_file or item["imageFile"])

    match = " ".join(filter(None, [name, *match_terms]))
    if "'" in match:  # let "centaurs" find "Centaur's"
        match += " " + " ".join(w.replace("'", "") for w in match.split() if "'" in w)

    return {
        "image.image": {"type": "file", "src": image_src},
        "imageSrc": image_src,
        "match": match,
        "name": name,
        "type": type_name,
        "details": details,
        "url": item["url"],
        "card": card,
    }


def artifact_row(item, parts_by_set):
    name = item["name"]
    stats, descriptions = {}, []
    for effect in item["effect"]:
        if effect["type"] == "primary_skill":
            stats.update({k: v for k, v in effect.items() if k != "type"})
        elif effect["type"] == "text":
            descriptions.append(effect["description"].strip())
        else:
            raise ValueError(f"{name}: unknown effect type {effect['type']!r}")

    effects = join_effects(descriptions)
    # Primary skills first, then the other effects; skills that don't apply are left out.
    effect_lines = [f"{stats[k]:+d} {w}" for k, w in SKILLS if k in stats] + effects

    facts = [
        f"**Slot:** {item['slot']}",
        f"**Class:** {item['class']}",
        f"**Cost:** {item['cost']:,} gold",
    ]
    if item["combo"].startswith(PART_PREFIX):
        facts.append(f"**Part of:** {plain(name, item['combo'].removeprefix(PART_PREFIX))}")
    if name in parts_by_set:
        facts.append(f"**Combines:** {plain(name, ', '.join(parts_by_set[name]))}")

    effect_lines = [plain(name, e) for e in effect_lines]
    if len(effect_lines) == 1:
        effects_text = f"**Effect:** {effect_lines[0]}"
    else:
        effects_text = lines("**Effects:**", *effect_lines)
    # "***" rather than "---": "---" right under a line of text makes that text a heading.
    details = "\n***\n".join([effects_text, lines(*facts)])
    return make_row(item, "Artifact", [item["slot"], "artifact"], details)


def dwelling_row(item):
    name, units = item["name"], item["units"]
    facts = [
        f"**Town:** {plain(name, item['town'])}",
        f"**Guards:** {plain(name, item['guardedBy']) or 'None'}",
    ]
    if len(units) == 1:
        # One unit as plain lines: a one-row table squeezes its narrow Growth column.
        unit = units[0]
        recruit = [
            f"**Recruits:** {plain(name, unit['name'])}",
            f"**Growth:** {unit['growth']} / week",
            f"**Cost:** {plain(name, format_cost(unit['cost']))}",
        ]
        details = lines(*recruit, *facts)
    else:
        table = ["| Unit | Growth | Cost |", "| --- | --- | --- |"]
        for unit in units:
            unit_name, cost = plain(name, unit["name"]), plain(name, format_cost(unit["cost"]))
            table.append(f"| {unit_name} | {unit['growth']} / week | {cost} |")
        details = "\n\n".join(["**Recruits**", "\n".join(table), lines(*facts)])
    details += f"\n\n![]({data_image(name, item['visitingSchemeImageFile'])})"
    return make_row(
        item, "Dwelling", [item["town"], "dwelling"], details, card="dwelling"
    )


def map_object_row(item):
    name = item["name"]
    if not item["imageFiles"]:
        raise ValueError(f"{name}: no image")
    # Visiting schemes are images in the markdown, one per paragraph.
    schemes = [f"![]({data_image(name, f)})" for f in item["visitingSchemeImageFiles"]]
    details = "\n\n".join(
        [
            # The source breaks lines with "\n", which markdown would join into one line.
            lines(*plain(name, item["description"]).splitlines()),
            f"**Environment:** {plain(name, item['environment'])}",
            *schemes,
        ]
    )
    return make_row(
        item, "Map Object", ["map object"], details, item["imageFiles"][0]
    )


def creature_row(item):
    name = item["name"]
    row = make_row(item, "Creature", [item["town"], "creature"], "", card="creature")
    # Both growths share a row, as the stat table has no height left for another one.
    growth = f"{item['growth']} / week"
    if item["growthMax"] is not None:
        growth += f" (max {item['growthMax']})"
    row.update(
        {
            "creaturePortrait": data_image(name, item["portraitImageFile"]),
            # One resource per line.
            "creatureCost": format_cost(item["cost"]).replace(", ", "\n"),
            # The special text is a markdownarea, so it scrolls when it is too long.
            "creatureSpecial": f"**Special:** {plain(name, item['special']) or 'None'}",
            "creatureAttack": str(item["attack"]),
            "creatureDefense": str(item["defense"]),
            "creatureDamage": f"{item['damageMin']}–{item['damageMax']}",
            "creatureHealth": str(item["health"]),
            "creatureSpeed": str(item["speed"]),
            "creatureGrowth": growth,
            "creatureTown": item["town"],
            "creatureLevel": item["level"],
        }
    )
    return row


def hero_row(item):
    name = item["name"]
    skills = ", ".join(f"{skill['level']} {skill['name']}" for skill in item["skills"])
    table = [
        f"| {' | '.join(label for _, label in SKILLS)} |",
        f"| {' | '.join('---' for _ in SKILLS)} |",
        f"| {' | '.join(str(item[key]) for key, _ in SKILLS)} |",
    ]
    facts = [
        f"**Movement:** {item['movement']:,}",
        f"**Specialty:** {plain(name, item['specialty'])}",
        f"**Skills:** {plain(name, skills)}",
        # Heroes that start without a spell leave Spell out.
        f"**Spell:** {plain(name, ', '.join(item['spells']))}" if item["spells"] else None,
        f"**Army:** {plain(name, ', '.join(item['starterArmy']))}",
        f"**Town:** {plain(name, item['town'])}",
        f"**Race:** {plain(name, item['race'])}, {plain(name, item['gender'])}",
    ]
    details = "\n\n".join(["\n".join(table), lines(*filter(None, facts))])
    row = make_row(item, "Hero", ["hero"], details)
    # Only the title shows the class; "match" keeps the bare name, so search ignores it.
    row["name"] = f"{name} the {item['class']}"
    return row


def war_machine_row(item):
    name = item["name"]
    # The source writes multiplication as "*", which markdown would read as emphasis.
    damage = item["damage"].replace("*", "×")
    facts = [
        f"**Attack Skill:** {item['attack']}",
        f"**Defense Skill:** {item['defense']}",
        f"**Damage:** {plain(name, damage)}",
        f"**Health:** {item['health']}",
        # Machines that don't shoot (Ammo Cart, First Aid Tent) leave Shots out.
        f"**Shots:** {item['shots']}" if item["shots"] else None,
        f"**Cost:** {plain(name, format_cost(item['cost']))}",
        f"**Special:** {plain(name, item['special']) or 'None'}",
    ]
    details = lines(*filter(None, facts))
    return make_row(item, "War Machine", ["war machine"], details)


def skill_row(item):
    name, levels = item["name"], item["levels"]
    if [level["level"] for level in levels] != SKILL_LEVELS:
        raise ValueError(f"{name}: levels are not {SKILL_LEVELS}")
    # The grid cell shows the Basic image, as the game does.
    row = make_row(
        item, "Secondary Skill", ["secondary skill"], "", levels[0]["imageFile"], card="skill"
    )
    for n, level in enumerate(levels, 1):
        row[f"skillLevel{n}"] = level["level"]
        row[f"skillImage{n}"] = data_image(name, level["imageFile"])
        # The level text is a markdownarea, so it scrolls when it is too long.
        row[f"skillText{n}"] = lines(*plain(name, level["description"]).split("\n"))
    return row


def spell_row(item):
    name, effects = item["name"], item["effects"]
    if [effect["type"] for effect in effects] != SKILL_LEVELS:
        raise ValueError(f"{name}: effects are not {SKILL_LEVELS}")
    facts = lines(
        f"**School:** {plain(name, item['school'])}",
        f"**Type:** {plain(name, item['type'])}",
        f"**Level:** {plain(name, item['level'])}",
        f"**Cost:** {plain(name, item['cost'])}",
        f"**Duration:** {plain(name, item['duration'])}",
        "**Effects:**",
    )
    effect_list = [f"- **{e['type']}:** {plain(name, e['effect'])}" for e in effects]
    details = "\n".join([facts, *effect_list])
    return make_row(
        item, "Spell", [item["school"], "spell"], details
    )


def load_items(file_name, key):
    return json.loads((DATA_DIR / file_name).read_text())[key]["items"]


def main():
    artifacts = load_items("artifacts.json", "artifacts")
    dwellings = load_items("externalDwellings.json", "externalDwellings")
    map_objects = load_items("adventureMapObjects.json", "adventureMapObjects")
    creatures = load_items("creatures.json", "creatures")
    heroes = load_items("heroes.json", "heroes")
    war_machines = load_items("warMachines.json", "warMachines")
    skills = load_items("secondarySkills.json", "secondarySkills")
    spells = load_items("spells.json", "spells")

    parts_by_set = {}
    for item in artifacts:
        if item["combo"].startswith(PART_PREFIX):
            parts_by_set.setdefault(item["combo"].removeprefix(PART_PREFIX), []).append(item["name"])
    unknown = parts_by_set.keys() - {i["name"] for i in artifacts if i["slot"] == "Combo"}
    if unknown:
        raise ValueError(f"parts refer to unknown sets: {sorted(unknown)}")

    rows = [artifact_row(item, parts_by_set) for item in artifacts]
    rows += [dwelling_row(item) for item in dwellings]
    rows += [map_object_row(item) for item in map_objects]
    rows += [creature_row(item) for item in creatures]
    rows += [hero_row(item) for item in heroes]
    rows += [war_machine_row(item) for item in war_machines]
    rows += [skill_row(item) for item in skills]
    rows += [spell_row(item) for item in spells]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"
    )
    print(
        f"Wrote {len(artifacts)} artifacts, {len(dwellings)} external dwellings,"
        f" {len(map_objects)} adventure map objects, {len(creatures)} creatures"
        f", {len(heroes)} heroes"
        f", {len(war_machines)} war machines"
        f", {len(skills)} secondary skills and {len(spells)} spells"
        f" to {OUTPUT.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(f"error: {error}")
