"""sepick: elevation-aware automatic first-break picking for seismic refraction data.

Research code for Research Plan V5 (docs/research/research-plan-v5.md), as amended by the decision
records in docs/decisions/. The package is organised in layers; which module may import which is
defined in docs/architecture/overview.md and enforced by tests/test_architecture.py.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("sepick")
except PackageNotFoundError:  # source tree used without installing the package
    __version__ = "0+unknown"

__all__ = ["__version__"]
