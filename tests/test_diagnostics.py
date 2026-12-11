from beaconmc.diagnostics import Diagnostic, Diagnostics, Severity, render, render_all
from beaconmc.source import SourceFile


def test_render_shows_the_line_with_a_marker() -> None:
    file = SourceFile("src/main.bcon", "on load {\n    /say hi\n}\n")
    diagnostic = Diagnostic(Severity.ERROR, "something is wrong", file.span(14, 18))
    assert render(diagnostic) == (
        "src/main.bcon:2:5: error: something is wrong\n"
        "    2 |     /say hi\n"
        "      |     ^^^^"
    )  # fmt: skip


def test_render_adds_the_hint() -> None:
    file = SourceFile("src/main.bcon", "void Dash() {\n}\n")
    diagnostic = Diagnostic(Severity.WARNING, "odd name", file.span(5, 9), "try `dash`")
    assert render(diagnostic) == (
        "src/main.bcon:1:6: warning: odd name\n"
        "    1 | void Dash() {\n"
        "      |      ^^^^\n"
        "  hint: try `dash`"
    )  # fmt: skip


def test_marker_is_at_least_one_wide_and_stops_at_the_line_end() -> None:
    file = SourceFile("a.bcon", "abc\ndef\n")
    assert render(Diagnostic(Severity.ERROR, "m", file.span(3))).endswith("      |    ^")
    assert render(Diagnostic(Severity.ERROR, "m", file.span(1, 7))).endswith("      |  ^^")


def test_marker_lines_up_after_a_tab() -> None:
    file = SourceFile("a.bcon", "\t/say hi\n")
    assert render(Diagnostic(Severity.ERROR, "m", file.span(1, 2))) == (
        "a.bcon:1:2: error: m\n"
        "    1 | \t/say hi\n"
        "      | \t^"
    )  # fmt: skip


def test_a_message_about_a_whole_file_has_no_source_line() -> None:
    file = SourceFile("data/pack/function/_beacon/x.mcfunction")
    assert render(Diagnostic(Severity.ERROR, "not allowed here", file.start())) == (
        "data/pack/function/_beacon/x.mcfunction:1:1: error: not allowed here"
    )


def test_messages_are_ordered_by_file_then_position() -> None:
    a = SourceFile("src/a.bcon", "one\ntwo\n")
    b = SourceFile("src/b.bcon", "one\n")
    diagnostics = Diagnostics()
    diagnostics.error("b first", b.span(0))
    diagnostics.error("a late", a.span(4))
    diagnostics.warning("a early", a.span(0))
    diagnostics.error("a late again", a.span(4))
    assert [item.message for item in diagnostics.in_order()] == [
        "a early",
        "a late",
        "a late again",
        "b first",
    ]
    assert diagnostics.has_errors
    assert len(diagnostics) == 4


def test_warnings_alone_are_not_errors() -> None:
    file = SourceFile("a.bcon", "x\n")
    diagnostics = Diagnostics()
    assert not diagnostics.has_errors
    diagnostics.warning("careful", file.span(0))
    assert not diagnostics.has_errors


def test_render_all_separates_messages_with_a_blank_line() -> None:
    file = SourceFile("a.bcon")
    first = Diagnostic(Severity.ERROR, "one", file.start())
    second = Diagnostic(Severity.ERROR, "two", file.start())
    assert render_all([]) == ""
    assert render_all([first, second]) == "a.bcon:1:1: error: one\n\na.bcon:1:1: error: two\n"


def test_the_same_message_at_the_same_place_is_kept_once() -> None:
    file = SourceFile("a.bcon", "one\ntwo\n")
    diagnostics = Diagnostics()
    diagnostics.error("wrong", file.span(0, 3))
    diagnostics.error("wrong", file.span(0, 3))
    assert (len(diagnostics), diagnostics.error_count) == (1, 1)

    # Another place, another hint and another kind are all different messages.
    diagnostics.error("wrong", file.span(4, 7))
    diagnostics.error("wrong", file.span(0, 3), "a hint")
    diagnostics.warning("wrong", file.span(0, 3))
    diagnostics.warning("wrong", file.span(0, 3))
    assert (len(diagnostics), diagnostics.error_count) == (4, 3)


def test_error_count_leaves_warnings_out() -> None:
    file = SourceFile("a.bcon", "x\n")
    diagnostics = Diagnostics()
    assert diagnostics.error_count == 0
    diagnostics.warning("careful", file.span(0))
    assert diagnostics.error_count == 0
    diagnostics.error("wrong", file.span(0))
    assert diagnostics.error_count == 1
