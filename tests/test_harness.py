"""The harness is what every other test leans on, so it is tested on its own."""

from pathlib import Path

import pytest

from harness import check_pack, check_text, read_tree, write_tree

PACK = {
    "pack.mcmeta": b"{}\n",
    "data/demo/function/main/hi.mcfunction": b"say hi\n",
}


@pytest.fixture
def scratch(tmp_path: Path) -> Path:
    return tmp_path


def test_write_then_read_gives_the_same_files(scratch: Path) -> None:
    write_tree(scratch, PACK)
    assert read_tree(scratch) == PACK


def test_write_removes_what_is_no_longer_there(scratch: Path) -> None:
    write_tree(scratch, PACK)
    write_tree(scratch, {"pack.mcmeta": b"{}\n"})
    assert read_tree(scratch) == {"pack.mcmeta": b"{}\n"}
    assert not (scratch / "data").exists()


def test_matching_pack_passes(scratch: Path) -> None:
    write_tree(scratch, PACK)
    check_pack(PACK, scratch, update=False)


def test_changed_file_fails_with_a_diff(scratch: Path) -> None:
    write_tree(scratch, PACK)
    built = {**PACK, "data/demo/function/main/hi.mcfunction": b"say bye\n"}
    with pytest.raises(pytest.fail.Exception) as failure:
        check_pack(built, scratch, update=False)
    assert "-say hi" in str(failure.value)
    assert "+say bye" in str(failure.value)


def test_missing_and_extra_files_fail(scratch: Path) -> None:
    write_tree(scratch, PACK)
    built = {"pack.mcmeta": b"{}\n", "data/demo/function/main/other.mcfunction": b""}
    with pytest.raises(pytest.fail.Exception) as failure:
        check_pack(built, scratch, update=False)
    assert "hi.mcfunction: expected, but not built" in str(failure.value)
    assert "other.mcfunction: built, but not expected" in str(failure.value)


def test_line_end_difference_is_named(scratch: Path) -> None:
    write_tree(scratch, {"a.mcfunction": b"say hi\r\n"})
    with pytest.raises(pytest.fail.Exception) as failure:
        check_pack({"a.mcfunction": b"say hi\n"}, scratch, update=False)
    assert "line ends" in str(failure.value)


def test_update_rewrites_the_expected_folder(scratch: Path) -> None:
    write_tree(scratch, {"old.txt": b"old\n"})
    check_pack(PACK, scratch, update=True)
    assert read_tree(scratch) == PACK


def test_check_text(scratch: Path) -> None:
    expected = scratch / "expected.txt"
    with pytest.raises(pytest.fail.Exception):
        check_text("one\n", expected, update=False)  # the file does not exist yet
    check_text("one\n", expected, update=True)
    check_text("one\n", expected, update=False)
    with pytest.raises(pytest.fail.Exception) as failure:
        check_text("two\n", expected, update=False)
    assert "-one" in str(failure.value)
    assert "+two" in str(failure.value)
