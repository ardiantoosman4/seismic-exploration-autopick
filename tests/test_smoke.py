"""The package is installed in the environment and importable."""

import sepick


def test_package_is_installed_with_a_version() -> None:
    assert isinstance(sepick.__version__, str)
    assert sepick.__version__ != "0+unknown", "Run `uv sync` so the package is installed."
