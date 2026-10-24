#!/usr/bin/env python3
"""A duplicate-data refusal must survive buffered progress in merged logs."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'experiments/wk-whole-kernel'))
from verifier_diagnostics import message


def main():
    linker = Path(sys.argv[1]).resolve()
    failure = 'component unit duplicate state needs binding: shared_state'
    progress = 'preserve_ksym_import marker marker___ebpfos_link_import'
    # Previously recorded logs have the reverse order even after fixing output.
    assert message(failure + '\n' + progress + '\n') == failure
    assert message(progress + '\n' + failure + '\n') == failure
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        sources = {
            'alpha': 'extern long marker(long) __attribute__((section(".ksyms"))); '
                     'long shared_state=7; long alpha(long x){return marker(x)+shared_state;}',
            'beta': 'long shared_state=7; long beta(long x){return shared_state+x;}',
            'marker': 'long marker(long x){return x;}',
        }
        for name, source in sources.items():
            (work / (name + '.c')).write_text(source)
            subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c',
                            str(work / (name + '.c')), '-o', str(work / (name + '.bc'))], check=True)
        (work / 'units.tsv').write_text('function\tunit\n' + ''.join(
            name + '\t' + str(work / (name + '.bc')) + '\n' for name in sources))
        (work / 'members').write_text('\n'.join(sources) + '\n')
        result = subprocess.run([str(linker), '--compiled-units', '--units', str(work / 'units.tsv'),
                                 '--members', str(work / 'members'), '--entry', 'alpha',
                                 '--out', str(work / 'linked.bc'), '--graph', str(work / 'graph.tsv')], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        assert result.returncode != 0, result.stdout
        assert progress in result.stdout, result.stdout
        assert result.stdout.splitlines()[-1] == failure, result.stdout
        assert message(result.stdout) == failure, result.stdout
        print(result.stdout, end='')
    print('component diagnostic controls passed')


if __name__ == '__main__':
    main()
