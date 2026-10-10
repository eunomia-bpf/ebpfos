#!/usr/bin/env python3
"""Completed-result transport retains binary records and rejects corruption."""
import argparse
import base64
import gzip
from pathlib import Path
import random
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import decode_results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    tool = parser.parse_args().tool.resolve()
    payloads = [b'', bytes(range(256)) * 8193, random.Random(7).randbytes(2_000_000)]
    for payload in payloads:
        encoded = subprocess.run([tool, 'encode'], input=payload,
                                 capture_output=True, check=True).stdout
        text = 'WK_RESULTS_BEGIN\n' + base64.b64encode(encoded).decode() + '\nWK_RESULTS_END\n'
        assert gzip.decompress(decode_results(text, tool)) == payload
        classic = gzip.compress(payload, mtime=0)
        text = 'WK_RESULTS_BEGIN\n' + base64.b64encode(classic).decode() + '\nWK_RESULTS_END\n'
        assert decode_results(text) == classic, 'old snapshots must retain exact gzip bytes'
        for bad in (encoded[:-1], encoded[:-1] + bytes([encoded[-1] ^ 1]), encoded + b'x'):
            text = 'WK_RESULTS_BEGIN\n' + base64.b64encode(bad).decode() + '\nWK_RESULTS_END\n'
            try:
                decode_results(text, tool)
            except subprocess.CalledProcessError:
                pass
            else:
                raise AssertionError('corrupt completed-result stream accepted')
    print('PASS: empty, binary and multi-chunk records round-trip; old gzip preserved; nine corrupt streams rejected')


if __name__ == '__main__':
    main()
