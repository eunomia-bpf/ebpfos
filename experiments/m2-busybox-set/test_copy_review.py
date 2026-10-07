"""Controls for incomplete and mutually agreeing incorrect buffer streams."""
import importlib
import unittest

review = importlib.import_module('review-copy').review


def fixture():
    rows = []
    for arm in range(2):
        for seed in range(512):
            destination = bytearray(((i * 3 + seed * 7) ^ 0xa5) & 255 for i in range(128))
            source = bytes(((i * 17 + seed * 11) ^ 0x5a) & 255 for i in range(128))
            dst, src, length = 8 + ((seed >> 4) & 7), 8 + (seed & 7), seed % 97
            destination[dst:dst + length] = bytes([seed & 255]) * length if arm else source[src:src + length]
            values = [int.from_bytes(buffer[i:i + 8], 'little')
                      for buffer in [destination, source] for i in range(0, 128, 8)]
            rows.append(f'CASE {arm} {seed} 0 0 ' + ' '.join(map(str, values)))
    return rows


class CopyReview(unittest.TestCase):
    def test_complete_copy_and_fill(self):
        self.assertEqual(review('\n'.join(fixture()))['buffer_bytes_checked'], 262144)

    def test_missing_copy_bank(self):
        with self.assertRaisesRegex(ValueError, 'case bank'):
            review('\n'.join(fixture()[512:]))

    def test_corrupted_unmodified_source(self):
        rows = fixture(); fields = rows[511].split(); fields[-1] = str(int(fields[-1]) ^ 1)
        rows[511] = ' '.join(fields)
        with self.assertRaisesRegex(ValueError, 'state differs'):
            review('\n'.join(rows))

    def test_false_return_identity(self):
        rows = fixture(); fields = rows[80].split(); fields[3] = '1'; rows[80] = ' '.join(fields)
        with self.assertRaisesRegex(ValueError, 'state differs'):
            review('\n'.join(rows))


if __name__ == '__main__':
    unittest.main()
