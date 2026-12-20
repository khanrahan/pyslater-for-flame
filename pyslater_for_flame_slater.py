"""Generate slates from CSV data using any setup that can read and write."""

import csv
import fnmatch
import os
import re
from collections.abc import Callable, Sized
from typing import Protocol

OUTPUT_TOKEN = re.compile(r'<([^<>]+)>')
HTML_FILENAME = 'copy_paster.html'
HTML_INSERT_LINE = 40  # Line of the HTML template where the buttons go.
HTML_PLACEHOLDER = 'master_name_goes_here'
HTML_LINE = (
    '  <button\n'
    f'        data-clipboard-text="{HTML_PLACEHOLDER}">{HTML_PLACEHOLDER}</button>'
)
TEMPLATE_HTML = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'templates', 'template.html'
)


class Setup(Protocol):
    """A template file that can be read and written out with replacements."""

    path: str

    @property
    def keywords(self) -> list[str]:
        """Keyword names in file order, empty until read() is called."""
        ...

    def read(self) -> None:
        """Read the template file.  Raises OSError if it cannot be read."""
        ...

    def write(self, filepath: str, replacements: dict[str, str]) -> None:
        """Write a file.  Raises OSError if it cannot be written."""
        ...


class PySlater:
    """Generate slates using CSV data and a setup as the template.

    Optionally, also generate an HTML page of spot names using the same data.

    Attributes:
        destination_html: Path of the HTML page, '' unless run() wrote it.
        results: Paths of the slates and HTML page, filled in by run().
    """

    def __init__(
        self,
        csv_file: str,
        output: str,
        dry_run: bool = False,
        html: bool = True,
        filter_include: list[str] | None = None,
        filter_exclude: list[str] | None = None,
        force_overwrite: bool = False,
        message: Callable[[str], None] | None = None,
        row_header: int = 1,
        row_exclude: str | None = None,
        row_include: str | None = None,
        setup: Setup | None = None,
        skip_existing: bool = False,
        template_html: str | None = None,
    ) -> None:
        """Initialize a PySlater.

        Args:
            csv_file: Path of a CSV file of slate data.
            output: Output path for the generated slates.  Accepts tokens
                wrapped in <> that match column names in the CSV.
            dry_run: If true, do not actually write any files.
            html: Whether or not to generate the HTML to aid in naming.
            filter_include: Search strings to match which output paths to
                include.  Example ['*foo*', '*bar*']
            filter_exclude: Search strings to match which output paths to
                exclude.  Example ['*foo*', '*bar*']  Empty strings in either
                filter are ignored.
            force_overwrite: Whether or not to overwrite existing files.
            message: Function to send messages to instead of print.
            row_header: Row number of the column titles in the CSV.  Index of
                1.
            row_exclude: Rows to exclude by #. Index of 1. Single and/or a
                range.  Example '1,3-17,87'
            row_include: Rows to include by #. Index of 1. Single and/or a
                range.  Example '1,3-17,87'
            setup: The template to populate with data from the CSV.
            skip_existing: Whether or not to skip overwriting existing files.
            template_html: Path of an HTML template file to populate with the
                names of the slates.
        """
        self._message = message or print
        self._csv_file = csv_file
        self._output = os.path.expandvars(os.path.expanduser(output or ''))
        self._dry_run = dry_run
        self._filter_include = [item for item in filter_include or [] if item]
        self._filter_exclude = [item for item in filter_exclude or [] if item]
        self._force_overwrite = force_overwrite
        self._html = html
        self._row_header = row_header
        self._row_exclude = self._row_indexes(row_exclude)
        self._row_include = self._row_indexes(row_include)
        self._setup = setup
        self._skip_existing = skip_existing
        self._template_html = template_html or TEMPLATE_HTML

        self.destination_html = ''
        self.results: list[str] = []

    @staticmethod
    def _common_path(paths: list[str]) -> str:
        """Return the common parent directory of a list of paths."""
        return os.path.commonpath([os.path.dirname(path) for path in paths])

    @staticmethod
    def _filename_no_ext(filepath: str) -> str:
        """Return just the filename without the extension."""
        return os.path.splitext(os.path.basename(filepath))[0]

    @staticmethod
    def expand_row_notation(string: str) -> list[int]:
        """Expand sequence notation into a list.

        Expand numbers listed in range notation (1-100) and/or single numbers
        separated by commas (1,3,5) into a single list.

        http://gist.github.com/kgaughan/2491663

        Args:
            string: Numbers and ranges such as '1,3-17,87'.

        Returns:
            Each number once, in no particular order.
        """
        numbers: set[int] = set()

        for element in string.split(','):
            parts = [int(part) for part in element.split('-')]
            numbers.update(range(min(parts), max(parts) + 1))

        return list(numbers)

    @staticmethod
    def _make_dirs(filepath: str) -> None:
        """Ensure the directories exist for the given filepath."""
        dirname = os.path.dirname(filepath)

        if dirname:
            os.makedirs(dirname, exist_ok=True)

    @staticmethod
    def _overwrite_query() -> str:
        """Prompt the user for a decision to overwrite.

        Returns:
            One of 'y', 'n', 'Y' or 'N'.
        """
        prompt = 'Overwrite? [y]es / [n]o / [Y]es to All / [N]o to All '

        while True:
            reply = input(prompt)

            if reply in ('y', 'n', 'Y', 'N'):
                return reply

    @staticmethod
    def _plural(name: str, items: Sized) -> str:
        """Return the number of items and the name, plural if necessary.

        Args:
            name: A name in the singular form.
            items: Anything with a length.

        Returns:
            For example: 0 noodles, 1 noodle, 2 noodles
        """
        count = len(items)
        return f'{count} {name}' if count == 1 else f'{count} {name}s'

    @staticmethod
    def tidy_text(text: str) -> str:
        """Return a string that is appropriate for filename usage."""
        # Chop first and last character if a symbol or space.
        chopped = re.sub(r'^[\W_]+|[\W_]+$', '', text)
        # Swap aspect ratios using colons such as 1:1 to 1x1
        swapped = re.sub(r'([1-9]\d*):([1-9]\d*)', r'\1x\2', chopped)
        # Santize symbols & whitespace to underscores.
        sanitized = re.sub(r'\W+', '_', swapped)
        # Tidy up duplicate underscores.
        return re.sub(r'(_)\1+', '_', sanitized)

    @classmethod
    def _row_indexes(cls, rows: str | None) -> set[int]:
        """Convert row numbers with an index of 1 to row indexes of 0."""
        if not rows:
            return set()
        return {number - 1 for number in cls.expand_row_notation(rows)}

    def run(self) -> list[str]:
        """Generate the slates and optionally the HTML page.

        Returns:
            The paths of the slates and the HTML page, if written.
        """
        if not self._output:
            self._message('Output argument cannot be empty!')
            return self.results

        csv_rows = self._read_csv()
        keywords = self._read_setup()

        if csv_rows:
            self._message(f'Found {self._plural("row", csv_rows)} in {self._csv_file}')

        row_header = self._row_header - 1
        header = csv_rows[row_header] if row_header < len(csv_rows) else []

        for index, row in enumerate(csv_rows):
            filepath = self._run_row(index, row, header, keywords)
            if filepath:
                self.results.append(filepath)

        if csv_rows and self._html:
            self._run_html()

        self._message('Done!')
        return self.results

    def _run_row(
        self,
        index: int,
        row: list[str],
        header: list[str],
        keywords: list[str],
    ) -> str | None:
        """Process one CSV row, writing a slate if there is a setup.

        Args:
            index: Index of the row, starting at 0.
            row: The entries of the row.
            header: The column titles.
            keywords: The keywords of the setup.

        Returns:
            The output path of the slate, or None if the row was skipped.
        """
        reason = self._row_skip_reason(index, row)
        if reason:
            self._message_row(index, reason)
            return None

        filepath = self._assemble_filepath(header, row)
        if filepath is None:
            self._message_row(index, 'Skipping - Could not assemble output path.')
            return None

        reason = self._filter_skip_reason(filepath)
        if reason:
            self._message_row(index, filepath, reason)
            self._message_row(index, 'Skipping', filepath)
            return None

        name = self._filename_no_ext(filepath)
        self._message_row(index, 'Proceeding with', name)

        if keywords:
            if not self._may_write(index, filepath):
                return None

            self._message_row(index, 'Writing out', filepath)
            replacements = dict(zip(header, row, strict=False))
            if not self._dry_run and not self._write_slate(
                index, filepath, replacements
            ):
                return None

        return filepath

    def _row_skip_reason(self, index: int, row: list[str]) -> str:
        """Return the reason a row is skipped, or '' if it is not."""
        if all(entry == '' for entry in row):
            return 'Skipping - Empty row'
        if index == self._row_header - 1:
            return 'Skipping - Header row'
        if self._row_exclude and index in self._row_exclude:
            return 'Skipping - Row excluded'
        if self._row_include and index not in self._row_include:
            return 'Skipping - Row not included'
        return ''

    def _filter_skip_reason(self, filepath: str) -> str:
        """Return the reason a filepath is filtered out, or '' if it is not."""
        if self._filter_exclude and any(
            fnmatch.fnmatch(filepath, pattern) for pattern in self._filter_exclude
        ):
            return 'matches exclude filter'
        if self._filter_include and not any(
            fnmatch.fnmatch(filepath, pattern) for pattern in self._filter_include
        ):
            return 'does not match include filter'
        return ''

    def _assemble_filepath(self, header: list[str], row: list[str]) -> str | None:
        """Fill in the output path with the entries of a row.

        Tokens can refer to a column by number or by the title in the header.
        Everything else in the output path is left as it is.

        Args:
            header: The column titles.
            row: The entries of the row.

        Returns:
            The output path, or None if a token has no entry.
        """
        titles = dict(zip(header, row, strict=False))

        def replace(match: re.Match[str]) -> str:
            token = match.group(1)
            if token.isdecimal() and int(token) < len(row):
                entry = row[int(token)]
            else:
                entry = titles.get(token)
            if not entry:
                raise LookupError(token)
            return self.tidy_text(entry)

        try:
            return OUTPUT_TOKEN.sub(replace, self._output)
        except LookupError:
            return None

    def _may_write(self, index: int, filepath: str) -> bool:
        """Decide whether to write a slate, asking about existing files.

        A reply of Y or N is remembered for the rest of the rows.
        """
        if not os.path.isfile(filepath):
            return True

        self._message_row(index, 'Warning!', filepath, 'already exists!')

        if self._skip_existing:
            self._message_row(index, 'Skipping', filepath)
            return False
        if self._force_overwrite:
            return True

        reply = self._overwrite_query()
        if reply == 'Y':
            self._force_overwrite = True
        if reply == 'N':
            self._skip_existing = True
            return False
        if reply == 'n':
            self._message_row(index, 'Skipping', filepath)
            return False
        return True

    def _write_slate(
        self, index: int, filepath: str, replacements: dict[str, str]
    ) -> bool:
        """Write a slate, making the folders first if necessary.

        Returns:
            Whether the slate was written.
        """
        try:
            self._make_dirs(filepath)
            self._setup.write(filepath, replacements)
        except OSError:
            self._message_row(index, 'Skipping! Cannot write to this path.')
            return False
        return True

    def _run_html(self) -> None:
        """Write the HTML page of the slate names, if there is a template."""
        if not self.results:
            self._message('Skipping HTML - no slates.')
            return

        destination = os.path.join(self._common_path(self.results), HTML_FILENAME)
        names = [self._filename_no_ext(result) for result in self.results]
        template_rows = self._read_html_template()

        if not self._dry_run and template_rows:
            self._message(f'Writing out {destination}')
            try:
                self._make_dirs(destination)
                self._write_html(destination, template_rows, names)
            except OSError:
                self._message('Skipping! Cannot write to this path.')
                return
            self.destination_html = destination
            self.results.append(destination)

    @staticmethod
    def _write_html(
        destination: str, template_rows: list[str], names: list[str]
    ) -> None:
        """Write the HTML page of names to copy and paste.

        Args:
            destination: Path of the HTML page to write.
            template_rows: The lines of the HTML template.
            names: The entries to put on the line numbered HTML_INSERT_LINE.
        """
        with open(destination, 'w', encoding='utf-8') as file:
            for number, line in enumerate(template_rows, 1):
                if number == HTML_INSERT_LINE:
                    for name in names:
                        file.write(HTML_LINE.replace(HTML_PLACEHOLDER, name) + '\n')
                else:
                    file.write(line)

    def _read_html_template(self) -> list[str]:
        """Return the lines of the HTML template, or [] if unreadable."""
        try:
            with open(self._template_html, encoding='utf-8', newline='') as file:
                return file.readlines()
        except OSError:
            self._message('HTML template file not found!')
            self._message(f'Please check {self._template_html} exists.')
        except TypeError:
            self._message('HTML template file error!')
            self._message(f'Please verify {self._template_html} is not corrupt.')
        return []

    def _read_csv(self) -> tuple[list[str], ...]:
        """Return the rows of the CSV file, or () if it is unusable."""
        try:
            with open(self._csv_file, encoding='utf-8', newline='') as file:
                rows = tuple(csv.reader(file))
        except (OSError, TypeError):
            self._message('CSV file not found!')
            return ()
        except ValueError:
            self._message('CSV file not valid!')
            return ()

        if any('\n' in entry or '\r' in entry for row in rows for entry in row):
            self._message('CSV file not valid!')
            return ()

        return rows

    def _read_setup(self) -> list[str]:
        """Read the setup and report its keywords.

        Returns:
            The keywords, empty if there is no setup or it cannot be read.
        """
        if not self._setup:
            return []

        try:
            self._setup.read()
        except OSError:
            self._message('Template file not found!')

        keywords = self._setup.keywords
        self._message(
            f'Found {self._plural("keyword", keywords)} in {self._setup.path}'
        )
        if keywords:
            self._message(', '.join(keywords))

        return keywords

    def _message_row(self, index: int, *args: str) -> None:
        """Send a message that starts with the padded row number."""
        self._message(' '.join(['Row', str(index + 1).zfill(2), '-', *args]))
