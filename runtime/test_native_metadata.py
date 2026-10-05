#!/usr/bin/env python3
"""Check isolation from the shared metadata-tool selection seen by M2."""
import os
import unittest
from unittest.mock import patch

from build_native_cohort import native_metadata_environment


class NativeMetadataTests(unittest.TestCase):
    def test_frozen_recipe_overrides_shared_tools(self):
        cfg = {'native_var_plugin': '/round/native_var_debug.so',
               'native_pahole': '/round/pahole'}
        with patch.dict(os.environ, {'EBPFOS_NATIVE_VAR_DEBUG_PLUGIN': '/shared/plugin.so',
                                    'PAHOLE_BINARY': '/shared/pahole'}):
            env = native_metadata_environment(cfg)
            self.assertEqual(env['EBPFOS_NATIVE_VAR_DEBUG_PLUGIN'], cfg['native_var_plugin'])
            self.assertEqual(env['PAHOLE_BINARY'], cfg['native_pahole'])
            self.assertEqual(os.environ['PAHOLE_BINARY'], '/shared/pahole')


if __name__ == '__main__':
    unittest.main()
