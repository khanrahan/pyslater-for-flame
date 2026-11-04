"""
Script Name: PySlater for Flame
Written By: Kieran Hanrahan

Script Version: 2.1.1
Flame Version: 2025

URL: http://github.com/khanrahan/pyslater-for-flame

Creation Date: 10.19.23
Update Date: 10.03.25

Description:

    Menu for using PySlater class from within the Flame application.

Menus:

    Flame Menu (the fish) > Slates... > PySlater for Flame

To Install:

    Copy the whole pyslater-for-flame-#.#.#/ folder.

    For all users, copy the folder to:
    /opt/Autodesk/shared/python/

    For a specific user on Linux, copy the folder to:
    /home/<user_name>/flame/python/

    For specific user on Mac, copy the folder to:
    /Users/<user_name>/Library/Preferences/Autodesk/flame/python/
"""  # noqa: D205, D212, D415

from __future__ import annotations

import os
from typing import Any

import flame
from PySide6 import QtWidgets

from pyslater_for_flame_setup_text_node import SetupTextNode
from pyslater_for_flame_slater import PySlater
from pyslater_for_flame_window_main import WindowMain

TITLE = 'PySlater for Flame'
VERSION_INFO = (2, 1, 1)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
TITLE_VERSION = f'{TITLE} v{VERSION}'

MESSAGE_PREFIX = '[PYTHON]'

DEFAULT_TEMPLATE = 'templates/default_template_16x9.ttg'
DEFAULT_OUTPUT_TTG = '<Spot Code>_<Duration>_<Title>.ttg'
GSHEET = (
    'https://docs.google.com/spreadsheets/d/'
    '1Sx1WKpJlonNEdL-JeLzsJ6ybL6GxgHXP3RXasoQ8fB4/edit?usp=sharing'
)
HTML_TEMPLATE = 'templates/template.html'
SETUPS_ROOT = '/opt/Autodesk/project'


