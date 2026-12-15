# SPDX-License-Identifier: GPL-2.0-only
"""Check publication of ext4 readers without additional boot grants."""
import pytest

from runtime.tests.fixtures.safety_policy import check_prepared_entries


@pytest.mark.guest
def test_ext4_publication(request, tmp_path):
    tree = request.config.getoption('--runtime-tree')
    if not tree:
        pytest.skip('provide --runtime-tree with prepared ext4 bodies')
    extent = 'safe policy: untrusted read requires a known memory extent'
    # A policy without a diagnostic must publish as verified and roll back.
    check_prepared_entries(request, tmp_path, tree, 'ext4', {
        'ext4_has_journal_option': {},
        'ext4_buffer_uptodate': {},
        'ext4_es_is_delayed': {},
        'ext4_es_is_mapped': {},
        'ext4_can_extents_be_merged': {},
        'ext4_get_group_number': {'safe': extent},
        'ext4_get_group_info': {'safe': extent},
        'ext4_inode_table': {'safe': extent},
        'ext4_inode_blocks': {'safe': "invalid mem access 'untrusted_ptr_or_null_'"},
        'ext4_should_dioread_nolock': {
            'safe': 'verified -> unverified: ext4_inode_journal_mode',
            'livepatch': 'min value is outside of the allowed memory range',
        },
        'ext4_should_use_dio': {'safe': 'verified -> unverified: ext4_dio_alignment'},
    })
