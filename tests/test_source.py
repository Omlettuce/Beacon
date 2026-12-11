from beaconmc.source import SourceFile, decode_source, text_source


def test_position_counts_lines_and_columns_from_one() -> None:
    file = SourceFile("src/main.bcon", "on load {\n    /say hi\n}\n")
    assert file.position(0) == (1, 1)
    assert file.position(8) == (1, 9)
    assert file.position(9) == (1, 10)  # the line end belongs to the line it ends
    assert file.position(10) == (2, 1)
    assert file.position(14) == (2, 5)
    assert file.position(len(file.text)) == (4, 1)


def test_position_is_clamped_to_the_file() -> None:
    file = SourceFile("a.bcon", "abc")
    assert file.position(-5) == (1, 1)
    assert file.position(99) == (1, 4)


def test_line_text() -> None:
    file = SourceFile("a.bcon", "first\nsecond\n\nlast")
    assert file.line_text(1) == "first"
    assert file.line_text(2) == "second"
    assert file.line_text(3) == ""
    assert file.line_text(4) == "last"
    assert file.line_text(0) == ""
    assert file.line_text(5) == ""


def test_span_line_and_column() -> None:
    file = SourceFile("a.bcon", "one\ntwo three\n")
    span = file.span(8, 13)
    assert (span.line, span.column) == (2, 5)
    assert file.span(4).to(span) == file.span(4, 13)


def test_offset_is_the_reverse_of_position() -> None:
    file = SourceFile("a.bcon", "one\ntwo three\n")
    for offset in range(len(file.text) + 1):
        assert file.offset(*file.position(offset)) == offset
    assert file.offset(99, 1) == len(file.text)


def test_decode_normalises_line_ends() -> None:
    file, bad_at = decode_source("a.bcon", b"one\r\ntwo\rthree\n")
    assert bad_at is None
    assert file.text == "one\ntwo\nthree\n"
    assert not file.has_bom


def test_decode_records_and_removes_a_byte_order_mark() -> None:
    file, bad_at = decode_source("a.bcon", b"\xef\xbb\xbfon load {\n}\n")
    assert bad_at is None
    assert file.has_bom
    assert file.text == "on load {\n}\n"


def test_decode_reports_where_invalid_utf8_is() -> None:
    file, bad_at = decode_source("a.bcon", b"ok\r\nab\xff")
    assert bad_at is not None
    assert file.position(bad_at) == (2, 3)
    file, bad_at = decode_source("a.bcon", b"\xef\xbb\xbf\xff")
    assert bad_at == 0
    assert file.has_bom


def test_text_from_an_editor_is_cleaned_the_same_way() -> None:
    file = text_source("src/main.bcon", "one\r\ntwo\rthree\n")
    assert file.name == "src/main.bcon"
    assert file.text == "one\ntwo\nthree\n"
    assert not file.has_bom


def test_text_from_an_editor_can_be_of_a_file_with_a_byte_order_mark() -> None:
    """An editor does not show the mark, so whoever reads the file says it is there."""
    assert text_source("a.bcon", "on load {\n}\n", has_bom=True).has_bom
    marked = text_source("a.bcon", "\ufeffon load {\n}\n")
    assert marked.has_bom
    assert marked.text == "on load {\n}\n"
