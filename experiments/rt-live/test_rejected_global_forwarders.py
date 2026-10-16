#!/usr/bin/env python3
"""Keep native contracts while removing frames at complete-global/scalar sites."""
import argparse, ctypes, csv, gzip, json, random, subprocess
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--plugin', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=False)

def run(name, argv):
    argv = list(map(str, argv)); r = subprocess.run(argv, capture_output=True)
    (a.out / (name + '.log.gz')).write_bytes(gzip.compress(
        json.dumps(dict(argv=argv, rc=r.returncode)).encode() + b'\n' + r.stdout + r.stderr))
    r.check_returncode(); return r.stdout + r.stderr

cases = [('global', 1), ('scalar', 1), ('formal', 0), ('offset', 0),
         ('private', 0), ('null', 0), ('changed_argument', 0),
         ('changed_result', 0), ('extra_effect', 0), ('two_calls', 0),
         ('missing_metadata', 0), ('different_metadata', 0),
         ('ordinary_source', 0), ('native_target', 0)]
checks = []; pairs = []; rng = random.Random(0x464F5257415244)
for name, expected in cases:
    d = a.out / name; d.mkdir()
    target = 'x86_64-linux-gnu' if name == 'native_target' else 'bpf'
    scalar = name == 'scalar'; signature = 'i64' if scalar else 'ptr, i64'
    formals = 'i64 %x' if scalar else 'ptr %p, i64 %x'
    values = 'i64 %x' if scalar else 'ptr %p, i64 ' + ('9' if name == 'changed_argument' else '%x')
    site = {'formal': '%p', 'offset': 'getelementptr (i64, ptr @storage, i64 1)',
            'private': '@private', 'null': 'null'}.get(name, '@storage')
    callargs = 'i64 %x' if scalar else 'ptr ' + site + ', i64 %x'
    metadata = '' if name == 'missing_metadata' else ', !ebpfos.native.entry !' + ('1' if name == 'different_metadata' else '0')
    extra = ' store volatile i64 %x, ptr @effects\n' if name == 'extra_effect' else ''
    if name == 'two_calls': extra += ' %unused = call i64 @native(' + values + ')' + metadata + '\n'
    linkage = '' if name == 'ordinary_source' else 'linkonce_odr '
    ir = f'''target triple = "{target}"
@storage = external global i64, section ".ksyms"
@private = global i64 7
@effects = global i64 0
@address = global ptr @forward
!0 = !{{!"native", !"native", i32 1, i32 2}}
!1 = !{{!"other", !"other", i32 1, i32 2}}
declare !ebpfos.native.entry !0 i64 @native({signature}) section ".ksyms"
define {linkage}i64 @forward({formals}) noinline {{
{extra} %r = call i64 @native({values}){metadata}
 ret i64 {'0' if name == 'changed_result' else '%r'}
}}
define i64 @probe(ptr %p, i64 %x) {{
 %r = call i64 @forward({callargs})
 ret i64 %r
}}
'''
    before = d / 'before.ll'; before.write_text(ir); after = d / 'after.bc'
    log = run(name, ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                    '-passes=ebpfos-native-global-forwarders,verify', before, '-o', after])
    got = log.count(b'native_global_forwarder '); assert got == expected, (name, log)
    text = run(name + '-dis', ['llvm-dis-18', after, '-o', '-']).decode()
    body = text.split('define i64 @probe', 1)[1].split('\n}', 1)[0]
    assert ('@native(' in body) == bool(expected), name
    assert '@address = global ptr @forward' in text and 'define ' + linkage + 'i64 @forward' in text
    if expected: assert '!ebpfos.native.entry' in body
    repeated = d / 'twice.bc'
    run(name + '-repeat', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                          '-passes=ebpfos-native-global-forwarders,verify', after, '-o', repeated])
    run(name + '-idempotence', ['llvm-diff-18', after, repeated])
    full = d / 'full.bc'
    log = run(name + '-product', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                                 '-passes=ebpfos-component-elf,verify', before, '-o', full])
    assert log.count(b'native_global_forwarder ') == expected
    # NULL is retained but not executed; it has no native dereference contract.
    count = 0
    if name != 'null':
        oracle = d / 'oracle.c'
        oracle.write_text('''#include <stdint.h>
uint64_t storage[2]; extern uint64_t effects;
''' + ('uint64_t native(uint64_t x) { ++effects; return x ^ 71; }\n' if scalar else
       'uint64_t native(uint64_t *p,uint64_t x) { ++effects;uint64_t old=*p;*p=old+x;return old^x; }\n'))
        libs = []
        for label, source in [('before', before), ('after', after)]:
            output = d / (label + '.so')
            run(name + '-' + label + '-host', ['clang-18', '-target', 'x86_64-linux-gnu',
                '-shared', '-fPIC', '-O2', source, oracle, '-o', output])
            lib = ctypes.CDLL(str(output.resolve())); lib.probe.argtypes = [ctypes.POINTER(ctypes.c_uint64), ctypes.c_uint64]
            lib.probe.restype = ctypes.c_uint64; libs.append(lib)
        values = [0, 1, (1 << 64) - 1] + [rng.getrandbits(64) for _ in range(1024)]
        for value in values:
            observed = []
            for lib in libs:
                memory = ctypes.c_uint64(value ^ 79)
                storage = (ctypes.c_uint64 * 2).in_dll(lib, 'storage'); storage[:] = [value, value ^ 9]
                ctypes.c_uint64.in_dll(lib, 'effects').value = 0
                ctypes.c_uint64.in_dll(lib, 'private').value = 7
                result = lib.probe(ctypes.byref(memory), value)
                observed.append((result, memory.value, tuple(storage), ctypes.c_uint64.in_dll(lib, 'effects').value,
                                 ctypes.c_uint64.in_dll(lib, 'private').value))
            assert observed[0] == observed[1], (name, value, observed)
        count = len(values)
    checks.append(dict(case=name, expected_inlines=expected, inlines=got,
                       native_contract_retained=True, exported_forwarder_retained=True,
                       product_hook=True, idempotent=True, passed=True))
    pairs.append(dict(case=name, host_pairs=count, return_or_storage_differences=0))
for filename, rows in [('checks.csv', checks), ('host-pairs.csv', pairs)]:
    with (a.out / filename).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
print(json.dumps(dict(controls=len(checks), host_pairs=sum(x['host_pairs'] for x in pairs), differences=0)))
