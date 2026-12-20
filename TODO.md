# TODO

## Test in Flame

Nothing has been run in Flame yet.

v3.X.X on Flame 2026:

- The menu appears, and the window looks right.
- The Browse fields open and filter on `*.csv` and `*.type_node`.
- A generated `.type_node` loads as a Type TimelineFX and looks right. The template
  was saved in March 2025 (Version 21.02), so its age could be a factor if anything
  looks off.
- A blanked token, written as `<Text> </Text>`, loads properly.
- A non-ASCII CSV value keeps its accents in the filename (`Café_Noël_2026`). Check
  whether `apply-type-timeline-fx-to-segments` needs ASCII paths for `load_setup`. Any
  fix starts in `pyslater`.

v2.X.X on Flame 2025:

- The menu appears on Flame 2025 and is hidden on Flame 2026, from `maximumVersion`
  `2025.9.9.9`.
- The window, the Browse fields and the generated TTGs work.

## Templates

- Save 1x1, 4x5, 9x16 and a fresh 16x9 Type template from Flame 2026. Only the March
  2025 16x9 ships now.
- Decide whether to track `default_template_16x9.type_node.p` and `.zip`, or delete
  them. They are untracked and left out of releases.

## Docs

- Retake `screenshot.png`. It shows v2.0.0, with the TTG Template button and `.ttg`
  paths.
- Check whether the Logik forum post and the Google Sheet linked from the README and
  the window still fit the Type workflow.
- `pyproject.toml` says `# Flame 2025 uses Python 3.11`. Confirm Flame 2026's Python
  version, then update the comment and `requires-python` if needed.

## Library

- Copy the modules from `pyflame-lib-knhn` v2.0.0 once it is released. The copies here
  are from v1.4.0. This script doesn't use the renamed slider setters.

## Branches

- `feature-type-support` is superseded by `SetupTypeNode`. `feature-flame-browser` holds
  a WIP commit. Decide whether to keep them.
