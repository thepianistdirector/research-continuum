"""Probe a seeded sample of every file in a small, freshly exported study."""
from pathlib import Path
import random
import shutil
import tempfile
import unittest

from continuum import store
from continuum.evidence import export_bundle, verify_bundle
from continuum.study import DEFAULT_STUDY, Study


class ByteChallengeTests(unittest.TestCase):
    def test_rejects_200_single_byte_mutations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            study = Study.from_dict(dict(DEFAULT_STUDY, evaluations_per_policy=8,
                                         development_seeds=[11], confirmation_seeds=[101]))
            db = root / "run.sqlite"
            store.create(study, db)
            original = export_bundle(store.run(db), root / "original")
            copy = shutil.copytree(original, root / "probe")
            verify_bundle(copy)
            rng = random.Random(1729)
            probes = set()
            for path in sorted(copy.iterdir()):
                data = path.read_bytes()
                for offset in rng.sample(range(len(data)), 40):
                    with self.subTest(file=path.name, offset=offset):
                        changed = bytearray(data)
                        changed[offset] ^= 1
                        path.write_bytes(changed)
                        with self.assertRaises(ValueError) as rejection:
                            verify_bundle(copy)
                        if path.name != "manifest.json":
                            self.assertEqual(str(rejection.exception),
                                             "bundle checksum/size mismatch: " + path.name)
                        probes.add((path.name, offset))
                path.write_bytes(data)
            self.assertGreaterEqual(len(probes), 200)
            self.assertEqual(verify_bundle(copy), verify_bundle(original))
