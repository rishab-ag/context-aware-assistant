"""Require an explicit pytest flag before collecting opt-in paid live tests."""
import pytest


def pytest_addoption(parser):
    parser.addoption("--run-live", action="store_true", default=False, help="Allow explicitly enabled paid live tests")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--run-live"):
        skip = pytest.mark.skip(reason="Paid live tests require explicit --run-live approval")
        for item in items:
            if item.get_closest_marker("live"):
                item.add_marker(skip)
