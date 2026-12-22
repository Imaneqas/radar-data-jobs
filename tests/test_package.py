import importlib

import pytest


@pytest.mark.parametrize("module", ["radar", "radar.collecte", "radar.extraction"])
def test_package_is_importable(module):
    assert importlib.import_module(module)
