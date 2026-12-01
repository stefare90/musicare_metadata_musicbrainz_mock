from musicare_metadata_plugin_sdk import BaseMetadataPlugin

from .plugin import MockMetadataPlugin


def get_plugin() -> BaseMetadataPlugin:
    """Standard entry-point factory called dynamically by the host engine."""
    return MockMetadataPlugin()
