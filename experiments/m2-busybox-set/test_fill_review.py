"""Controls for paired streams that omit cases or agree on an incorrect state."""
import importlib
import unittest

review = importlib.import_module('review-fill').review


def fixture():
    rows = []
    for arm in range(2):
        for seed in range(512):
            destination = bytearray(((i * 3 + seed * 7) ^ 0xa5) & 255 for i in range(128))
            start, length = 8 + ((seed >> 4) & 7), seed % 97
            destination[start:start + length] = bytes([seed & 255]) * length
            source = bytes(((i * 17 + seed * 11) ^ 0x5a) & 255 for i in range(128))
            values = [int.from_bytes(buffer[i:i + 8], 'little')
                      for buffer in [destination, source] for i in range(0, 128, 8)]
            rows.append(f'CASE {arm} {seed} 0 0 ' + ' '.join(map(str, values)))
    return '\n'.join(rows) + '\n'


class FillReview(unittest.TestCase):
    def test_complete_buffers(self):
        self.assertEqual(review(fixture())['buffer_bytes_checked'], 262144)

    def test_missing_second_bank(self):
        with self.assertRaisesRegex(ValueError, 'case bank'):
            review('\n'.join(fixture().splitlines()[:512]))

    def test_wrong_unmodified_source_byte(self):
        rows = fixture().splitlines()
        values = rows[513].split()
        values[-1] = str(int(values[-1]) ^ (1 << 56))
        rows[513] = ' '.join(values)
        with self.assertRaisesRegex(ValueError, 'fill state differs'):
            review('\n'.join(rows))


if __name__ == '__main__':
    unittest.main()
