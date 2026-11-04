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

    For all users, copy this file to:
    /opt/Autodesk/shared/python/

    For a specific user on Linux, copy this file to:
    /home/<user_name>/flame/python/

    For specific user on Mac, copy this file to:
    /Users/<user_name>/Library/Preferences/Autodesk/flame/python/
"""

import csv
import errno
import fnmatch
import os
import re
import sys

import flame
from PySide6 import QtWidgets

from pyslater_for_flame_window_main import WindowMain

TITLE = 'PySlater for Flame'
VERSION_INFO = (2, 1, 1)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
VERSION_TITLE = f'{TITLE} v{VERSION}'

MESSAGE_PREFIX = '[PYTHON]'

DEFAULT_TEMPLATE = 'templates/default_template_16x9.ttg'
DEFAULT_OUTPUT_TTG = '<Spot Code>_<Duration>_<Title>.ttg'
GSHEET = 'https://docs.google.com/spreadsheets/d/1Sx1WKpJlonNEdL-JeLzsJ6ybL6GxgHXP3RXasoQ8fB4/edit?usp=sharing'
HTML_TEMPLATE = 'templates/template.html'
HTML_FILENAME = 'copy_paster.html'
SETUPS_ROOT = '/opt/Autodesk/project'


class PySlater:
    """Generate slates as TTG files using CSV data.

    Optionally, also generate an HTML to provide spot names using the same data.
    """

    def __init__(self, csv_file, output, dry_run=False, html=True, filter_include=None,
                 filter_exclude=None, force_overwrite=False, message=None,
                 row_header=1, row_exclude=None, row_include=None, skip_existing=False,
                 template_html=None, template_ttg=None):
        """Initialize a PySlater.

        Args:
            csv_file:
                A string representing a CSV file of slate data.
            dry_run:
                A bool for whether or not to acually write files.  A dry_run (true) will
                not write any files.
            filter_include:
                A list of search strings to match which lines to include.
                Example ['*foo*', '*bar*']
            filter_exclude:
                A list of search strings to match which lines to exclude.
                Example ['*foo*', '*bar*']
            force_overwrite:
                A bool for whether on not to overwrite existing TTGs.
            html:
                A bool for whether or not to generate the HTML to aid in naming.
            output:
                A string of the output path for the generated TTGs.  Accepts tokens
                wrapped in <> that match column names in the CSV.
            message:
                A function default to print or instead use this function for messages.
            row_header:
                An integer repesenting the location of the column titles in the CSV.
                Index of 1.
            row_exclude:
                A string of rows to exclude by #. Index of 1. Single and/or a range.
                Example '1,3-17,87'
            row_include:
                A string of rows to include by #. Index of 1. Single and/or a range.
                Example '1,3-17,87'
            skip_existing:
                A bool for whether or not to skip overwriting existing files.
            template_html:
                A string containing an HTML template file to populate with result TTG
                names.
            template_ttg:
                A string containing an TTG template file to populate with data from the
                CSV.
        """
        self.script_path = self.get_script_path()

        # Default Args
        self.csv_file = csv_file
        self.output = self.expand_path(output)  # should this go to argparse?

        # Optional Args
        self.dry_run = dry_run
        self.filter_include = filter_include or []
        self.filter_exclude = filter_exclude or []
        self.force_overwrite = force_overwrite
        self.html = html
        self.message = message or print
        self.row_header = row_header  # index based on 1
        self.row_include = self.expand_row_notation(row_include) if row_include else []
        self.row_exclude = self.expand_row_notation(row_exclude) if row_exclude else []
        self.skip_existing = skip_existing
        self.template_html = template_html or self.get_template_html()
        self.template_ttg = template_ttg

        # Generated Args at self.run()
        self.csv_rows = ()
        self.filepath_pattern = ''
        self.template_ttg_rows = []  # why is this not a tuple too?
        self.template_ttg_keywords = {}

        # Args for each Slate
        self.filepath = ''
        self.reply = ''
        self.row = []
        self.row_number = 0
        self.ttg_replacements = {}

        # HTML Args
        self.template_html_rows = ()
        self.destination_html = ''

        # Results
        self.results = []

    @staticmethod
    def common_path(paths):
        """Returns common parent directory from list of paths.

        Not necessary in Python 3.5 because of os.path.commonpath()
        """
        return os.path.dirname(os.path.commonprefix(paths))

    @staticmethod
    def convert_from_ttg_text(decimal_string):
        """Convert from TTG formatting to string.

        Returns unicode standard string minus the 'Text' at the beginning
        and the <> keyword wrappers
        """
        return ''.join(chr(int(character)) for character in
                       decimal_string.split()[2:-1])

    @staticmethod
    def convert_to_ttg_text(string):
        """Returns TTG style string."""
        return ' '.join(str(ord(character)) for character in list(string))

    @staticmethod
    def filename_no_ext(filepath):
        """Return just filename without extension."""
        return os.path.splitext(os.path.basename(filepath))[0]

    @staticmethod
    def find_ttg_keywords(ttg_file_list):
        """Return dict of line numbers and token replacement values.

        Returns dictionary containing the line number and contents
        for the keywords that are wrapped in greater/less than symbols aka
        angle brackets.  Angle brackets follow Flame convention for tokens.
        60 = <
        62 = >

        NOTE - will return empty dictionary if ttg_file_list is empty list.
        """
        return {line: text for line, text in enumerate(ttg_file_list, 1) if
                text.startswith('Text 60') and text.endswith('62')}

    @staticmethod
    def expand_row_notation(string):
        """Expand sequence notation into a list.

        Expand numbers listed in range notation (1-100) and/or single numbers separated
        by commas (1,3,5) into a single list.

        http://gist.github.com/kgaughan/2491663
        """
        single_frames = set()

        for element in string.split(','):
            parts = [int(x) for x in element.split('-')]
            if len(parts) == 1:
                single_frames.add(parts[0])
            else:
                for frame in range(min(parts), max(parts) + 1):
                    single_frames.add(frame)

        return list(single_frames)

    @staticmethod
    def get_script_path():
        """Returns the path to this script file.

        http://stackoverflow.com/questions/918154/relative-paths-in-python
        """
        return os.path.dirname(os.path.abspath(__file__))

    @staticmethod
    def list_offset(list_of_integers, offset):
        """Offset each entry in a list of integers by a given offset value."""
        return [x + offset for x in list_of_integers]

    @staticmethod
    def makedirs(filepath):
        """Ensure all the directories exist for given filepath.

        Mimics a 'mkdir -p'.
        http://stackoverflow.com/a/600612/119527
        """
        dirpath = os.path.dirname(filepath)

        try:
            os.makedirs(dirpath)
        except OSError as ex:
            # ENOENT is empty filepath
            if ex.errno in (errno.ENOENT, errno.EEXIST):
                pass
            else:
                raise

    @staticmethod
    def tidy_text(text):
        """Returns string that is appropriate for filename usage."""
        # Chop first and last character if a symbol or space.
        chopped = re.sub(r'^[\W_]+|[\W_]+$', '', text)
        # Swap aspect ratios using colons such as 1:1 to 1x1
        swapped = re.sub(r'([1-9]+):([1-9]+[0-9]*)', r'\1x\2', chopped)
        # Santize symbols & whitespace to underscores.
        sanitized = re.sub(r'\W+', '_', swapped)
        # Tidy up duplicate underscores.
        tidy = re.sub(r'(_)\1+', '_', sanitized)

        return tidy

    @staticmethod
    def overwrite_query():
        """Prompt user with decision to overwrite."""
        prompt = ('Overwrite? [y]es / [n]o / [Y]es to All / [N]o to All ')
        valid_responses = ['y', 'n', 'Y', 'N']

        while True:
            try:
                result = raw_input(prompt)  # python 2.7
            except NameError:
                result = input(prompt)

            if result in valid_responses:
                break

        return result

    @staticmethod
    def plural(name, item):
        """Examine an item's length and return the name with an 's' if necessary.

        Used to add a trailing s to a name in an fstring if it should be plural.  Zero
        or multiple will return a trailing s.

        Args:
            name: a string of a name in the singular form
            item: an array of items to count with len()

        Returns:
            A string with the number of items and the name in the correct singular or
            plural form.

            for example: 0 noodles, 1 noodle, 2 noodles
        """
        if len(item) == 0 or len(item) > 1:
            result = f'{len(item)} {name + "s"}'
        if len(item) == 1:
            result = f'1 {name}'
        return result

    def convert_output_tokens(self, path):
        """Convert <> to {}.

        Flame convention for tokens is <>. Python uses {} for string formatting.
        """
        try:
            if not path:  # Catch empty string
                raise ValueError

            path = path.replace('<', '{').replace('>', '}')
            return path
        except ValueError:
            self.message('Output argument cannot be empty!')
            return None

    def expand_path(self, path):
        """Expand shell variables and shorthand such as ~."""
        try:
            return os.path.expandvars(os.path.expanduser(path))
        except AttributeError:
            self.message('Output missing!')
            return None

    def read_ttg_file(self):
        """Return contents of TTG file."""
        try:
            with open(self.template_ttg, encoding='utf-8') as open_file:
                contents = open_file.read().splitlines()
                return contents
        except FileNotFoundError:
            self.message('TTG Template file not found!')
            return []
        except Exception as exception:
            raise exception

    def read_unicode_csv_file(self):
        """Returns a tuple of list data from a csv file passed to it."""
        try:
            with open(self.csv_file, encoding='utf-8', newline='') as open_file:
                csv_reader = csv.reader(open_file)
                unicode_rows = []
                for row in csv_reader:
                    if any(char in entry for char in ('\n', '\r') for entry in row):
                        raise ValueError
                    unicode_rows.append(row)

            return tuple(unicode_rows)

        except OSError:
            self.message('CSV file not found!')
            return ()

        except TypeError:
            self.message('CSV file not found!')
            return ()

        except ValueError:
            # Newlines or carriage returns found inside the CSV row entries.
            self.message('CSV file not valid!')
            return ()

    def get_template_html(self):
        """Return path to default template in default location."""
        return os.path.join(self.script_path, 'templates', 'template.html')

    def get_ttg_keywords(self):
        """Return a dictionary with line numbers and keywords converted to unicode."""
        ttg_keywords = self.find_ttg_keywords(self.template_ttg_rows)
        ttg_keywords_unicode = {index: self.convert_from_ttg_text(raw_string) for
                                index, raw_string in list(ttg_keywords.items())}

        return ttg_keywords_unicode

    def message_row(self, *args):
        """Prints out message and pads the row number."""
        row_num = ['Row', str(self.row_number + 1).zfill(2)]
        divider = ['-']
        message_elements = row_num + divider + list(args)

        self.message(' '.join(list(message_elements)))

    def write_ttg(self):
        """Write out a TTG file line by line and replace tokens with data as it goes.

        TTG File Format lists the length of the line before listing the contents of the
        line.  Example below:

            TextLenth 6
            Text 22 17 27 33 11 15

        Args:
            self.filepath:
                A string of the full destination path and filename.
            self.ttg_replacements:
                A dictionary of replacements and their destination line numbers.
            self.ttg_file_list:
                The template ttg stored a tuple of lines.
            self.template_ttg_keywords:
                Dictionary of the keywords in the template and their line number.
                Example {12:'Title'}
        """
        try:
            with open(self.filepath, 'w', encoding='utf-8') as ttg:
                # Run through TTG template line by line
                for line_number, text in enumerate(self.template_ttg_rows, 1):
                    # If the following line includes a token
                    if line_number + 1 in self.template_ttg_keywords:
                        # Take the following line number, find the keyword associated
                        # with that line, run that keyword through the dictionary of
                        # replacements.
                        try:
                            new_text = self.ttg_replacements[
                                self.template_ttg_keywords[line_number + 1]]
                        # If the token does not exist in the CSV
                        except KeyError:
                            new_text = ''
                        # TTG format precedes the actual text with a TextLength detail
                        new_ttg_text = self.convert_to_ttg_text(new_text)
                        # Write out the line before the token and the following line
                        # that actually contains the token
                        ttg.write('TextLength ' + str(len(new_ttg_text.split())) + '\n')
                        ttg.write('Text ' + new_ttg_text + '\n')
                    elif line_number in self.template_ttg_keywords:
                        continue
                    else:
                        ttg.write(text + '\n')
        except OSError as error:
            self.message('Skipping! Cannot write to this path.')

    def read_html_template(self):
        """Read in HTML template file.  Return tuple of file lines or empty tuple."""
        try:
            with open(self.template_html, encoding='utf-8', newline='') as file:
                self.template_html_rows = file.readlines()
        except OSError:
            self.message('HTML template file not found!')
            self.message(f'Please check {self.template_html} exists.')
            self.template_html_rows = ()

        except TypeError:
            self.message('HTML template file error!')
            self.message(f'Please verify {self.template_html} is not corrupt.')
            self.template_html_rows = ()

    def write_html_page(self, line_number_to_replace, list_of_replacements):
        """Generates HTML page of filenames to copy paste.

        Args:
            line_number_to_replace: Line number to replace with entries in the html
                template.
            list_of_replacements: List of entries to populate on the previous line
                number.
        """
        html_line = """  <button
        data-clipboard-text=\"master_name_goes_here\">master_name_goes_here</button>"""

        if self.template_html_rows:
            with open(self.destination_html, 'w', encoding='utf-8') as destination_file:
                for line_number, line in enumerate(self.template_html_rows, 1):
                    if line_number == line_number_to_replace:
                        for entry in list_of_replacements:
                            destination_file.write(
                                    html_line.replace(
                                        'master_name_goes_here', entry) + '\n')
                    else:
                        destination_file.write(line)

    def run(self):
        """Generate the slates!"""
        self.csv_rows = self.read_unicode_csv_file()
        self.filepath_pattern = self.convert_output_tokens(self.output)
        self.template_ttg_rows = self.read_ttg_file() if self.template_ttg else []
        self.template_ttg_keywords = (self.get_ttg_keywords() if self.template_ttg
                                      else {})

        # Print info for TTG template keywords
        self.message(f'Found {self.plural("keyword", self.template_ttg_keywords)} in ' +
                     f'{self.template_ttg}')
        if self.template_ttg_keywords:
            self.message(', '.join([keyword for _, keyword in
                                    list(self.template_ttg_keywords.items())]))

        # Print info for CSV file
        if self.csv_rows:
            self.message(f'Found {self.plural("row", self.csv_rows)} in ' +
                         f'{self.csv_file}')

        for index, csv_row_data in enumerate(self.csv_rows):
            self.row_number = index
            self.row = csv_row_data

            # Check for empty row
            if all(i == '' for i in self.row):
                self.message_row('Skipping - Empty row')
                continue

            # Skip the header row
            if (self.row_header - 1) == self.row_number:
                self.message_row('Skipping - Header row')
                continue

            # Check for excluded rows
            if (self.row_exclude
                    and self.row_number in self.list_offset(self.row_exclude, -1)):
                self.message_row('Skipping - Row excluded')
                continue

            # Check for included rows
            if (self.row_include
                    and self.row_number not in self.list_offset(self.row_include, -1)):
                self.message_row('Skipping - Row not included')
                continue

            # Assemble replacement entries for output path
            filepath_replacements = {'column': [], 'keyword': {}}

            filepath_replacements['column'] = [None if item == '' else
                                               self.tidy_text(item) for item in
                                               self.row]

            filepath_replacements['keyword'] = {keyword: self.tidy_text(entry) for
                                                keyword, entry in zip(self.csv_rows[0],
                                                                      self.row)
                                                if entry != ''}

            # Check output file path has all necessary entries
            try:
                self.filepath = self.filepath_pattern.format(
                        * filepath_replacements['column'],
                        ** filepath_replacements['keyword'])

            except (IndexError, KeyError):
                self.message_row('Skipping - Could not assemble output path.')
                continue

            # Check output filename against filter exclude
            if (self.filter_exclude
                and True in
                    [fnmatch.fnmatch(self.filepath, arg)
                     for arg in self.filter_exclude]):
                self.message_row(self.filepath, 'matches exclude filter')
                self.message_row('Skipping', self.filepath)
                continue

            # Check output filename against include argument
            if (self.filter_include
                and not any(fnmatch.fnmatch(self.filepath, arg)
                            for arg in self.filter_include)):
                self.message_row(self.filepath, 'does not match include filter')
                self.message_row('Skipping', self.filepath)
                continue

            self.message_row('Proceeding with', self.filename_no_ext(self.filepath))

            # Check for overwrite
            if self.template_ttg_keywords:
                exists = os.path.isfile(self.filepath)

                if exists:
                    self.message_row('Warning!', self.filepath, 'already exists!')

                if exists and self.force_overwrite:
                    pass
                if exists and self.skip_existing:
                    self.message_row('Skipping', self.filepath)
                    continue
                if exists and not self.force_overwrite and not self.skip_existing:
                    self.reply = self.overwrite_query()

                    # Overwrite responses
                    if self.reply and self.reply == 'y':
                        pass
                    if self.reply and self.reply == 'n':
                        self.message_row('Skipping', self.filepath)
                        continue
                    if self.reply and self.reply == 'Y':
                        self.force_overwrite = True
                    if self.reply and self.reply == 'N':
                        self.skip_existing = True
                        continue

            # Start writing out TTGs
            if self.template_ttg_keywords:
                self.message_row('Writing out', self.filepath)

                # Assemble dict using header row for keys and row entries for the
                # replacements
                self.ttg_replacements = dict(zip(self.csv_rows[self.row_header - 1],
                                                 self.csv_rows[self.row_number]))
            if self.template_ttg_keywords and not self.dry_run:
                self.makedirs(self.filepath)  # Make output path if necessary
                self.write_ttg()

            # Append to results
            self.results.append(self.filepath)

        # HTML Copy Paster
        if self.csv_rows and self.html:
            self.destination_html = os.path.join(self.common_path(self.results),
                                                 HTML_FILENAME)
            ttg_filenames = [self.filename_no_ext(i) for i in self.results]

            self.read_html_template()

            if not self.dry_run and self.template_html_rows:
                self.message(' '.join(['Writing out', self.destination_html]))
                self.makedirs(self.destination_html)
                self.write_html_page(40, ttg_filenames)
                self.results.append(self.destination_html)

        self.message('Done!')
        return self.results


