import hashlib
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/component-gen"))
import upstream_jit_artifact as artifact


class ArtifactTest(unittest.TestCase):
    request = b"authenticated request"
    verifier = "12" * 32
    jit = "34" * 32

    def image(self, *, address=0x2000, offset=2, size=3):
        code, translated = b"abcde", bytes(8)
        table = (artifact.FUNCTION.pack(0x1000, 0, 2, 0) +
                 artifact.FUNCTION.pack(address, offset, size, 0))
        sha = lambda data: hashlib.sha256(data).digest()
        header = artifact.HEADER_V2.pack(
            b"EBPFJIT2", 2, artifact.HEADER_V2.size, 1, 1, 7, 0,
            len(self.request), len(translated), len(code), 0x1000,
            1, 2, 3, 4, bytes(8), sha(self.request), sha(translated), sha(code),
            self.verifier.encode() + b"\0", self.jit.encode() + b"\0",
            bytes(6), 2, artifact.FUNCTION.size, sha(table))
        return header + table + code + translated

    def read(self, data, **changes):
        arguments = dict(artifact_sha256=hashlib.sha256(data).hexdigest(),
                         verifier_source_sha256=self.verifier,
                         jit_source_sha256=self.jit)
        arguments.update(changes)
        return artifact.read_artifact(data, self.request, **arguments)

    def test_preserves_scattered_layout_and_exact_bytes(self):
        value = self.read(self.image())
        self.assertEqual(value.program_id, 7)
        self.assertEqual(value.functions,
                         (artifact.FrozenFunction(0x1000, 0, b"ab"),
                          artifact.FrozenFunction(0x2000, 2, b"cde")))
        self.assertEqual(value.translated_bpf, bytes(8))

    def test_rejects_changed_identities_and_bytes(self):
        data = self.image()
        for changed in (data[:-1], data + b"x", data[:-1] + b"x"):
            with self.subTest(changed=changed[-10:]), self.assertRaises(
                    artifact.ArtifactError):
                self.read(changed)
        for key in ("artifact_sha256", "verifier_source_sha256", "jit_source_sha256"):
            with self.subTest(key=key), self.assertRaises(artifact.ArtifactError):
                self.read(data, **{key: "00" * 32})
        with self.assertRaisesRegex(artifact.ArtifactError, "request identity"):
            artifact.read_artifact(data, self.request + b"x",
                                   artifact_sha256=hashlib.sha256(data).hexdigest(),
                                   verifier_source_sha256=self.verifier,
                                   jit_source_sha256=self.jit)

    def test_rejects_inconsistent_hashed_layout(self):
        for changes in (dict(address=0x1001), dict(address=(1 << 64) - 1),
                        dict(offset=1), dict(offset=3), dict(size=0), dict(size=4)):
            with self.subTest(changes=changes), self.assertRaises(artifact.ArtifactError):
                self.read(self.image(**changes))


if __name__ == "__main__":
    unittest.main()
