"""Main Window Module.

This module provides the WindowMain widget class for the main application
interface.
"""

from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from pyslater_for_flame_pyflame_button import PyFlameButton
from pyslater_for_flame_pyflame_label import PyFlameLabel
from pyslater_for_flame_pyflame_line_edit import PyFlameLineEdit
from pyslater_for_flame_pyflame_line_edit_file_browse import (
    PyFlameLineEditFileBrowse,
)
from pyslater_for_flame_pyflame_push_button import PyFlamePushButton
from pyslater_for_flame_pyflame_window_mixin import WindowMixin


class WindowMain(WindowMixin, QtWidgets.QWidget):
    """Main application window for PySlater for Flame.

    This class provides the primary interface for the application, including:
    - Spreadsheet URL and CSV file path, each with a Copy button
    - Type template path
    - Include and Exclude filters
    - Output path and filename pattern
    - HTML page path with a Copy button
    - Ok/Close action buttons and a log of messages

    The window uses Qt signals to communicate user interactions to the
    controller class (PySlaterForFlame), following a view-controller pattern.

    Attributes:
        signal_url_copy: Emitted when the URL Copy button is clicked.
        signal_csv_copy: Emitted when the CSV Copy button is clicked.
        signal_filter_exclude: Emitted when the Exclude button is clicked.
        signal_filter_include: Emitted when the Include button is clicked.
        signal_template: Emitted when the Type Template button is clicked.
        signal_html: Emitted when the HTML button is clicked.
        signal_html_copy: Emitted when the HTML Copy button is clicked.
        signal_ok: Emitted when the Ok button is clicked.
        signal_close: Emitted when the Close button is clicked.
    """
    signal_url_copy = QtCore.Signal()
    signal_csv_copy = QtCore.Signal()
    signal_filter_exclude = QtCore.Signal()
    signal_filter_include = QtCore.Signal()
    signal_template = QtCore.Signal()
    signal_html = QtCore.Signal()
    signal_html_copy = QtCore.Signal()
    signal_ok = QtCore.Signal()
    signal_close = QtCore.Signal()

    _WINDOW_X = 1000
    _WINDOW_Y = 756

    def __init__(
            self,
            title_version: str,
            parent_widget: QtWidgets.QWidget | None = None
    ) -> None:
        """Initialize the main window instance.

        Args:
            title_version: Window title string to display.
            parent_widget: Optional parent Qt widget.

        Note:
            PySide can behave unexpectedly when a parent widget is not
            provided. For example, the WindowMain could get lost behind the
            Flame app window.
        """
        super().__init__(parent=parent_widget)
        self.title_version = title_version
        self._labels = {}
        self._line_edits = {}
        self._buttons = {}
        self._text_edits = {}
        self._layouts = {}
        self._init_window()

    def _init_labels(self) -> None:
        """Initialize all label widgets used in the window."""
        self._labels['input'] = PyFlameLabel('Input', 'underline')
        self._labels['url'] = PyFlameLabel('Spreadsheet URL', 'normal')
        self._labels['csv'] = PyFlameLabel('CSV File', 'normal')
        self._labels['filter'] = PyFlameLabel('Filtering', 'underline')
        self._labels['output'] = PyFlameLabel('Output', 'underline')
        self._labels['output_path'] = PyFlameLabel('Path', 'normal')
        self._labels['output_pattern'] = PyFlameLabel('Pattern', 'normal')
        self._labels['url_text'] = PyFlameLabel('', 'background')
        self._labels['html_path'] = PyFlameLabel('', 'background')

    def _init_line_edits(self) -> None:
        """Initialize all line edit widgets used in the window."""
        self._line_edits['csv_path'] = PyFlameLineEditFileBrowse('*.csv')
        self._line_edits['template_path'] = PyFlameLineEditFileBrowse('*.type_node')

        self._line_edits['filter_include'] = PyFlameLineEdit('')
        self._line_edits['filter_include'].setEnabled(False)
        self._line_edits['filter_exclude'] = PyFlameLineEdit('')
        self._line_edits['filter_exclude'].setEnabled(False)

        self._line_edits['output_path'] = PyFlameLineEditFileBrowse('dir')
        self._line_edits['output_pattern'] = PyFlameLineEdit('')

    def _init_buttons(self) -> None:
        """Initialize all button widgets used in the window."""
        self._buttons['ok'] = PyFlameButton('Ok', button_color='blue')
        self._buttons['ok'].clicked.connect(self._on_ok_clicked)
        self._buttons['close'] = PyFlameButton('Close')
        self._buttons['close'].clicked.connect(self._on_close_clicked)
        self._buttons['url_copy'] = PyFlameButton('Copy')
        self._buttons['url_copy'].clicked.connect(self._on_url_copy_clicked)
        self._buttons['csv_copy'] = PyFlameButton('Copy')
        self._buttons['csv_copy'].clicked.connect(self._on_csv_copy_clicked)
        self._buttons['html_copy'] = PyFlameButton('Copy')
        self._buttons['html_copy'].clicked.connect(self._on_html_copy_clicked)

        self._buttons['filter_exclude'] = PyFlamePushButton('Exclude', False)
        self._buttons['filter_exclude'].clicked.connect(
            self._on_filter_exclude_clicked)
        self._buttons['filter_include'] = PyFlamePushButton('Include', False)
        self._buttons['filter_include'].clicked.connect(
            self._on_filter_include_clicked)

        self._buttons['template'] = PyFlamePushButton('Type Template', True)
        self._buttons['template'].clicked.connect(self._on_template_clicked)
        self._buttons['html'] = PyFlamePushButton('HTML', True)
        self._buttons['html'].clicked.connect(self._on_html_clicked)

    def _on_ok_clicked(self) -> None:
        """Emit signal_ok; ignore the checked state clicked emits."""
        self.signal_ok.emit()

    def _on_close_clicked(self) -> None:
        """Emit signal_close; ignore the checked state clicked emits."""
        self.signal_close.emit()

    def _on_url_copy_clicked(self) -> None:
        """Emit signal_url_copy; ignore the checked state clicked emits."""
        self.signal_url_copy.emit()

    def _on_csv_copy_clicked(self) -> None:
        """Emit signal_csv_copy; ignore the checked state clicked emits."""
        self.signal_csv_copy.emit()

    def _on_html_copy_clicked(self) -> None:
        """Emit signal_html_copy; ignore the checked state clicked emits."""
        self.signal_html_copy.emit()

    def _on_filter_exclude_clicked(self) -> None:
        """Emit signal_filter_exclude; drop the checked state."""
        self.signal_filter_exclude.emit()

    def _on_filter_include_clicked(self) -> None:
        """Emit signal_filter_include; drop the checked state."""
        self.signal_filter_include.emit()

    def _on_template_clicked(self) -> None:
        """Emit signal_template; ignore the checked state clicked emits."""
        self.signal_template.emit()

    def _on_html_clicked(self) -> None:
        """Emit signal_html; ignore the checked state clicked emits."""
        self.signal_html.emit()

    def _init_text_edits(self) -> None:
        """Initialize the read-only log of messages.

        PyFlameTextEdit is capped at 60px high, so use the plain widget.
        """
        self._text_edits['log'] = QtWidgets.QPlainTextEdit()
        self._text_edits['log'].setFont('Monospace')
        self._text_edits['log'].setReadOnly(True)

    def _init_layouts(self) -> None:
        """Initialize and configure all layout managers for the window."""
        self._layouts['grid_input'] = QtWidgets.QGridLayout()
        self._layouts['grid_input'].setVerticalSpacing(10)
        self._layouts['grid_input'].setHorizontalSpacing(10)
        self._layouts['grid_input'].addWidget(self._labels['input'], 0, 0, 1, 3)
        self._layouts['grid_input'].addWidget(self._labels['url'], 1, 0)
        self._layouts['grid_input'].addWidget(self._labels['url_text'], 1, 1)
        self._layouts['grid_input'].addWidget(self._buttons['url_copy'], 1, 2)
        self._layouts['grid_input'].addWidget(self._labels['csv'], 2, 0)
        self._layouts['grid_input'].addWidget(
            self._line_edits['csv_path'], 2, 1)
        self._layouts['grid_input'].addWidget(self._buttons['csv_copy'], 2, 2)
        self._layouts['grid_input'].addWidget(self._buttons['template'], 3, 0)
        self._layouts['grid_input'].addWidget(
            self._line_edits['template_path'], 3, 1)

        self._layouts['grid_filter'] = QtWidgets.QGridLayout()
        self._layouts['grid_filter'].setVerticalSpacing(10)
        self._layouts['grid_filter'].setHorizontalSpacing(10)
        self._layouts['grid_filter'].addWidget(
            self._labels['filter'], 0, 0, 1, 3)
        self._layouts['grid_filter'].addWidget(
            self._buttons['filter_include'], 1, 0)
        self._layouts['grid_filter'].addWidget(
            self._line_edits['filter_include'], 1, 1)
        self._layouts['grid_filter'].addWidget(
            self._buttons['filter_exclude'], 2, 0)
        self._layouts['grid_filter'].addWidget(
            self._line_edits['filter_exclude'], 2, 1)
        # match the copy buttons
        self._layouts['grid_filter'].setColumnMinimumWidth(2, 150)

        self._layouts['grid_output'] = QtWidgets.QGridLayout()
        self._layouts['grid_output'].setVerticalSpacing(10)
        self._layouts['grid_output'].setHorizontalSpacing(10)
        self._layouts['grid_output'].addWidget(
            self._labels['output'], 0, 0, 1, 3)
        self._layouts['grid_output'].addWidget(
            self._labels['output_path'], 1, 0)
        self._layouts['grid_output'].addWidget(
            self._line_edits['output_path'], 1, 1)
        self._layouts['grid_output'].addWidget(
            self._labels['output_pattern'], 2, 0)
        self._layouts['grid_output'].addWidget(
            self._line_edits['output_pattern'], 2, 1)
        self._layouts['grid_output'].addWidget(self._buttons['html'], 3, 0)
        self._layouts['grid_output'].addWidget(
            self._labels['html_path'], 3, 1)
        self._layouts['grid_output'].addWidget(
            self._buttons['html_copy'], 3, 2)

        self._layouts['hbox'] = QtWidgets.QHBoxLayout()
        self._layouts['hbox'].addStretch(1)
        self._layouts['hbox'].addWidget(self._buttons['close'])
        self._layouts['hbox'].addWidget(self._buttons['ok'])

        self._layouts['vbox'] = QtWidgets.QVBoxLayout()
        self._layouts['vbox'].setContentsMargins(20, 20, 20, 20)
        self._layouts['vbox'].addLayout(self._layouts['grid_input'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['grid_filter'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['grid_output'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['hbox'])
        self._layouts['vbox'].addSpacing(10)
        self._layouts['vbox'].addWidget(self._text_edits['log'])

    def _init_window(self) -> None:
        """Build and configure the complete window interface."""
        self.setMinimumSize(self._WINDOW_X, self._WINDOW_Y)
        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle(self.title_version)

        # Mac needs this to close the window
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)

        # Keeps on top of Flame but not other windows
        self.setWindowFlags(QtCore.Qt.Tool)

        # Widgets
        self._init_labels()
        self._init_line_edits()
        self._init_buttons()
        self._init_text_edits()

        # Layouts
        self._init_layouts()
        self.setLayout(self._layouts['vbox'])
        self._center_window()

    def log_append(self, text: str) -> None:
        """Append a line to the log at the bottom of the window.

        Args:
            text: Message to add.
        """
        self._text_edits['log'].appendPlainText(text)

    def log_clear(self) -> None:
        """Clear the log at the bottom of the window."""
        self._text_edits['log'].clear()

    @property
    def url(self) -> str:
        """The spreadsheet URL. Can be set."""
        return self._labels['url_text'].text()

    @url.setter
    def url(self, string: str) -> None:
        self._labels['url_text'].setText(string)

    @property
    def csv_path(self) -> str:
        """The CSV file path. Can be set."""
        return self._line_edits['csv_path'].text()

    @csv_path.setter
    def csv_path(self, string: str) -> None:
        self._line_edits['csv_path'].setText(string)

    @property
    def template_path(self) -> str:
        """The Type template path. Can be set."""
        return self._line_edits['template_path'].text()

    @template_path.setter
    def template_path(self, string: str) -> None:
        self._line_edits['template_path'].setText(string)

    @property
    def template_enabled(self) -> bool:
        """Whether the Type template path field is enabled. Can be set."""
        return self._line_edits['template_path'].isEnabled()

    @template_enabled.setter
    def template_enabled(self, boolean: bool) -> None:
        self._line_edits['template_path'].setEnabled(boolean)

    @property
    def filter_include(self) -> str:
        """The Include filter text. Can be set."""
        return self._line_edits['filter_include'].text()

    @filter_include.setter
    def filter_include(self, string: str) -> None:
        self._line_edits['filter_include'].setText(string)

    @property
    def filter_include_enabled(self) -> bool:
        """Whether the Include filter field is enabled. Can be set."""
        return self._line_edits['filter_include'].isEnabled()

    @filter_include_enabled.setter
    def filter_include_enabled(self, boolean: bool) -> None:
        self._line_edits['filter_include'].setEnabled(boolean)

    @property
    def filter_include_checked(self) -> bool:
        """Whether the Include button is checked. Can be set."""
        return self._buttons['filter_include'].isChecked()

    @filter_include_checked.setter
    def filter_include_checked(self, boolean: bool) -> None:
        self._buttons['filter_include'].setChecked(boolean)

    @property
    def filter_exclude(self) -> str:
        """The Exclude filter text. Can be set."""
        return self._line_edits['filter_exclude'].text()

    @filter_exclude.setter
    def filter_exclude(self, string: str) -> None:
        self._line_edits['filter_exclude'].setText(string)

    @property
    def filter_exclude_enabled(self) -> bool:
        """Whether the Exclude filter field is enabled. Can be set."""
        return self._line_edits['filter_exclude'].isEnabled()

    @filter_exclude_enabled.setter
    def filter_exclude_enabled(self, boolean: bool) -> None:
        self._line_edits['filter_exclude'].setEnabled(boolean)

    @property
    def filter_exclude_checked(self) -> bool:
        """Whether the Exclude button is checked. Can be set."""
        return self._buttons['filter_exclude'].isChecked()

    @filter_exclude_checked.setter
    def filter_exclude_checked(self, boolean: bool) -> None:
        self._buttons['filter_exclude'].setChecked(boolean)

    @property
    def output_path(self) -> str:
        """The output folder path. Can be set."""
        return self._line_edits['output_path'].text()

    @output_path.setter
    def output_path(self, string: str) -> None:
        self._line_edits['output_path'].setText(string)

    @property
    def output_pattern(self) -> str:
        """The output filename pattern. Can be set."""
        return self._line_edits['output_pattern'].text()

    @output_pattern.setter
    def output_pattern(self, string: str) -> None:
        self._line_edits['output_pattern'].setText(string)

    @property
    def html_path(self) -> str:
        """The HTML page path shown. Can be set."""
        return self._labels['html_path'].text()

    @html_path.setter
    def html_path(self, string: str) -> None:
        self._labels['html_path'].setText(string)

    @property
    def html_enabled(self) -> bool:
        """Whether the HTML page path is enabled. Can be set."""
        return self._labels['html_path'].isEnabled()

    @html_enabled.setter
    def html_enabled(self, boolean: bool) -> None:
        self._labels['html_path'].setEnabled(boolean)
