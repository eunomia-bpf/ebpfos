"""The probe-load count reads a `bpf_insn` stream the way the kernel writes it.

The point of these checks is the mistake the first version made: `BPF_MEM` is
0x60 and `BPF_PROBE_MEM` is 0x20, so an ordinary load (0x71) is one bit away
from a probe load (0x31), and counting the wrong set turns every body into a
user of the `address_word` branch.
"""
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from probe_loads import PLAIN_READS, PROBE_READS, count, stream  # noqa: E402


def insn(code, dst=0, src=0, off=0, imm=0):
    return struct.pack('<BBhi', code, (src << 4) | dst, off, imm)


def test_probe_and_plain_loads_are_disjoint_and_opposite():
    assert PROBE_READS and PLAIN_READS
    assert not (PROBE_READS & PLAIN_READS)
    # Every probe code is the plain one of the same size with MEM's 0x60
    # replaced by PROBE_MEM's 0x20.
    for plain in PLAIN_READS:
        assert (plain & ~0x60) | 0x20 in PROBE_READS


def test_a_body_of_plain_loads_has_no_probe_reads():
    body = insn(0x79) + insn(0x61) + insn(0x71) + insn(0x69) + insn(0x85)
    assert count(body) == (5, 0)


def test_a_body_of_probe_loads_counts_each_one():
    body = insn(0x39) + insn(0x21) + insn(0x31) + insn(0x51)
    assert count(body) == (4, 4)


def test_a_stream_that_is_not_a_whole_number_of_insns_is_refused():
    try:
        count(insn(0x79) + b'\0\0')
    except ValueError as error:
        assert '8 bytes' in str(error)
    else:
        raise AssertionError('a truncated stream was accepted')


def test_a_gzipped_dump_and_a_plain_one_read_the_same(tmp_path):
    import gzip
    body = insn(0x39) + insn(0x79)
    plain = tmp_path/'a.xlated'
    plain.write_bytes(body)
    packed = tmp_path/'b.xlated.gz'
    packed.write_bytes(gzip.compress(body))
    assert stream(plain) == body
    assert stream(packed) == body
    assert count(stream(plain)) == count(stream(packed)) == (2, 1)