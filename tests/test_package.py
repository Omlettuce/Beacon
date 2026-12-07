import beaconmc


def test_package_has_a_version() -> None:
    assert beaconmc.__version__
    assert beaconmc.__version__ != "0+unknown"
