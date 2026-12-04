"""Real git apply regression tests; never modify the checked-out submodule."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.proxycat_build import mihomo
from tools.proxycat_build.config import BuildError


class CorePatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.core = self.root / 'mihomo'
        self.core.mkdir()
        self.patches = self.root / 'patches' / 'mihomo'
        self.patches.mkdir(parents=True)
        subprocess.run(['git', 'init', '-q', str(self.core)], check=True)
        (self.core / 'probe.go').write_text('old\n')
        self.patch_file = self.patches / '0001-probe.patch'
        self.patch_file.write_text('diff --git a/probe.go b/probe.go\n--- a/probe.go\n+++ b/probe.go\n@@ -1 +1 @@\n-old\n+new\n')

    def apply(self):
        with patch.object(mihomo, 'MIHOMO_DIR', self.core), patch.object(mihomo, 'ROOT', self.root):
            mihomo.apply_patches()

    def test_apply_and_repeat_is_idempotent(self):
        self.apply()
        self.apply()
        self.assertEqual((self.core / 'probe.go').read_text(), 'new\n')

    def test_conflict_fails_without_overwriting_local_changes(self):
        (self.core / 'probe.go').write_text('local edit\n')
        with self.assertRaises(BuildError):
            self.apply()
        self.assertEqual((self.core / 'probe.go').read_text(), 'local edit\n')

    def test_build_applies_before_dependency_resolution(self):
        class StopAfterPatches(Exception):
            pass
        with patch.object(mihomo, '_require_initialized'), patch.object(mihomo, 'apply_patches', side_effect=StopAfterPatches), patch.object(mihomo, 'require') as require:
            with self.assertRaises(StopAfterPatches):
                mihomo.build()
            require.assert_not_called()
