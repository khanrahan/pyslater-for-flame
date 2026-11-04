"""Tests for PySlater."""

import csv
import re
from pathlib import Path

import pytest

from pyslater_for_flame_setup_type_node import SetupTypeNode
from pyslater_for_flame_slater import PySlater

SAMPLE_CSV = Path(__file__).parent / 'sample_spreadsheet.csv'
TEMPLATE_TYPE = Path(__file__).parent / 'default_template_16x9.type_node'
OUTPUT_NAME = '<Spot Code>_<Duration>_<Title>.type_node'
SAMPLE_NAMES = [
    'XYZ0001100H_90_2009_Brand_Film_1_90',
    'XYZ0001101H_45_2009_Brand_Film_1_45',
    'XYZ0001102H_30_2009_Brand_Film_1_30',
    'XYZ0001103H_20_2009_Brand_Film_1_20',
    'XYZ0001104H_15_2009_Brand_Film_1_15',
    'XYZ0001105H_10_2009_Brand_Film_1_10',
    'XYZ0001106H_05_2009_Brand_Film_1_05',
    'XYZ0001107H_02_2009_Brand_Film_1_02',
    'XYZ0001108H_01_2009_Brand_Film_1_01_1x1',
    'XYZ0001109H_01_2009_Brand_Film_1_01_9x16',
]


def write_csv(path: Path, rows: list[list[str]]) -> Path:
    with path.open('w', encoding='utf-8', newline='') as handle:
        csv.writer(handle).writerows(rows)
    return path


def run_slater(
    tmp_path: Path,
    csv_file: Path = SAMPLE_CSV,
    output: str = OUTPUT_NAME,
    setup_path: Path | None = TEMPLATE_TYPE,
    **kwargs: object,
) -> tuple[list[str], list[str]]:
    messages: list[str] = []
    slater = PySlater(
        csv_file=str(csv_file),
        output=str(tmp_path / 'out' / output),
        message=messages.append,
        setup=SetupTypeNode(str(setup_path)) if setup_path else None,
        **kwargs,
    )
    results = slater.run()
    return results, messages


def names(results: list[str]) -> list[str]:
    return [Path(result).stem for result in results]


def read_exact(path: Path) -> str:
    with path.open(encoding='utf-8', newline='') as handle:
        return handle.read()


def encode(value: str) -> str:
    return ' ' + ' '.join(str(ord(char)) for char in value)


def text_element(value: str) -> str:
    return f'<Text>{encode(value)}</Text>'


def expected_type_node(replacements: dict[str, str]) -> str:
    template = read_exact(TEMPLATE_TYPE)

    def replace_element(match: re.Match[str]) -> str:
        word = ''.join(chr(int(code)) for code in match[1].split())
        keyword = re.fullmatch(r'<([^<>]+)>', word)
        assert keyword, f'template text is not a lone keyword: {word!r}'
        return text_element(replacements.get(keyword[1], ''))

    return re.sub(r'<Text>([^<]*)</Text>', replace_element, template)


# Static helpers


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('1:1', '1x1'),
        ('16:9', '16x9'),
        ('9:16', '9x16'),
        ('Brand Film', 'Brand_Film'),
        ('a/b\\c.d', 'a_b_c_d'),
        ('--hello--', 'hello'),
        ('  hello world  ', 'hello_world'),
        ('a  --  b', 'a_b'),
        ('a__b', 'a_b'),
        (':90', '90'),
        ('2009 Brand Film - 1 - :90', '2009_Brand_Film_1_90'),
    ],
)
def test_tidy_text(text: str, expected: str) -> None:
    assert PySlater.tidy_text(text) == expected


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('10:1', '10x1'),
        ('20:1', '20x1'),
        ('10:30', '10x30'),
        ('0:30', '0_30'),
        ('1:00', '1_00'),
    ],
)
def test_tidy_text_aspect_ratios_with_a_zero(text: str, expected: str) -> None:
    assert PySlater.tidy_text(text) == expected


