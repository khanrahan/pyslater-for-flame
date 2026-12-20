"""Tests for SetupTypeNode."""

import re
from pathlib import Path

import pytest

from pyslater_for_flame_setup_type_node import SetupTypeNode
from pyslater_for_flame_slater import PySlater

TEMPLATE = Path(__file__).parent / 'default_template_16x9.type_node'
SAMPLE_CSV = str(Path(__file__).parent / 'sample_spreadsheet.csv')
KEYWORDS = ['Title', 'Spot Code', 'Duration', 'Audio', 'Date']
TEXT_ELEMENT = re.compile(r'<Text>[^<]*</Text>')


def read_exact(path: Path) -> str:
    with path.open(encoding='utf-8', newline='') as file:
        return file.read()


def encode(string: str) -> str:
    return ' ' + ' '.join(str(ord(character)) for character in string)


def text_element(string: str) -> str:
    return f'<Text>{encode(string)}</Text>'


def decoded_texts(xml: str) -> list[str]:
    return [
        ''.join(chr(int(code)) for code in match[6:-7].split())
        for match in TEXT_ELEMENT.findall(xml)
    ]


def make_setup(tmp_path: Path, *texts: str) -> SetupTypeNode:
    path = tmp_path / 'in.type_node'
    body = ''.join(text_element(text) for text in texts)
    path.write_text(f'<Setup>{body}</Setup>', encoding='utf-8', newline='')
    setup = SetupTypeNode(str(path))
    setup.read()
    return setup


def write_read(setup: SetupTypeNode, tmp_path: Path, replacements: dict) -> str:
    out = tmp_path / 'out.type_node'
    setup.write(str(out), replacements)
    return read_exact(out)


def test_path_attribute() -> None:
    assert SetupTypeNode('/some/file.type_node').path == '/some/file.type_node'


def test_keywords_empty_before_read() -> None:
    assert SetupTypeNode(str(TEMPLATE)).keywords == []


def test_read_finds_keywords_in_file_order() -> None:
    setup = SetupTypeNode(str(TEMPLATE))
    setup.read()
    assert setup.keywords == KEYWORDS


def test_keywords_returns_a_copy() -> None:
    setup = SetupTypeNode(str(TEMPLATE))
    setup.read()
    setup.keywords.append('Other')
    assert setup.keywords == KEYWORDS


def test_read_missing_file_raises(tmp_path: Path) -> None:
    setup = SetupTypeNode(str(tmp_path / 'missing.type_node'))
    with pytest.raises(OSError, match=r'missing\.type_node'):
        setup.read()


def test_write_to_unwritable_path_raises(tmp_path: Path) -> None:
    setup = SetupTypeNode(str(TEMPLATE))
    setup.read()
    with pytest.raises(OSError):
        setup.write(str(tmp_path), {})


def test_write_encodes_with_one_leading_space(tmp_path: Path) -> None:
    setup = make_setup(tmp_path, '<Title>')
    result = write_read(setup, tmp_path, {'Title': 'Hi'})
    assert '<Text> 72 105</Text>' in result


def test_write_blanks_missing_keyword(tmp_path: Path) -> None:
    setup = make_setup(tmp_path, '<Title>')
    assert '<Text> </Text>' in write_read(setup, tmp_path, {})


def test_write_identity_is_byte_identical_to_template(tmp_path: Path) -> None:
    setup = SetupTypeNode(str(TEMPLATE))
    setup.read()
    result = write_read(setup, tmp_path, {name: f'<{name}>' for name in KEYWORDS})
    assert result == read_exact(TEMPLATE)


def test_write_leaves_everything_outside_text_elements(tmp_path: Path) -> None:
    setup = SetupTypeNode(str(TEMPLATE))
    setup.read()
    result = write_read(setup, tmp_path, {'Title': 'Changed', 'Date': 'Today'})
    original = read_exact(TEMPLATE)
    assert result != original
    assert TEXT_ELEMENT.sub('', result) == TEXT_ELEMENT.sub('', original)


def test_write_keeps_empty_and_self_closing_elements(tmp_path: Path) -> None:
    setup = SetupTypeNode(str(TEMPLATE))
    setup.read()
    result = write_read(setup, tmp_path, {'Title': 'X'})
    assert '<Note></Note>' in result
    assert '<Channels/>' in result
    assert '<Note />' not in result


def test_write_adds_no_xml_declaration(tmp_path: Path) -> None:
    setup = SetupTypeNode(str(TEMPLATE))
    setup.read()
    assert not write_read(setup, tmp_path, {}).startswith('<?xml')


def test_inline_tokens_and_text(tmp_path: Path) -> None:
    setup = make_setup(tmp_path, 'Hello <Title>', '<Title> - <Date>')
    assert setup.keywords == ['Title', 'Date']
    result = write_read(setup, tmp_path, {'Title': 'T', 'Date': 'D'})
    assert decoded_texts(result) == ['Hello T', 'T - D']


def test_repeated_tokens_are_all_replaced(tmp_path: Path) -> None:
    setup = make_setup(tmp_path, '<A><A>', '<A>')
    assert setup.keywords == ['A']
    result = write_read(setup, tmp_path, {'A': 'x'})
    assert decoded_texts(result) == ['xx', 'x']


def test_value_containing_token_is_not_expanded(tmp_path: Path) -> None:
    setup = make_setup(tmp_path, '<A> <B>')
    result = write_read(setup, tmp_path, {'A': '<B>', 'B': 'b'})
    assert decoded_texts(result) == ['<B> b']


def test_text_without_tokens_is_unchanged_byte_for_byte(tmp_path: Path) -> None:
    path = tmp_path / 'in.type_node'
    path.write_text(
        '<Setup><Text>  72  105</Text><Text> 60 65 62</Text></Setup>',
        encoding='utf-8',
        newline='',
    )
    setup = SetupTypeNode(str(path))
    setup.read()
    result = write_read(setup, tmp_path, {'A': 'z'})
    assert result == '<Setup><Text>  72  105</Text><Text> 122</Text></Setup>'


def test_write_handles_non_ascii_text(tmp_path: Path) -> None:
    setup = make_setup(tmp_path, '<A>')
    assert '<Text> 233</Text>' in write_read(setup, tmp_path, {'A': 'é'})


def test_pyslater_end_to_end(tmp_path: Path) -> None:
    out = tmp_path / 'out'
    slater = PySlater(
        csv_file=SAMPLE_CSV,
        output=str(out / '<Spot Code>_<Duration>.type_node'),
        html=False,
        setup=SetupTypeNode(str(TEMPLATE)),
    )
    slater.run()
    files = sorted(out.glob('*.type_node'))
    assert len(files) == 10
    texts = decoded_texts(read_exact(files[0]))
    assert texts == [
        '2009 Brand Film - 1 - :90',
        'XYZ0001100H',
        ':90',
        'Final - Surround',
        'December 18th, 2017',
    ]
