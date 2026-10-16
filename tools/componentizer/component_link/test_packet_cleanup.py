#!/usr/bin/env python3
"""Dead packet cleanup after checked import forwarding; host-only controls."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from test_packet_imports import sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['before', 'after', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    checks = []
    host_pairs = 0
    with tempfile.TemporaryDirectory(prefix='packet-cleanup-') as temporary:
        work = Path(temporary)

        def run(command, accept=True):
            result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
            assert (result.returncode == 0) == accept, (command, result.stdout, result.stderr)
            return result.stdout

        def prepare(label, caller, provider, accept=True):
            folder = work / label
            folder.mkdir()
            for name, text in [('caller', caller), ('provider', provider)]:
                (folder / (name + '.ll')).write_text(text)
                run(['llvm-as-18', folder / (name + '.ll'), '-o', folder / (name + '.bc')])
            for form in ['before', 'after']:
                output = folder / (form + '.bc')
                run([getattr(args, form).resolve(), folder / 'caller.bc', output,
                     folder / 'provider.bc'], accept)
                checks.append(dict(case=label, form=form, accepted=accept, passed=True))
                if accept:
                    run(['opt-18', '-passes=verify', output, '-disable-output'])
            return folder

        for count in range(2, 6):
            for width in [32, 64]:
                for mode, registers in [('pointer-register', [0]),
                                        ('pointer-packet', [count - 1]), ('all-packet', [])]:
                    caller, provider = sources(count, registers, width)
                    folder = prepare(f'{count}-{width}-{mode}', caller, provider)
                    for form in ['before', 'after']:
                        text = run(['llvm-dis-18', folder / (form + '.bc'), '-o', '-'])
                        assert ('alloca' in text) == (form == 'before')
                        assert ('store i64' in text) == (form == 'before')
                        assert 'inttoptr' not in text
                        run(['llvm-link-18', folder / (form + '.bc'), folder / 'provider.bc',
                             '-o', folder / (form + '-linked.bc')])
                    scalar = 'unsigned int' if width == 32 else 'unsigned long'
                    params = ', '.join(['unsigned long *'] + [scalar] * (count - 1))
                    values = ', '.join(['&value'] +
                                       [f'({scalar})(seed+{i})' for i in range(1, count)])
                    expected = ' + '.join(['old'] +
                                         [f'({scalar})(seed+{i})' for i in range(1, count)])
                    (folder / 'oracle.c').write_text(
                        f'extern unsigned long root({params});\n'
                        'int main(void) { for (unsigned long iteration=0;iteration<129;++iteration) {'
                        'unsigned long seed=iteration*18446744073709551557UL, '
                        f'old=seed*170000003UL, value=old; unsigned long result=root({values});'
                        f'if(result!=({expected}) || value!=old+1) return 1; }} return 0; }}\n')
                    for form in ['before', 'after']:
                        run(['clang-18', '-Wno-override-module', folder / (form + '-linked.bc'),
                             folder / 'oracle.c', '-o', folder / form])
                        run([folder / form])
                        host_pairs += 129

        caller, provider = sources(2, [1], 64)
        # These are not dead private packets. The existing proof must refuse
        # before cleanup, rather than discarding a read or observable write.
        cases = {
            'volatile': caller.replace('store i64 %word0', 'store volatile i64 %word0'),
            'atomic': caller.replace('store i64 %word0, ptr %slot0, align 8',
                                    'store atomic i64 %word0, ptr %slot0 seq_cst, align 8'),
            'read': caller.replace(' %result = call',
                                   ' %read = load volatile i64, ptr %slot0\n %result = call'),
            'escape': caller.replace(' %result = call',
                                     ' call void @escape(ptr %packet)\n %result = call') +
                      '\ndeclare void @escape(ptr)\n',
            'repeat-store': caller.replace(' %result = call',
                                           ' store i64 0, ptr %slot0, align 8\n %result = call'),
            'address-bits': caller.replace('store i64 %word0', 'store i64 %a1'),
            'runtime-function-address': caller + '\n@escaped = global ptr @provider\n',
            'missing-source-abi': caller.replace(' !ebpfos.source.value-abi !13', ''),
        }
        for name, text in cases.items():
            prepare(name, text, provider, False)
        # Without a transport change cleanup must not run at all.
        direct = caller.replace('i64 %a1, ptr nocapture readonly %packet', 'ptr %a0, i64 %a1')
        direct = direct.replace('declare !dbg !14 !ebpfos.source.value-abi !13 i64 '
                                '@provider(i64, ptr nocapture readonly) #0',
                                'declare !dbg !14 !ebpfos.source.value-abi !13 i64 '
                                '@provider(ptr, i64)')
        direct = direct.replace(') #0\n ret', ')\n ret')
        folder = prepare('unchanged-direct-import', direct, provider)
        for form in ['before', 'after']:
            text = run(['llvm-dis-18', folder / (form + '.bc'), '-o', '-'])
            assert 'alloca' in text and 'store i64' in text
        # Retain complete sources and every control outcome; no KVM claim.
        result = dict(controls=len(checks), checks=checks, host_pairs=host_pairs,
                      kvm=False, failures=0)
        (args.out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps({k: v for k, v in result.items() if k != 'checks'}))


if __name__ == '__main__':
    main()
