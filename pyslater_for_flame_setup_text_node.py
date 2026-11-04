"""Read and write Autodesk Flame TTG text node setups."""

KEYWORD_START = 'Text 60 '
KEYWORD_END = ' 62'


class SetupTextNode:
    """A TTG file used as a template for slates.

    Keywords are wrapped in angle brackets, which is the Flame convention for
    tokens.  In the TTG file the brackets are stored as the characters 60 (<)
    and 62 (>).

    Attributes:
        path: Path of the TTG template file.
    """

    def __init__(self, path: str) -> None:
        """Initialize a SetupTextNode.

        Args:
            path: Path of the TTG template file.
        """
        self.path = path
        self._lines: list[str] = []
        self._keywords: dict[int, str] = {}

    @property
    def keywords(self) -> list[str]:
        """Keyword names in file order, without angle brackets.

        Empty until read() has been called.
        """
        return list(self._keywords.values())

    def read(self) -> None:
        """Read the template file and find its keywords.

        Raises:
            OSError: If the file cannot be read.
        """
        with open(self.path, encoding='utf-8') as file:
            self._lines = file.read().splitlines()

        self._keywords = {
            number: self._decode(line)
            for number, line in enumerate(self._lines, 1)
            if line.startswith(KEYWORD_START) and line.endswith(KEYWORD_END)
        }

    def write(self, filepath: str, replacements: dict[str, str]) -> None:
        """Write a slate, replacing each keyword with its replacement.

        A keyword missing from replacements is blanked.

        The TTG format lists the length of a text line before the line itself.
        For example:

            TextLength 6
            Text 22 17 27 33 11 15

        Args:
            filepath: Full path of the TTG file to write.
            replacements: Text to write for each keyword name.

        Raises:
            OSError: If the file cannot be written.
        """
        with open(filepath, 'w', encoding='utf-8') as file:
            for number, line in enumerate(self._lines, 1):
                if number + 1 in self._keywords:
                    encoded = self._encode(
                        replacements.get(self._keywords[number + 1], '')
                    )
                    file.write(f'TextLength {len(encoded.split())}\n')
                    file.write(f'Text {encoded}\n')
                elif number not in self._keywords:
                    file.write(f'{line}\n')

    @staticmethod
    def _decode(line: str) -> str:
        """Convert a TTG text line to a string.

        Args:
            line: A TTG text line such as 'Text 60 84 62'.

        Returns:
            The text without the leading 'Text' or the angle brackets.
        """
        return ''.join(chr(int(code)) for code in line.split()[2:-1])

    @staticmethod
    def _encode(string: str) -> str:
        """Convert a string to the character codes of a TTG text line.

        Args:
            string: Text to convert.

        Returns:
            The character codes separated by spaces.
        """
        return ' '.join(str(ord(character)) for character in string)
