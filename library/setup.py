# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Build a platform-tagged wheel bundling the prebuilt libatomdance_ffi.

The shared library is loaded via ctypes, not as a CPython extension, so the
wheel works for any Python 3 interpreter and ABI but is specific to the OS and
architecture it was compiled for. The default pure-Python build would tag it
``py3-none-any``, which would wrongly let pip install a Linux ``.so`` on macOS
or Windows; the command below forces the correct ``py3-none-<platform>`` tag.
"""

from setuptools import Distribution, setup

try:
    # setuptools >= 70.1 vendors bdist_wheel; fall back to the wheel package.
    from setuptools.command.bdist_wheel import bdist_wheel
except ImportError:
    from wheel.bdist_wheel import bdist_wheel


class PlatformWheel(bdist_wheel):
    def finalize_options(self):
        super().finalize_options()
        # Bundles a native .so → not a pure-Python wheel, so it gets a
        # platform tag instead of "any".
        self.root_is_pure = False

    def get_tag(self):
        # Keep py3-none (ctypes load, no CPython ABI); keep the platform tag.
        _python, _abi, plat = super().get_tag()
        return "py3", "none", plat


class BinaryDistribution(Distribution):
    # Install the package into platlib, not purelib: auditwheel rejects a
    # wheel that carries a shared library in purelib.
    def has_ext_modules(self):
        return True


setup(distclass=BinaryDistribution, cmdclass={"bdist_wheel": PlatformWheel})