class PySlaterFlame:
    """GUI menu for Flame to interact with the PySlater command line tool."""

    def __init__(self, _selection):  # selection is not needed
        """Set intial class attributes for PySlaterFlame."""
        self.message_shell(VERSION_TITLE)
        self.message_shell(f'Script called from {__file__}')

        self.pys = None

        self.cmd_dir = self.get_cmd_dir()

        self.project_name = self.get_project_name()

        self.default_path = self.realpath_join(
            [SETUPS_ROOT, self.project_name, 'text', 'flame'])

        self.ttg_file_path = self.path_join(
            [self.cmd_dir, DEFAULT_TEMPLATE])

        self.parent_window = self.get_flame_main_window()
        self.main_window = WindowMain(VERSION_TITLE, self.parent_window)
        self.main_window.url = GSHEET
        self.main_window.output_pattern = DEFAULT_OUTPUT_TTG
        self.main_window.signal_ok.connect(self.okay_button)
        self.main_window.signal_close.connect(self.close_button)
        self.main_window.signal_url_copy.connect(self.copy_url_to_clipboard)
        self.main_window.signal_csv_copy.connect(self.copy_csv_to_clipboard)
        self.main_window.signal_filter_exclude.connect(self.filter_exclude_btn_toggle)
        self.main_window.signal_filter_include.connect(self.filter_include_btn_toggle)
        self.main_window.signal_template.connect(self.ttg_btn_toggle)
        self.main_window.signal_html.connect(self.html_btn_toggle)
        self.main_window.signal_html_copy.connect(self.copy_html_to_clipboard)
        self.main_window.csv_path = self.default_path
        self.main_window.output_path = self.default_path
        self.main_window.template_path = self.ttg_file_path
        self.main_window.show()

    @staticmethod
    def message_shell(info):
        """Print message to shell window and append global MESSAGE_PREFIX."""
        sys.stdout.write(MESSAGE_PREFIX + ' ' + info + '\n')

    @staticmethod
    def copy_to_clipboard(text):
        """Self explanitory.  Only takes a string."""
        qt_app_instance = QtWidgets.QApplication.instance()
        qt_app_instance.clipboard().setText(text)

    @staticmethod
    def get_cmd_dir():
        """Return string containing path where this module is located."""
        dirpath = os.path.realpath(os.path.dirname(__file__))

        return dirpath

    @staticmethod
    def get_flame_main_window():
        """Return the Flame main window widget."""
        for widget in QtWidgets.QApplication.topLevelWidgets():
            if widget.objectName() == 'CF Main Window':
                return widget
        return None

    @staticmethod
    def get_project_name():
        """Return name of current Autodesk Flame project."""
        project_name = flame.project.current_project.project_name

        return project_name

    @staticmethod
    def path_join(paths):
        """Platform independent joining of folder paths."""
        full_path = os.path.join(*paths)

        return full_path

    @staticmethod
    def realpath_join(paths):
        """Join folder paths and return absolute path."""
        path = os.path.join(*paths)
        real_path = os.path.realpath(path)

        return real_path

    def copy_csv_to_clipboard(self):
        """Copy CSV to clipboard and send message to QWidget."""
        self.copy_to_clipboard(self.main_window.csv_path)
        self.message_window('CSV file path copied to clipboard.')

    def copy_html_to_clipboard(self):
        """Copy HTML to clipboard and send message to QWidget."""
        self.copy_to_clipboard(self.main_window.html_path)
        self.message_window('HTML file path copied to clipboard.')

    def copy_url_to_clipboard(self):
        """Copy speadsheet URL to clipboard and send message to QWidget."""
        self.copy_to_clipboard(self.main_window.url)
        self.message_window('URL copied to clipboard.')

    def filter_exclude_btn_toggle(self):
        """Code to run on Filter Exclude button press.

        Filter exclude and include may not be used together.  If exclude is enabled,
        disable include, or vice versa.
        """
        if not self.main_window.filter_exclude_enabled:
            self.main_window.filter_exclude_enabled = True
            self.main_window.filter_include_checked = False
            self.main_window.filter_include_enabled = False
        else:
            self.main_window.filter_exclude_enabled = False

    def filter_include_btn_toggle(self):
        """Code to run on Filter Include button press.

        Filter exclude and include may not be used together.  If include is enabled,
        disable exclude, or vice versa.
        """
        if not self.main_window.filter_include_enabled:
            self.main_window.filter_include_enabled = True
            self.main_window.filter_exclude_checked = False
            self.main_window.filter_exclude_enabled = False
        else:
            self.main_window.filter_include_enabled = True

    def ttg_btn_toggle(self):
        """Code to run on TTG button press.

        When button widget is enabled, enable corresponding line edit widget and
        store string as attribute.  If disabled, disable corresponding line edit widget
        and clear attribute.
        """
        if self.main_window.template_enabled:
            self.main_window.template_enabled = False
        else:
            self.main_window.template_enabled = True

    def html_btn_toggle(self):
        """Code to run on HTML button press.

        If button is enabled, enable corresponding line edit widget and set empty
        attribute.  If disabled, disable corresponding line edit widget and set
        attribute.
        """
        if self.main_window.html_enabled:
            self.main_window.html_enabled = False
        else:
            self.main_window.html_enabled = True

    def get_filter_exclude(self):
        """Assemble list for filter_exclude attribute if enabled, otherwise empty."""
        if self.main_window.filter_exclude_enabled:
            filter_exclude = [
                item.strip() for item in self.main_window.filter_exclude.split(',')
            ]
        else:
            filter_exclude = []
        return filter_exclude

    def get_filter_include(self):
        """Assemble list for filter_include attribute if enabled, otherwise empty."""
        if self.main_window.filter_include_enabled:
            filter_include = [
                item.strip() for item in self.main_window.filter_include.split(',')
            ]
        else:
            filter_include = []

        return filter_include

    def get_html_template_path(self):
        """Assemble HTML template filepath."""
        return os.path.join(os.path.dirname(__file__), HTML_TEMPLATE)

    def get_ttg_file_path(self):
        """Gets attribute containing path to the TTG if enabled in GUI."""
        return self.main_window.template_path if self.main_window.template_enabled else ''

    def get_output_template(self):
        """Assemble initial output template filepath."""
        return os.path.join(self.main_window.output_path, self.main_window.output_pattern)

    def message_window(self, info):
        """Print message to the bottom section of the QWidget main window."""
        self.main_window.log_append(info)

    def message(self, info):
        """Print message to shell window & QWidget."""
        self.message_shell(info)
        self.message_window(info)

    def update_html_line_edit(self):
        """Retrieve HTML from returned results, display path in main window."""
        if self.main_window.html_enabled:
            self.main_window.html_path = self.pys.results[-1]
        else:
            self.main_window.html_path = ''

    def okay_button(self):
        """Okay button pressed."""
        self.main_window.log_clear()
        self.make_slates()
        self.update_html_line_edit()  # update HTML line if HTML file now exists

    def close_button(self):
        """Close button pressed."""
        self.message_shell('Window closed!')
        self.main_window.close()

    def make_slates(self):
        """Assemble all the attributes and run it."""
        # Run the PySlater class
        self.pys = PySlater(
            csv_file=self.main_window.csv_path,
            filter_include=self.get_filter_include(),
            filter_exclude=self.get_filter_exclude(),
            force_overwrite=True,
            html=self.main_window.html_enabled,
            message=self.message,
            output=self.get_output_template(),
            row_header=1,
            skip_existing=False,
            template_html=self.get_html_template_path(),
            template_ttg=self.get_ttg_file_path()
        )
        self.pys.run()


def get_main_menu_custom_ui_actions():
    """Python hook for Flame Fish menu."""
    return [{'name': 'Slates...',
             'actions': [{'name': 'PySlater for Flame',
                          'execute': PySlaterFlame,
                          'minimumVersion': '2025.0.0.0',
                          }]
           }]