def test_expand_row_notation_singles_and_ranges() -> None:
    assert sorted(PySlater.expand_row_notation('1,3-5,87')) == [1, 3, 4, 5, 87]


def test_expand_row_notation_reversed_range() -> None:
    assert sorted(PySlater.expand_row_notation('5-3')) == [3, 4, 5]


def test_filename_no_ext() -> None:
    assert PySlater._filename_no_ext('/some/dir/file.name.type_node') == 'file.name'


def test_common_path() -> None:
    paths = ['/a/b/one.type_node', '/a/b/two.type_node']
    assert PySlater._common_path(paths) == '/a/b'


@pytest.mark.parametrize(
    ('items', 'expected'),
    [([], '0 noodles'), (['a'], '1 noodle'), (['a', 'b'], '2 noodles')],
)
def test_plural(items: list[str], expected: str) -> None:
    assert PySlater._plural('noodle', items) == expected


# run() on the sample data


def test_run_sample_returns_expected_filenames_then_html(tmp_path: Path) -> None:
    results, _ = run_slater(tmp_path)
    assert names(results[:-1]) == SAMPLE_NAMES
    assert Path(results[-1]).name == 'copy_paster.html'
    assert all(Path(result).exists() for result in results)


def test_run_sample_html_contains_names(tmp_path: Path) -> None:
    results, _ = run_slater(tmp_path)
    html = Path(results[-1]).read_text(encoding='utf-8')
    for name in SAMPLE_NAMES:
        assert f'data-clipboard-text="{name}"' in html


def test_run_sample_type_node_tokens_encoded_and_other_content_matches_template(
    tmp_path: Path,
) -> None:
    results, _ = run_slater(tmp_path)
    with SAMPLE_CSV.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.reader(handle))
    row = dict(zip(rows[0], rows[1], strict=True))
    written = read_exact(Path(results[0]))
    assert written == expected_type_node(row)
    assert text_element(row['Title']) in written


# Row handling


def test_header_row_is_skipped(tmp_path: Path) -> None:
    results, messages = run_slater(tmp_path)
    assert 'Header' not in ' '.join(names(results))
    assert 'Row 01 - Skipping - Header row' in messages


def test_empty_rows_are_skipped(tmp_path: Path) -> None:
    csv_file = tmp_path / 'in.csv'
    csv_file.write_text('Name,Code\n,\n\nfoo,bar\n', encoding='utf-8')
    results, messages = run_slater(
        tmp_path, csv_file, '<Name>.type_node', dry_run=True, html=False
    )
    assert names(results) == ['foo']
    assert messages.count('Row 02 - Skipping - Empty row') == 1
    assert messages.count('Row 03 - Skipping - Empty row') == 1


def test_row_include(tmp_path: Path) -> None:
    results, messages = run_slater(tmp_path, row_include='3,5-6', html=False)
    assert names(results) == [SAMPLE_NAMES[1], SAMPLE_NAMES[3], SAMPLE_NAMES[4]]
    assert 'Row 02 - Skipping - Row not included' in messages


def test_row_exclude(tmp_path: Path) -> None:
    results, messages = run_slater(tmp_path, row_exclude='3-11', html=False)
    assert names(results) == [SAMPLE_NAMES[0]]
    assert 'Row 03 - Skipping - Row excluded' in messages


def test_filter_include(tmp_path: Path) -> None:
    results, _ = run_slater(
        tmp_path, filter_include=['*XYZ0001102H*', '*1x1*'], html=False
    )
    assert names(results) == [SAMPLE_NAMES[2], SAMPLE_NAMES[8]]


def test_filter_exclude(tmp_path: Path) -> None:
    results, messages = run_slater(
        tmp_path, filter_exclude=['*1x1*', '*9x16*'], html=False
    )
    assert names(results) == SAMPLE_NAMES[:8]
    assert any('matches exclude filter' in message for message in messages)


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    results, _ = run_slater(tmp_path, dry_run=True)
    assert names(results) == SAMPLE_NAMES
    assert not (tmp_path / 'out').exists()


