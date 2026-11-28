#!/usr/bin/env python3
"""
presets/arena.json from source/Presets.h, so Resolume's own preset menu and the
plugin's Preset control cannot disagree.

    tools/arena_presets_table.py           rewrite presets/arena.json
    tools/arena_presets_table.py --check   exit 1 if it is stale (tools/verify.sh)

Each row of Presets.h becomes an Arena preset that sets every control the row
covers AND the plugin's own Preset choice to the row's name. Both plugins,
Idler (a source) and Idler Mask (an effect), get every row. Option controls
are written by option NAME. Idler stores each option as its element index
(see Idler.cpp), and a row's number is looked up in
presets/arena-schema.json's `values` all the same, never used as a position
in the list, so a reordered list cannot shift a preset onto the wrong option. The schema is harvested from Arena by
stoatworks-backend/resolume-presets/arena_presets.py. Arena-only presets, which
the plugin's table does not have, live in presets/arena-extra.json -- under
"both" for the two plugins at once, or under one plugin's name -- and are
appended; an extra can start from a factory row
("base") and override it, and anything a plugin keeps is dropped from it.

`keep` is what Presets.h says a preset stays off -- Sync, Phase, Seed, Mask
Mode, Mix and the audio controls (and the text, which the kit never writes). On the Mask it also keeps the four
background controls, which the plugin's own Preset control skips on the effect
(see Presets.h), and Arena's own Opacity, the dry/wet mix above every effect.
The saver's opacity is called "Saver Opacity" on the Mask for exactly that
reason (Idler.cpp), so the Mask's ORDER names it that way.

After this, `arena_presets.py build <repo>` turns arena.json into the XML that
CMake compiles in.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGINS = [("SW Idler", "source", "ID01"), ("SW Idler Mask", "effect", "ID02")]

# The order of presets::Param, by the names Arena shows.
ORDER = ["Saver", "Density", "Complexity", "Size", "Length", "Line Width", "Variation", "Shading",
         "Speed", "Field of View", "Camera Distance", "Camera Tilt", "Fog",
         "Colour Mode", "Colour", "Colour_Green", "Colour_Blue", "Hue Spread", "Hue Cycle",
         "Opacity", "Background", "Background_Green", "Background_Blue", "Background Alpha"]
# Not "Text": the kit harvests and writes number and choice controls only, so
# the saver's text is left alone without being named.
KEEP = ["Sync", "Phase", "Seed", "Mask Mode", "Mix", "Audio", "Audio Size", "Audio Speed"]
BACKGROUND = ["Background", "Background_Green", "Background_Blue", "Background Alpha"]


def order_for(kind):
    """The Mask calls the saver's opacity Saver Opacity, and skips the background."""
    if kind == "source":
        return ORDER
    return ["Saver Opacity" if n == "Opacity" else n for n in ORDER]


def keep_for(kind):
    return KEEP if kind == "source" else KEEP + BACKGROUND + ["Opacity"]


def rows():
    src = (ROOT / "source/Presets.h").read_text()
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    enum = re.search(r"enum Param\s*\{(.*?)\};", src, re.S).group(1)
    names = re.findall(r"\bk[A-Z]\w*", enum)
    if len(names) != len(ORDER) + 1:  # + kParamCount
        sys.exit(f"presets::Param has {len(names) - 1} entries and ORDER {len(ORDER)}: update ORDER")
    table = src[src.index("kPresets[]"):]
    out = []
    for m in re.finditer(r'\{\s*"([^"]+)",\s*\{(.*?)\}\s*\}', table, re.S):
        vals = [float(x.rstrip("f")) for x in re.findall(r"-?\d*\.?\d+f?", m.group(2))]
        if len(vals) != len(ORDER):
            sys.exit(f"{m.group(1)}: {len(vals)} values, expected {len(ORDER)}")
        out.append((m.group(1), vals))
    return out


def option(p, value):
    """The name of the option a choice control stores as `value`."""
    for name, v in zip(p["options"], p["values"]):
        if v == value:
            return name
    sys.exit(f"{p['name']}: no option has the value {value}; re-harvest the schema")


def build():
    schema = json.loads((ROOT / "presets/arena-schema.json").read_text())
    extra = json.loads((ROOT / "presets/arena-extra.json").read_text())
    table = rows()
    out = {}
    for display, kind, uid in PLUGINS:
        by_name = {p["name"]: p for p in schema[display]["params"]}
        presets = []
        for index, (name, vals) in enumerate(table, start=1):
            params = {}
            for n, v in zip(order_for(kind), vals):
                if n in keep_for(kind):
                    continue
                p = by_name[n]
                if p["type"] == "choice":
                    params[n] = option(p, v)
                elif p["type"] == "bool":
                    params[n] = bool(v)
                else:
                    params[n] = v
            # Preset choice values are the row's place in the table, 1-based.
            if option(by_name["Preset"], float(index)) != name:
                sys.exit(f"{display}: Presets.h row {index} is {name}, but Arena's Preset choice "
                         f"stores {option(by_name['Preset'], float(index))} as {index}: re-harvest the schema")
            params["Preset"] = name
            presets.append({"name": name.replace(",", ""), "params": params})
        if len(by_name["Preset"]["options"]) != len(table) + 1:
            sys.exit(f"{display}: Arena lists {len(by_name['Preset']['options']) - 1} presets and "
                     f"Presets.h has {len(table)}: re-harvest the schema")
        # An extra may name a factory row as its "base": it starts from that
        # row's values (as this plugin writes them) and its own params override.
        # So a remix keeps the density, camera and palette the saver ran with,
        # instead of the plugin's generic defaults for everything it doesn't name.
        by_preset = {p["name"]: p["params"] for p in presets}
        for e in extra.get("both", []) + extra.get(display, []):
            params = {}
            if "base" in e:
                if e["base"] not in by_preset:
                    sys.exit(f"{display}: extra {e['name']!r} names base {e['base']!r}, which is not a factory row")
                params = {k: v for k, v in by_preset[e["base"]].items() if k != "Preset"}
            for k, v in e["params"].items():
                if k in keep_for(kind):
                    continue
                params[k] = v
            presets.append({"name": e["name"], "params": params})
        out[display] = {"kind": kind, "uid": uid, "keep": keep_for(kind), "presets": presets}
    return json.dumps(out, indent=2) + "\n"


def main():
    want = build()
    path = ROOT / "presets/arena.json"
    if "--check" in sys.argv[1:]:
        if path.read_text() != want:
            print("presets/arena.json is stale against source/Presets.h: run tools/arena_presets_table.py, "
                  "then arena_presets.py build")
            return 1
        print("   presets/arena.json agrees with source/Presets.h")
        return 0
    path.write_text(want)
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
