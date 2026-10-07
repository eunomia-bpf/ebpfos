#!/usr/bin/env python3
"""Check the independent compression oracle against complete SHA-256 hashes."""
import hashlib
import random
import unittest
from sha256_review import compress


class CompressionReview(unittest.TestCase):
    def test_standard_hashes(self):
        rng = random.Random(1804)
        messages = [b'', b'abc', b'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq']
        messages += [rng.randbytes(length) for length in (1, 55, 56, 63, 64, 65, 127, 128, 1024)]
        for message in messages:
            padded = message+b'\x80'
            padded += bytes((56-len(padded))%64)
            padded += (len(message)*8).to_bytes(8, 'big')
            state = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                     0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
            for first in range(0, len(padded), 64): state = compress(state, padded[first:first+64])
            digest = b''.join(word.to_bytes(4, 'big') for word in state)
            self.assertEqual(digest, hashlib.sha256(message).digest(), len(message))


if __name__ == '__main__':
    unittest.main()
