"""Read and write Autodesk Flame Type node setups."""

import re

TEXT_ELEMENT = re.compile(r'<Text>([^<]*)</Text>')
TOKEN = re.compile(r'<([^<>]+)>')


class SetupTypeNode:
    """A Type node setup file used as a template for slates.

    Keywords are wrapped in angle brackets, which is the Flame convention for
    tokens.  A .type_node file is XML on essentially one line.  The text is
    stored in <Text> elements as Unicode code points, each element starting
    with a single space.  For example, '<Text> 60 84 62</Text>' is '<T>'.

    An XML parser is not used because writing the tree back changes the
    file, for instance '<Note></Note>' becomes '<Note />'.  So the file is
    kept as text and only the <Text> elements are rewritten.  Every other
    byte stays as Flame wrote it.

    Attributes:
        path: Path of the Type node template file.
    """

    def __init__(self, path: str) -> None:
        """Initialize a SetupTypeNode.

        Args:
            path: Path of the Type node template file.
        """
        self.path = path
        self._text = ''
        self._keywords: list[str] = []

    @property
    def keywords(self) -> list[str]:
        """Keyword names in file order, without angle brackets.

        Each name appears once.  Empty until read() has been called.
        """
        return list(self._keywords)

    def read(self) -> None:
        """Read the template file and find its keywords.

        Raises:
            OSError: If the file cannot be read.
        """
        with open(self.path, encoding='utf-8', newline='') as file:
            self._text = file.read()

        names: list[str] = []
        for match in TEXT_ELEMENT.finditer(self._text):
            names.extend(TOKEN.findall(self._decode(match.group(1))))
        self._keywords = list(dict.fromkeys(names))

    def write(self, filepath: str, replacements: dict[str, str]) -> None:
        """Write a slate, replacing each keyword with its replacement.

        A keyword missing from replacements is blanked.  Text that holds no
        keyword is written back exactly as it was read.

        Args:
            filepath: Full path of the Type node file to write.
            replacements: Text to write for each keyword name.

        Raises:
            OSError: If the file cannot be written.
        """

        def replace_token(match: re.Match[str]) -> str:
            return replacements.get(match.group(1), '')

        def replace_element(match: re.Match[str]) -> str:
            decoded = self._decode(match.group(1))
            if not TOKEN.search(decoded):
                return match.group(0)
            return f'<Text>{self._encode(TOKEN.sub(replace_token, decoded))}</Text>'

        with open(filepath, 'w', encoding='utf-8', newline='') as file:
            file.write(TEXT_ELEMENT.sub(replace_element, self._text))

    @staticmethod
    def _decode(codes: str) -> str:
        """Convert the contents of a <Text> element to a string.

        Args:
            codes: Character codes separated by spaces, such as ' 60 84 62'.

        Returns:
            The text.
        """
        return ''.join(chr(int(code)) for code in codes.split())

    @staticmethod
    def _encode(string: str) -> str:
        """Convert a string to the contents of a <Text> element.

        Args:
            string: Text to convert.

        Returns:
            A leading space, then the character codes separated by spaces.
        """
        return ' ' + ' '.join(str(ord(character)) for character in string)