def test_skip_existing_keeps_old_file(tmp_path: Path) -> None:
    existing = tmp_path / 'out' / f'{SAMPLE_NAMES[0]}.type_node'
    existing.parent.mkdir()
    existing.write_text('old', encoding='utf-8')
    results, _ = run_slater(tmp_path, skip_existing=True, html=False)
    assert existing.read_text(encoding='utf-8') == 'old'
    assert names(results) == SAMPLE_NAMES[1:]


def test_force_overwrite_replaces_old_file(tmp_path: Path) -> None:
    existing = tmp_path / 'out' / f'{SAMPLE_NAMES[0]}.type_node'
    existing.parent.mkdir()
    existing.write_text('old', encoding='utf-8')
    results, _ = run_slater(tmp_path, force_overwrite=True, html=False)
    assert existing.read_text(encoding='utf-8') != 'old'
    assert names(results) == SAMPLE_NAMES


def test_overwrite_prompt_n_skips_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    existing = tmp_path / 'out' / f'{SAMPLE_NAMES[0]}.type_node'
    existing.parent.mkdir()
    existing.write_text('old', encoding='utf-8')
    monkeypatch.setattr('builtins.input', lambda _prompt: 'n')
    results, _ = run_slater(tmp_path, row_include='2', html=False)
    assert existing.read_text(encoding='utf-8') == 'old'
    assert results == []


def test_html_false_writes_no_html(tmp_path: Path) -> None:
    results, _ = run_slater(tmp_path, html=False)
    assert names(results) == SAMPLE_NAMES
    assert not (tmp_path / 'out' / 'copy_paster.html').exists()


# Output tokens


def test_output_tokens_by_column_number(tmp_path: Path) -> None:
    results, _ = run_slater(tmp_path, output='<5>_<6>.type_node', html=False)
    assert names(results)[:2] == ['XYZ0001100H_90', 'XYZ0001101H_45']


def test_output_tokens_by_name(tmp_path: Path) -> None:
    results, _ = run_slater(
        tmp_path, output='<Spot Code>-<Client>.type_node', html=False
    )
    assert names(results)[0] == 'XYZ0001100H-Saturn_LLC'


def test_row_missing_token_value_is_skipped(tmp_path: Path) -> None:
    csv_file = write_csv(
        tmp_path / 'in.csv',
        [['Name', 'Code'], ['one', 'a'], ['', 'b'], ['three', 'c']],
    )
    results, messages = run_slater(
        tmp_path, csv_file, '<Name>.type_node', dry_run=True, html=False
    )
    assert names(results) == ['one', 'three']
    assert 'Row 03 - Skipping - Could not assemble output path.' in messages


def test_unknown_output_token_skips_every_row(tmp_path: Path) -> None:
    results, messages = run_slater(tmp_path, output='<Nope>.type_node', html=False)
    assert results == []
    assert 'Row 02 - Skipping - Could not assemble output path.' in messages


def test_template_keyword_without_csv_column_is_blanked(tmp_path: Path) -> None:
    rows = [['Spot Code', 'Title'], ['ABC', 'Hello']]
    csv_file = write_csv(tmp_path / 'in.csv', rows)
    results, _ = run_slater(tmp_path, csv_file, '<Spot Code>.type_node', html=False)
    written = read_exact(Path(results[0]))
    assert written == expected_type_node({'Spot Code': 'ABC', 'Title': 'Hello'})
    assert text_element('') in written


# Messages and errors


def test_message_callback_receives_messages(tmp_path: Path) -> None:
    _, messages = run_slater(tmp_path)
    assert messages[0] == f'Found 5 keywords in {TEMPLATE_TYPE}'
    assert messages[1] == 'Title, Spot Code, Duration, Audio, Date'
    assert messages[2] == f'Found 11 rows in {SAMPLE_CSV}'
    assert messages[-1] == 'Done!'


