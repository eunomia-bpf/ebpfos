"""Reject the configuration mismatch observed in the first A1 image boot."""
import pytest

from tools.aot.export import source_layout


def test_source_and_image_member_layout(tmp_path):
    source, image = tmp_path/'source.config', tmp_path/'image.config'
    source.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=131\n')
    image.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=125\n')
    source_layout(source, image)
    image.write_text('# CONFIG_CGROUPS is not set\nCONFIG_PAHOLE_VERSION=125\n')
    with pytest.raises(ValueError, match='CONFIG_CGROUPS'):
        source_layout(source, image)
