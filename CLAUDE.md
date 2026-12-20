# PySlater for Flame

Autodesk Flame plugin (Python 3.11, PySide6) that generates slates from a CSV,
using the `PySlater` class from `../pyslater/`. It follows the layout of
`../continue-folder/` (see the `flame-script-refactor` skill).

v2.X.X wrote TTGs for Text TimelineFX and was limited to Flame 2025, because Text
TimelineFX is deprecated in Flame 2026. v3.X.X writes `.type_node` files for Type
TimelineFX on Flame 2026 and newer, and has no Text.

## Running things

- Tests: `.venv/bin/python -m pytest -q` (`python` is not on PATH).
- Lint: `ruff check .` (ruff is installed globally, not in `.venv`).
- `flame` and the bundled PySide6 only import inside Flame, so
  `pyslater_for_flame.py` and the window and widget modules can't run here with
  the tests. Tests cover only the Flame-free modules; say so when a change touches
  anything they don't import. For a throwaway check, `../pyflame-lib-knhn/.venv`
  has real PySide6 on Python 3.11, run offscreen with `flame` stubbed.

## Layout

All modules sit flat in the repo root, prefixed `pyslater_for_flame_`, because
Flame loads every `.py` from one folder. `templates/` holds the default template
and the HTML page, and must ship with the modules.

- `pyslater_for_flame.py`: entry point and controller (`PySlaterForFlame`), the
  Flame menu hook, and `TITLE` / `VERSION_INFO` constants.
- `_slater`, `_setup_type_node`: exact copies of `pyslater_slater.py` and
  `pyslater_setup_type_node.py` from `pyslater`. They import nothing from each
  other. `_slater` must stay free of Flame and Qt, and is handed a setup. Fix them
  in `pyslater` first, then copy across, along with their tests.
- `_window_main`: `WindowMain`. It emits Qt signals; the controller connects
  them and pushes data through properties.
- `_pyflame_*`, including the `_pyflame_button_mixin` and
  `_pyflame_window_mixin`: copies of pyflame-lib-knhn (`../pyflame-lib-knhn/`)
  with only their imports renamed. Fix them there first, then copy across.

`tests/` has its own `sample_spreadsheet.csv` and `default_template_16x9.type_node`
fixture, copied from `pyslater`, because the tests expect that template's keywords
(Title, Spot Code, Duration, Audio, Date). `test_setup_type_node.py` is copied from
`pyslater` with only its imports and paths changed. `test_slater.py` here
deliberately differs from `pyslater`'s, which still runs on TTG, so don't recopy it.

## Conventions

- Names go from the larger grouping to its modifiers (`filter_include` and
  `filter_exclude`, `WindowMain`).
- Style is set in `pyproject.toml`: single quotes, Google docstrings, code lines
  ≤ 88, docstring lines ≤ 79.
- Rename files with `git mv`, never a plain move.

## Leave as is

- The `pyslater_for_flame.py` module docstring is a fixed Flame script header and
  has a noqa for D205/D212/D415. Don't reformat it.
- The version appears in that header, in `VERSION_INFO` and in `pyproject.toml`.
  Bump all three together, along with `Update Date`. `tests/test_version.py` checks
  they match.
- The log stays a plain `QPlainTextEdit`, because `PyFlameTextEdit` is capped at
  60px high.
- `force_overwrite=True` is deliberate. `PySlater`'s overwrite prompt uses
  `input()`, which would hang Flame.

## Local files

`TEMP.py` is gitignored. The `.type_node.p` and `.type_node.zip` files next to the
template in `templates/` stay untracked. Stage files by name.
