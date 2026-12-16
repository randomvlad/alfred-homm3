# Alfred Heroes of Might & Magic 3 Search Workflow

Search Heroes of Might & Magic 3 artifacts by name, slot, class, effect or combo set, and external dwellings by name, town, unit or unit level. Requires Alfred 6 with the Powerpack.

## Usage

Type `h3`, optionally followed by keywords, and press <kbd>↩</kbd> to open the search panel.

* Type to filter. Words can be partial and in any order, e.g. `dragon ring` or `castle dwelling`.
* <kbd>↑</kbd> <kbd>↓</kbd> <kbd>←</kbd> <kbd>→</kbd> Move through the grid. Details of the selected item are shown on the right.
* Click the global icon in the details to open corresponding wiki page in your browser.
* <kbd>⎋</kbd> Close.

The `h3` keyword can be changed in the workflow's configuration.

## Development

`workflow/` is the Alfred workflow; symlink it into Alfred's `workflows` folder to develop against it. The panel is `workflow/homm3.alfredui`.

* `python3 scripts/build_data.py` regenerates the panel's data. Run it after editing `artifacts.json` or `externalDwellings.json` in `workflow/data`.
* `scripts/package.sh` builds `dist/homm3.alfredworkflow`.
