"""Lets the compiler be run as `python -m beaconmc`."""

import sys

from beaconmc.cli import main

sys.exit(main())
