# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""atomdance-player — standalone CLI for replaying saved atomdance scenes."""

from importlib.metadata import PackageNotFoundError, version as _version

# pyproject.toml is the single source of truth for the version.
try:
    __version__ = _version("atomdance-player")
except PackageNotFoundError:  # running from an uninstalled source tree
    __version__ = "0+unknown"