def test_message_defaults_to_print(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    slater = PySlater(csv_file=str(SAMPLE_CSV), output=str(tmp_path / '<1>.type_node'))
    slater.run()
    assert capsys.readouterr().out.endswith('Done!\n')


def test_missing_csv(tmp_path: Path) -> None:
    results, messages = run_slater(tmp_path, tmp_path / 'missing.csv')
    assert 'CSV file not found!' in messages
    assert results == []


def test_csv_with_embedded_newline_is_not_valid(tmp_path: Path) -> None:
    csv_file = write_csv(tmp_path / 'in.csv', [['Name', 'Code'], ['multi\nline', 'a']])
    results, messages = run_slater(tmp_path, csv_file)
    assert 'CSV file not valid!' in messages
    assert results == []


def test_missing_type_node_template(tmp_path: Path) -> None:
    _, messages = run_slater(
        tmp_path, setup_path=tmp_path / 'missing.type_node', dry_run=True
    )
    assert 'Template file not found!' in messages


# Past bugs


def test_no_slates_writes_no_html(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    work = tmp_path / 'work'
    work.mkdir()
    monkeypatch.chdir(work)
    results, messages = run_slater(tmp_path, filter_include=['*no_match*'])
    assert results == []
    assert 'Skipping HTML - no slates.' in messages
    assert not (work / 'copy_paster.html').exists()


def test_destination_html_is_empty_without_a_page(tmp_path: Path) -> None:
    slater = PySlater(
        csv_file=str(SAMPLE_CSV),
        output=str(tmp_path / 'out' / OUTPUT_NAME),
        message=lambda _message: None,
        filter_include=['*no_match*'],
    )
    slater.run()
    assert slater.destination_html == ''


def test_destination_html_is_the_page_written(tmp_path: Path) -> None:
    slater = PySlater(
        csv_file=str(SAMPLE_CSV),
        output=str(tmp_path / 'out' / OUTPUT_NAME),
        message=lambda _message: None,
        setup=SetupTypeNode(str(TEMPLATE_TYPE)),
    )
    results = slater.run()
    assert slater.destination_html == results[-1]
    assert Path(slater.destination_html).exists()


def test_header_row_two_takes_output_names_from_second_row(
    tmp_path: Path,
) -> None:
    csv_file = write_csv(
        tmp_path / 'in.csv',
        [['junk', 'Other'], ['Title', 'Code'], ['x', 'y']],
    )
    results, _ = run_slater(
        tmp_path,
        csv_file,
        '<Code>.type_node',
        row_header=2,
        dry_run=True,
        html=False,
    )
    assert names(results) == ['Other', 'y']


def test_header_row_beyond_the_csv_leaves_only_column_numbers(
    tmp_path: Path,
) -> None:
    csv_file = write_csv(tmp_path / 'in.csv', [['Name', 'Code'], ['one', 'a']])
    results, _ = run_slater(
        tmp_path,
        csv_file,
        '<1>.type_node',
        row_header=9,
        dry_run=True,
        html=False,
    )
    assert names(results) == ['Code', 'a']


def test_empty_column_token_skips_the_row(tmp_path: Path) -> None:
    csv_file = write_csv(tmp_path / 'in.csv', [['Name', 'Code'], ['', 'b']])
    results, messages = run_slater(
        tmp_path, csv_file, '<0>_<1>.type_node', dry_run=True, html=False
    )
    assert results == []
    assert 'Row 02 - Skipping - Could not assemble output path.' in messages


def test_column_number_past_the_end_of_a_row_skips_it(tmp_path: Path) -> None:
    csv_file = write_csv(tmp_path / 'in.csv', [['Name'], ['a']])
    results, _ = run_slater(
        tmp_path, csv_file, '<7>.type_node', dry_run=True, html=False
    )
    assert results == []


@pytest.mark.parametrize(
    ('output', 'name'),
    [
        ('{oops<Code>.type_node', '{oopsb'),
        ('oops}<Code>.type_node', 'oops}b'),
        ('{0}<Code>.type_node', '{0}b'),
        ('a<b<Code>.type_node', 'a<bb'),
        ('a>b<Code>.type_node', 'a>bb'),
    ],
)
def test_other_symbols_in_output_are_left_alone(
    tmp_path: Path, output: str, name: str
) -> None:
    csv_file = write_csv(tmp_path / 'in.csv', [['Name', 'Code'], ['a', 'b']])
    results, _ = run_slater(tmp_path, csv_file, output, dry_run=True, html=False)
    assert names(results) == [name]


def test_csv_entries_are_not_treated_as_tokens(tmp_path: Path) -> None:
    csv_file = write_csv(tmp_path / 'in.csv', [['Name', 'Code'], ['<Code>', 'b']])
    results, _ = run_slater(
        tmp_path, csv_file, '<Name>.type_node', dry_run=True, html=False
    )
    assert names(results) == ['Code']


@pytest.mark.parametrize(
    'output', ['<Spot Code>.type_node', 'sub/<Spot Code>.type_node']
)
def test_uncreatable_output_folder_skips_every_slate(
    tmp_path: Path, output: str
) -> None:
    blocker = tmp_path / 'blocker'
    blocker.write_text('a file', encoding='utf-8')
    messages: list[str] = []
    slater = PySlater(
        csv_file=str(SAMPLE_CSV),
        output=str(blocker / output),
        message=messages.append,
        setup=SetupTypeNode(str(TEMPLATE_TYPE)),
    )
    results = slater.run()
    assert results == []
    assert messages.count('Row 02 - Skipping! Cannot write to this path.') == 1
    assert 'Skipping HTML - no slates.' in messages


def test_failed_type_node_write_is_skipped(tmp_path: Path) -> None:
    blocked = tmp_path / 'out' / f'{SAMPLE_NAMES[0]}.type_node'
    blocked.mkdir(parents=True)
    results, messages = run_slater(tmp_path, row_include='2-3', force_overwrite=True)
    assert names(results[:-1]) == [SAMPLE_NAMES[1]]
    assert 'Row 02 - Skipping! Cannot write to this path.' in messages
    html = Path(results[-1]).read_text(encoding='utf-8')
    assert SAMPLE_NAMES[0] not in html


def test_failed_html_write_is_skipped(tmp_path: Path) -> None:
    (tmp_path / 'out' / 'copy_paster.html').mkdir(parents=True)
    messages: list[str] = []
    slater = PySlater(
        csv_file=str(SAMPLE_CSV),
        output=str(tmp_path / 'out' / OUTPUT_NAME),
        message=messages.append,
        setup=SetupTypeNode(str(TEMPLATE_TYPE)),
    )
    results = slater.run()
    assert names(results) == SAMPLE_NAMES
    assert slater.destination_html == ''
    assert 'Skipping! Cannot write to this path.' in messages
    assert messages[-1] == 'Done!'


@pytest.mark.parametrize('output', ['', None])
def test_empty_output_sends_a_message_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, output: str | None
) -> None:
    monkeypatch.chdir(tmp_path)
    messages: list[str] = []
    slater = PySlater(
        csv_file=str(SAMPLE_CSV), output=output, message=messages.append
    )
    assert slater.run() == []
    assert messages == ['Output argument cannot be empty!']
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize('name', ['filter_include', 'filter_exclude'])
def test_empty_filter_strings_are_ignored(tmp_path: Path, name: str) -> None:
    results, _ = run_slater(tmp_path, dry_run=True, html=False, **{name: ['']})
    assert names(results) == SAMPLE_NAMES


def test_empty_filter_string_does_not_hide_the_others(tmp_path: Path) -> None:
    results, _ = run_slater(
        tmp_path, dry_run=True, html=False, filter_include=['', '*XYZ0001102H*']
    )
    assert names(results) == [SAMPLE_NAMES[2]]
