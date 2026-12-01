#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Keep real C caller interfaces through extraction, including genuine extern declarations."""
import argparse
import re
from pathlib import Path
import subprocess
import tempfile


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--units', type=Path, required=True)
    a = p.parse_args()
    with tempfile.TemporaryDirectory(prefix='source-call-prototypes-') as tmp:
        w = Path(tmp)
        (w/'source.c').write_text('''
struct payload { long values[2]; };
extern long unavailable(struct payload *);
extern long invoke(long (*)(struct payload *), struct payload *);
__attribute__((noinline)) long provider(struct payload *p) { return p->values[1]; }
__attribute__((noinline)) static long callback(struct payload *p) { return p->values[0]; }
long root(struct payload *p) { return provider(p) + unavailable(p) + invoke(callback,p); }
''')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',w/'source.c','-o',w/'source.bc'],check=True)
        subprocess.run([a.units.resolve(),'--input',w/'source.bc','--out',w/'cut','--select-function=root'],check=True,capture_output=True)
        units = list((w/'cut').glob('*.bc'))
        assert len(units) == 1
        text = subprocess.check_output(['llvm-dis-18',units[0],'-o','-'],text=True)
        provider = next(x for x in text.splitlines() if x.startswith('declare ') and '@provider(' in x)
        unavailable = next(x for x in text.splitlines() if x.startswith('declare ') and '@unavailable(' in x)
        assert '!ebpfos.source.value-abi' in provider and '!dbg' in provider
        assert '!ebpfos.source.value-abi' in unavailable and '!dbg' in unavailable
        assert 'DW_TAG_array_type' in text and 'DW_TAG_member, name: "values"' in text
        subprocess.run(['opt-18','-passes=verify',units[0],'-disable-output'],check=True)
        print('real provider and genuine extern declaration retain their original C prototype PASS')
        subprocess.run([a.units.resolve(),'--input',w/'source.bc','--out',w/'closure',
                        '--select-function=root','--direct-call-closure'],check=True,capture_output=True)
        closure = next((w/'closure').glob('*.bc'))
        text = subprocess.check_output(['llvm-dis-18',closure,'-o','-'],text=True)
        assert any(x.startswith('define ') and '@provider(' in x for x in text.splitlines())
        # Function values keep their local definitions in the closure (525cbe7588).
        callback = next(x for x in text.splitlines() if x.startswith('define ') and '@callback(' in x)
        assert '!ebpfos.source.value-abi' in callback and '!dbg' in callback
        for name in ('unavailable','invoke'):
            declaration = next(x for x in text.splitlines() if x.startswith('declare ') and '@'+name+'(' in x)
            assert '!ebpfos.source.value-abi' in declaration and '!dbg' in declaration
        subprocess.run(['opt-18','-passes=verify',closure,'-disable-output'],check=True)
        print('direct closure retains the callback body and extern declarations with their source prototypes PASS')
        subprocess.run([a.units.resolve(),'--input',w/'source.bc','--out',w/'source-providers',
                        '--select-function=root,provider','--direct-call-closure',
                        '--preserve-root-inlining'],check=True,capture_output=True)
        for unit in (w/'source-providers').glob('*.bc'):
            text=subprocess.check_output(['llvm-dis-18',unit,'-o','-'],text=True)
            for name in ['root','provider']:
                definition=next((x for x in text.splitlines()if x.startswith('define ')and '@'+name+'('in x),None)
                if not definition:continue
                group=re.search(r'#(\d+)',definition)
                attrs=next(x for x in text.splitlines()if x.startswith('attributes #'+group[1]+' ='))
                assert ('noinline'in attrs)==(name=='provider')
        print('source-provider extraction preserves source inline and explicit noinline attributes PASS')
