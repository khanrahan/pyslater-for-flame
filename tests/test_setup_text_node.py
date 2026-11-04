"""Tests for SetupTextNode."""

from pathlib import Path

import pytest

from pyslater_for_flame_setup_text_node import SetupTextNode

TEMPLATE_TTG = Path(__file__).parent / 'default_template_16x9.ttg'
KEYWORDS = [
    'Agency',
    'Client',
    'Product',
    'Title',
    'Spot Code',
    'Duration',
    'Audio',
    'Date',
    'Copyright',
    'Artist',
    'Info',
]


def make_ttg(path: Path, lines: list[str]) -> Path:
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return path


def test_path_attribute() -> None:
    assert SetupTextNode('/some/file.ttg').path == '/some/file.ttg'


def test_keywords_empty_before_read() -> None:
    assert SetupTextNode(str(TEMPLATE_TTG)).keywords == []


def test_read_finds_keywords_in_file_order() -> None:
    setup = SetupTextNode(str(TEMPLATE_TTG))
    setup.read()
    assert setup.keywords == KEYWORDS


def test_keywords_skip_lines_that_are_not_wrapped_in_brackets(
    tmp_path: Path,
) -> None:
    ttg = make_ttg(
        tmp_path / 'in.ttg',
        ['junk', 'Text 60 65 62', 'Text 60 65', 'Text 65 62', 'Text 60 66 62'],
    )
    setup = SetupTextNode(str(ttg))
    setup.read()
    assert setup.keywords == ['A', 'B']


def test_read_empty_file_has_no_keywords(tmp_path: Path) -> None:
    ttg = make_ttg(tmp_path / 'in.ttg', [])
    setup = SetupTextNode(str(ttg))
    setup.read()
    assert setup.keywords == []


def test_read_missing_file_raises(tmp_path: Path) -> None:
    setup = SetupTextNode(str(tmp_path / 'missing.ttg'))
    with pytest.raises(OSError, match=r'missing\.ttg'):
        setup.read()


def test_write_encodes_keywords_and_blanks_missing(tmp_path: Path) -> None:
    ttg = make_ttg(
        tmp_path / 'in.ttg',
        [
            'Header',
            'TextLength 7',
            'Text 60 84 105 116 108 101 62',
            'Middle',
            'TextLength 3',
            'Text 60 65 62',
            'Footer',
        ],
    )
    out = tmp_path / 'out.ttg'
    setup = SetupTextNode(str(ttg))
    setup.read()
    setup.write(str(out), {'Title': 'Hi'})
    assert out.read_text(encoding='utf-8').splitlines() == [
        'Header',
        'TextLength 2',
        'Text 72 105',
        'Middle',
        'TextLength 0',
        'Text ',
        'Footer',
    ]


def test_write_handles_non_ascii_text(tmp_path: Path) -> None:
    ttg = make_ttg(tmp_path / 'in.ttg', ['TextLength 3', 'Text 60 65 62', 'Footer'])
    out = tmp_path / 'out.ttg'
    setup = SetupTextNode(str(ttg))
    setup.read()
    setup.write(str(out), {'A': '©'})
    assert out.read_text(encoding='utf-8').splitlines()[:2] == [
        'TextLength 1',
        'Text 169',
    ]


def test_write_to_unwritable_path_raises(tmp_path: Path) -> None:
    setup = SetupTextNode(str(TEMPLATE_TTG))
    setup.read()
    with pytest.raises(IsADirectoryError):
        setup.write(str(tmp_path), {})


@pytest.mark.parametrize(
    'line',
    [
        'Text 60 65 162',  # ends in a character code that only ends in 62
        'Text 601 65 62',  # starts with a character code that only starts with 60
    ],
)
def test_lookalike_lines_are_not_keywords(tmp_path: Path, line: str) -> None:
    path = tmp_path / 'template.ttg'
    path.write_text(f'TextLength 3\n{line}\n', encoding='utf-8')
    setup = SetupTextNode(str(path))
    setup.read()
    assert setup.keywords == []
