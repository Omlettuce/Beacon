import pytest

from beaconmc.target import DEFAULT_TARGET, Target, TargetError, available_targets, load_target


def test_the_default_target_is_1_21_1() -> None:
    assert DEFAULT_TARGET == "1.21.1"
    assert load_target() == Target(
        version="1.21.1",
        pack_format=48,
        function_folder="function",
        function_tag_folder="tags/function",
    )


def test_every_data_file_loads_and_matches_its_name() -> None:
    assert "1.21.1" in available_targets()
    for version in available_targets():
        assert load_target(version).version == version


def test_an_unknown_version_says_which_are_known() -> None:
    with pytest.raises(TargetError, match=r"no data for Minecraft 1\.8; .*1\.21\.1"):
        load_target("1.8")
