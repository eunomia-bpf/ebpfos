#!/usr/bin/env python3
"""Bulk registration retains original prototypes, aliases and ABI refusals.

These host metadata controls do not claim caller admission or execution.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--selector', type=Path, required=True)
    p.add_argument('--pahole', type=Path, required=True)
    a = p.parse_args()
    with tempfile.TemporaryDirectory(prefix='live-binding-selection-') as tmp:
        w = Path(tmp)
        source = w / 'image.c'
        source.write_text('''
struct record {unsigned value; void *pointer;};
struct incomplete;
void opaque(void *p) {} void bytes(char *p, unsigned size) {}
void object(struct record *p) {} void forward(struct incomplete *p) {}
void callback(void (*fn)(unsigned)) {} unsigned scalar(unsigned value) {return value;}
void *result(void) {return 0;}
void many(unsigned a,unsigned b,unsigned c,unsigned d,unsigned e,unsigned f) {}
void aggregate(struct record value) {}
void wide(__int128 value) {} __int128 wide_result(void) {return 0;}
void variadic(unsigned first,...) {}
void opaque_then_aggregate(void *p, struct record value) {}
void __attribute__((section(".init.text"))) expired(void *p) {}
void __attribute__((section(".exit.text"))) removed(void *p) {}
static __attribute__((used,noinline)) void duplicate(void) {}
asm(".text\\n.globl assembly_only\\n.type assembly_only,@function\\nassembly_only: ret\\n.size assembly_only,.-assembly_only");
int main(void) {return 0;}
''')
        other = w / 'other.c'
        other.write_text('static __attribute__((used,noinline)) void duplicate(void) {}\n')
        elf = w / 'image'
        subprocess.run(['clang-18', '-g', '-O0', '-fno-pie', '-no-pie', source, other,
                        '-o', elf], check=True)
        subprocess.run([a.pahole.resolve(), '-J', elf], check=True)
        cases = {
            **{name: ('selected', None) for name in
               ['opaque', 'bytes', 'object', 'forward', 'callback', 'scalar', 'result']},
            'many': ('failed', 'more than five physical BPF arguments'),
            'aggregate': ('failed', 'non-scalar argument ABI'),
            'opaque_then_aggregate': ('failed', 'non-scalar argument ABI'),
            'wide': ('failed', 'argument wider than 64 bits'),
            'wide_result': ('failed', 'return wider than 64 bits'),
            'variadic': ('failed', 'variadic prototype'),
            **{name: ('failed', 'missing unique live executable symbol') for name in
               ['expired', 'removed', 'absent', 'duplicate']},
            'assembly_only': ('failed', 'missing unique original FUNC prototype'),
            'invalid.name': ('failed', 'native name is not a C declaration identifier'),
            'adapted': ('existing', None),
        }
        (w / 'targets').write_text('\n'.join(cases) + '\n')
        base = 'NATIVE_FUNCTION(adapter, adapter, KF_DESTRUCTIVE)\nNATIVE_ALIAS(adapted, adapter)\n'
        (w / 'base.def').write_text(base)
        (w / 'plan.md').write_text('## Entries\nWK extends\n')
        (w / 'capture.c').write_text('')
        command = [a.selector.resolve(), '--register-live-prototypes', w / 'targets',
                   w / 'plan.md', w / 'base.def', w / 'capture.c', elf, elf, elf, w / 'out.def']
        report = json.loads(subprocess.check_output(command, text=True))
        rows = {r['function']: r for r in report['entries']}
        for name, (status, reason) in cases.items():
            row = rows[name]
            assert row['status'] == status, (name, row)
            if reason:
                assert row['reason'] == reason, (name, row)
            print('PASS', name, status)
        output = (w / 'out.def').read_bytes()
        assert output.startswith(base.encode())
        assert b'NATIVE_FUNCTION(adapted,' not in output
        assert b'NATIVE_FUNCTION(result, result, KF_DESTRUCTIVE | KF_RET_NULL)' in output
        assert rows['opaque']['call_abi_preview'] == 'void-pointer extent has no BTF contract'
        assert rows['callback']['call_abi_preview'] == 'unsupported pointee contract'
        # Repeating selection adds no interface (the emitter appends a comment).
        (w / 'base.def').write_bytes(output)
        repeat = json.loads(subprocess.check_output(command, text=True))
        assert repeat['additional'] == 0
        directives = lambda data: [line for line in data.splitlines() if line.startswith(b'NATIVE_')]
        assert directives((w / 'out.def').read_bytes()) == directives(output)
        assert repeat['failed'] == report['failed']
        print('PASS alias preservation, unchanged physical ABI checks and idempotence')


if __name__ == '__main__':
    main()