class PySlaterForFlame:
    """GUI menu for Flame to interact with the PySlater class."""

    def __init__(self, _selection: tuple[object, ...]) -> None:
        """Set up the main window and show it.

        Args:
            _selection: Passed along by the Flame app, but not needed.
        """
        self._message_shell(TITLE_VERSION)
        self._message_shell(f'Script called from {__file__}')

        self._pys: PySlater | None = None
        self._script_dir = os.path.realpath(os.path.dirname(__file__))

        project_name = flame.project.current_project.project_name
        path_default = os.path.realpath(
            os.path.join(SETUPS_ROOT, project_name, 'text', 'flame'))

        # Windows
        self._windows = {
            'parent': WindowMain.get_flame_parent(),
            'main': None,
        }
        self._windows['main'] = WindowMain(
            TITLE_VERSION, self._windows['parent'])
        self._windows['main'].url = GSHEET
        self._windows['main'].csv_path = path_default
        self._windows['main'].template_path = os.path.join(
            self._script_dir, DEFAULT_TEMPLATE)
        self._windows['main'].output_path = path_default
        self._windows['main'].output_pattern = DEFAULT_OUTPUT_TTG

        # Window signals
        self._windows['main'].signal_url_copy.connect(self._on_url_copy)
        self._windows['main'].signal_csv_copy.connect(self._on_csv_copy)
        self._windows['main'].signal_filter_exclude.connect(
            self._on_filter_exclude)
        self._windows['main'].signal_filter_include.connect(
            self._on_filter_include)
        self._windows['main'].signal_template.connect(self._on_template)
        self._windows['main'].signal_html.connect(self._on_html)
        self._windows['main'].signal_html_copy.connect(self._on_html_copy)
        self._windows['main'].signal_ok.connect(self._on_ok_clicked)
        self._windows['main'].signal_close.connect(self._on_close_clicked)

        self._windows['main'].show()

    @staticmethod
    def _message_shell(text: str) -> None:
        """Print message to shell window, prefixed with MESSAGE_PREFIX.

        Args:
            text: Message to print.
        """
        print(MESSAGE_PREFIX, text)

    def _message_window(self, text: str) -> None:
        """Add message to the log at the bottom of the main window.

        Args:
            text: Message to add.
        """
        self._windows['main'].log_append(text)

    def _message(self, text: str) -> None:
        """Print message to shell window and the main window.

        Args:
            text: Message to print.
        """
        self._message_shell(text)
        self._message_window(text)

    @staticmethod
    def _copy_to_clipboard(text: str) -> None:
        """Put text on the clipboard.

        Args:
            text: String to copy.
        """
        QtWidgets.QApplication.instance().clipboard().setText(text)

    def _on_url_copy(self) -> None:
        """Copy spreadsheet URL to clipboard and message the main window."""
        self._copy_to_clipboard(self._windows['main'].url)
        self._message_window('URL copied to clipboard.')

    def _on_csv_copy(self) -> None:
        """Copy CSV path to clipboard and message the main window."""
        self._copy_to_clipboard(self._windows['main'].csv_path)
        self._message_window('CSV file path copied to clipboard.')

    def _on_html_copy(self) -> None:
        """Copy HTML path to clipboard and message the main window."""
        self._copy_to_clipboard(self._windows['main'].html_path)
        self._message_window('HTML file path copied to clipboard.')

    def _on_filter_exclude(self) -> None:
        """Handle Exclude button press.

        Exclude and Include may not be used together.  If Exclude is enabled,
        disable Include.
        """
        main = self._windows['main']
        if not main.filter_exclude_enabled:
            main.filter_exclude_enabled = True
            main.filter_include_checked = False
            main.filter_include_enabled = False
        else:
            main.filter_exclude_enabled = False

    def _on_filter_include(self) -> None:
        """Handle Include button press.

        Exclude and Include may not be used together.  If Include is enabled,
        disable Exclude.
        """
        main = self._windows['main']
        if not main.filter_include_enabled:
            main.filter_include_enabled = True
            main.filter_exclude_checked = False
            main.filter_exclude_enabled = False
        else:
            main.filter_include_enabled = True

    def _on_template(self) -> None:
        """Handle TTG Template button press; toggle the path field."""
        main = self._windows['main']
        main.template_enabled = not main.template_enabled

    def _on_html(self) -> None:
        """Handle HTML button press; toggle the path field."""
        main = self._windows['main']
        main.html_enabled = not main.html_enabled

    @staticmethod
    def _split_filter(text: str) -> list[str]:
        """Split comma separated filter text into stripped search strings.

        Args:
            text: Filter text such as '*foo*, *bar*'.

        Returns:
            Each search string with surrounding whitespace removed.
        """
        return [item.strip() for item in text.split(',')]

    def _filter_exclude(self) -> list[str]:
        """Return Exclude search strings if enabled, otherwise empty."""
        main = self._windows['main']
        if main.filter_exclude_enabled:
            return self._split_filter(main.filter_exclude)
        return []

    def _filter_include(self) -> list[str]:
        """Return Include search strings if enabled, otherwise empty."""
        main = self._windows['main']
        if main.filter_include_enabled:
            return self._split_filter(main.filter_include)
        return []

    def _update_html_path(self) -> None:
        """Show the HTML path from the results, or nothing if disabled."""
        main = self._windows['main']
        if main.html_enabled:
            main.html_path = self._pys.results[-1]
        else:
            main.html_path = ''

    def _make_slates(self) -> None:
        """Assemble all the arguments and run PySlater."""
        main = self._windows['main']
        setup = SetupTextNode(main.template_path) if main.template_enabled else None
        self._pys = PySlater(
            csv_file=main.csv_path,
            filter_include=self._filter_include(),
            filter_exclude=self._filter_exclude(),
            force_overwrite=True,
            html=main.html_enabled,
            message=self._message,
            output=os.path.join(main.output_path, main.output_pattern),
            row_header=1,
            setup=setup,
            skip_existing=False,
            template_html=os.path.join(self._script_dir, HTML_TEMPLATE),
        )
        self._pys.run()

    def _on_ok_clicked(self) -> None:
        """Handle Ok button press; make the slates and show the HTML path."""
        self._windows['main'].log_clear()
        self._make_slates()
        self._update_html_path()

    def _on_close_clicked(self) -> None:
        """Handle Close button press."""
        self._message_shell('Window closed!')
        self._windows['main'].close()


def get_main_menu_custom_ui_actions() -> list[dict[str, Any]]:
    """Add menu item to the Flame main menu, the fish."""
    menu_name = 'Slates...'
    action = {
        'name': 'PySlater for Flame',
        'execute': PySlaterForFlame,
        'minimumVersion': '2025.0.0.0',
        'maximumVersion': '2025.9.9.9',
    }
    menu = {'name': menu_name, 'actions': [action]}
    return [menu]
