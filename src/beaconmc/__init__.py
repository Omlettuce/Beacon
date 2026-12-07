"""Beacon: a compiler for a small language that builds Minecraft datapacks."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("beaconmc")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0+unknown"

__all__ = ["__version__"]
