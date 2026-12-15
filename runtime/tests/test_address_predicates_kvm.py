"""Check paired pointer predicates with two independent map lookup results."""
import csv
import gzip
import subprocess

import pytest

from runtime.tests.fixtures.safety_policy import build_driver
from tools import toolchain
from tools.kvm_guest import guest


SOURCE = """
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

struct {
    __uint(type, BPF_MAP_TYPE_ARRAY);
    __uint(max_entries, 1);
    __type(key, unsigned);
    __type(value, unsigned);
} values SEC(".maps");

volatile unsigned long long input;
typedef unsigned long word;

SEC("syscall") int check(void *ctx)
{
    unsigned a = input & 1, b = (input >> 1) & 1;
    void *p = bpf_map_lookup_elem(&values, &a);
    void *q = bpf_map_lookup_elem(&values, &b);
    return EXPR;
}

char LICENSE[] SEC("license") = "GPL";
"""


@pytest.mark.guest
def test_address_predicates(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results') / 'address-predicates'
    output.mkdir(parents=True, exist_ok=True)
    driver, includes = build_driver(tmp_path, subprocess.check_call)
    files = {'driver': driver}
    plugin = toolchain.path('subprograms.so')
    # Bit zero and bit one select hits (0) and misses (1) independently.
    cases = {
        'any': ('((word)p != 0) | ((word)q != 0)', [1, 1, 1, 0]),
        'both_null': ('((word)p == 0) & ((word)q == 0)', [0, 0, 0, 1]),
        'or_any': ('((word)p | (word)q) != 0', [1, 1, 1, 0]),
        'or_null': ('0 == ((word)p | (word)q)', [0, 0, 0, 1]),
        'mixed': ('((word)p != 0) | (q != 0)', [1, 1, 1, 0]),
    }
    for name, (expr, _) in cases.items():
        source = tmp_path / (name + '.c')
        source.write_text(SOURCE.replace('EXPR', expr))
        raw = source.with_suffix('.bc')
        ir = source.with_suffix('.ll')
        obj = source.with_suffix('.o')
        # Preserve the address conversions that a full optimization pipeline
        # can canonicalize back to pointer comparisons before this pass.
        subprocess.check_call(['clang-18', '-target', 'bpf', '-O1', '-g', '-Xclang',
                               '-disable-llvm-passes', *includes, '-emit-llvm',
                               '-c', source, '-o', raw])
        subprocess.check_call(['opt-18', '-load-pass-plugin=' + str(plugin),
                               '-passes=globalopt,function(mem2reg),ebpfos-component-subprograms,verify',
                               '-S', raw, '-o', ir])
        subprocess.check_call(['llc-18', '-mcpu=v3', '-filetype=obj', ir, '-o', obj])
        files[obj.name] = obj

    args = ' '.join('/' + name + '.o' for name in cases)
    launch = f'/driver --safe --execute --iterations 4 {args} > /output/load.csv 2> /output/errors\n'
    guest(tmp_path / 'guest', output, image, files, launch, 'run',
          memory_mib=1024, retire_staging=True)

    def rows(name):
        with gzip.open(output / 'run' / (name + '.csv.gz'), 'rt') as stream:
            return list(csv.DictReader(stream))

    loads = rows('load')
    assert len(loads) == len(cases)
    for i, (name, (_, expected)) in enumerate(cases.items()):
        assert loads[i] == dict(object=f'/{name}.o', loaded='1', error='0', runs='4')
        results = rows(f'run-{i}')
        assert [int(row['input']) & 3 for row in results] == [0, 1, 2, 3]
        assert [int(row['result']) for row in results] == expected
