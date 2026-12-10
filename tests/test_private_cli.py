"""Public builds omit the maintainer's private verification and index grants."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PublicPrivateDefaults(unittest.TestCase):
    def test_public_default_never_opens_the_private_package_or_index_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / "config", root / "config")
            shutil.copytree(ROOT / "core", root / "core")
            shutil.copytree(ROOT / "tools", root / "tools")
            command = [sys.executable, "-IB", str(root / "tools/scripts/drbt")]
            missing = str(root / "no-private-input")
            result = subprocess.run(command + ["verify-private", "--artifact", missing, "--name", "fixture",
                "--version", "1.0.0", "--target", "local-evaluation", "--visibility", "private"],
                capture_output=True, check=False, timeout=5)
            receipt = json.loads(result.stdout)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(receipt["reason"], "PRIVATE_PREVIEW_APPROVAL_REQUIRED")
            self.assertIsNone(receipt["authority"])
            self.assertEqual(receipt["effects"]["provider_calls"], 0)
            output = root / "index-output"
            result = subprocess.run(command + ["prepare-index", "--manifest", missing, "--output-dir", str(output)],
                                    capture_output=True, check=False, timeout=5)
            receipt = json.loads(result.stdout)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(receipt["reason"], "INDEX_PREVIEW_APPROVAL_REQUIRED")
            self.assertFalse(output.exists())
