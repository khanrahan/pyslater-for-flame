"""Window Mixin Module.

Script Version: 1.4.0
URL: http://www.github.com/khanrahan/
Creation Date: 10.28.26
Update Date: 11.04.26

Description:
    This module provides the WindowMixin class for centering windows on the
    primary screen and finding the Flame main window to parent them to.
"""

from PySide6 import QtCore, QtGui, QtWidgets

from pyslater_for_flame_pyflame_colors import PyFlameColors


class WindowMixin:
    """Mixin class providing window centering and parenting functionality.

    Provides shared methods for centering windows on the primary screen and
    for finding the Flame main window, used by multiple window/dialog widget
    classes.
    """

    TEXT_EDIT_STYLESHEET = f"""
            QTextEdit {{
                color: {PyFlameColors.TEXT_PRIMARY};
                background-color: {PyFlameColors.BG_DARKER};
                selection-color: {PyFlameColors.TEXT_BRIGHT};
                selection-background-color: {PyFlameColors.BG_DARKER};
                border: none;
                padding-left: 20px;
                padding-right: 20px;
                font: 12px 'Discreet'}}"""

    _FLAME_MAIN_WINDOW_NAME = 'CF Main Window'
    _TITLE_BAR_HEIGHT = 28

    @staticmethod
    def get_flame_parent() -> QtWidgets.QWidget | None:
        """Get the Flame main window for use as a parent window.

        This is static because the parent is needed before the window using
        it exists.

        Returns:
            The Flame main window if found, otherwise None. QtWidgets can
            accept None as a parent, so returning None is safe.
        """
        for widget in QtWidgets.QApplication.topLevelWidgets():
            if widget.objectName() == WindowMixin._FLAME_MAIN_WINDOW_NAME:
                return widget
        return None

    def _center_window(self) -> None:
        """Center the window on the primary screen.

        Calculates the center position of the primary screen and moves the
        window to that position.

        Note:
            Important to note this is centering the window BEFORE it is shown.
            Until then, the frame does not include the title bar, so the
            content area is positioned with setGeometry() and shifted down by
            half of an approximate _TITLE_BAR_HEIGHT for windows that are not
            frameless.  Title bars are about 28px on macOS and about 30-37px
            on Linux, depending on the window manager.  Positioning the frame
            with move() instead is unreliable on macOS, where dialogs with a
            parent or shown with exec() end up offset by a title bar height
            each.  The full screen geometry is used rather than the available
            geometry because Flame runs fullscreen.
        """
        self.adjustSize()
        rect = self.geometry()
        rect.moveCenter(
            QtGui.QGuiApplication.primaryScreen().geometry().center())
        if not self.windowFlags() & QtCore.Qt.FramelessWindowHint:
            rect.translate(0, self._TITLE_BAR_HEIGHT // 2)
        self.setGeometry(rect)
