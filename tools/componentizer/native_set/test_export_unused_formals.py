#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generic unused-formal projection controls; no Linux entry execution."""
import argparse
import json
import re
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    tool = parser.parse_args().tool.resolve()
    with tempfile.TemporaryDirectory() as directory:
        w = Path(directory)
        source = '''struct box { unsigned long value; };
static __attribute__((noinline)) unsigned long helper(struct box *unused, struct box *live, unsigned long dead) {
    live->value = live->value * 13 + 17; return live->value;
}
__attribute__((used)) static __typeof__(&helper) capture = &helper;
unsigned long original(struct box *b) { return helper(b, b, 42); }
'''
        (w/'body.c').write_text(source)
        subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',w/'body.c','-o',w/'body.bc'],check=True,capture_output=True)
        ir = subprocess.check_output(['llvm-dis-18',w/'body.bc','-o','-'],text=True)
        checks = []
        base = 'NATIVE_FUNCTION(helper, helper, KF_DESTRUCTIVE)\n'
        def check(label, body=ir, definition=base, name='helper', exported=False, failure=False):
            (w/'input.ll').write_text(body)
            (w/'native.def').write_text(definition)
            (w/'names').write_text(name+'\n')
            p = subprocess.run([tool,w/'input.ll',w/'native.def',w/'names',w/'output.bc',w/'fragment.def'],capture_output=True,text=True)
            if failure:
                assert p.returncode, (label,p.stdout,p.stderr)
            else:
                assert not p.returncode, (label,p.stdout,p.stderr)
                assert json.loads(p.stdout)['exported'] == int(exported), (label,p.stdout)
                subprocess.run(['opt-18','-passes=verify','-disable-output',w/'output.bc'],check=True,capture_output=True)
            checks.append(label)
        check('unused pointer and scalar removed without filling call arguments',exported=True)
        for name in ['input.ll','output.bc']:
            subprocess.run(['opt-18','-strip-debug','-S',w/name,'-o',w/(name+'.stripped')],check=True,capture_output=True)
        def body(text):
            start=re.search(r'^define .*@helper\(', text, re.M).start()
            return text[start:text.index('\n}',start)+2]
        assert body((w/'input.ll.stripped').read_text()) == body((w/'output.bc.stripped').read_text())
        projected = subprocess.check_output(['llvm-dis-18',w/'output.bc','-o','-'],text=True)
        start=re.search(r'^define .*@__ebpfos_native_live_helper\(', projected, re.M).start()
        entry=projected[start:projected.index('\n}',start)+2]
        assert '@helper(' not in entry and 'poison' not in entry
        checks.append('original instructions intact; entry has no missing-value call')
        (w/'driver.c').write_text('''struct box { unsigned long value; };
extern unsigned long original(struct box *);
extern unsigned long __ebpfos_native_live_helper(struct box *);
int main(void) { for(unsigned long i=0;i<4096;i++) { struct box a={i},b={i};
 if(original(&a)!=__ebpfos_native_live_helper(&b) || a.value!=b.value) return 1; } return 0; }
''')
        subprocess.run(['clang-18',w/'output.bc',w/'driver.c','-o',w/'differential'],check=True,capture_output=True)
        subprocess.run([w/'differential'],check=True)
        checks.append('4096 generic host result-and-store comparisons')
        check('live source contract remapped',definition=base+'NATIVE_ARG(helper, 1, "__nonnull")\n',exported=True)
        assert 'NATIVE_ARG(__ebpfos_native_live_helper, 0, "__nonnull")' in (w/'fragment.def').read_text()
        check('unused readonly effect is preserved by having no executable uses',body=ir.replace('ptr nocapture readnone %0','ptr nocapture readonly %0'),exported=True)
        check('removed explicit pointer contract refused',definition=base+'NATIVE_ARG(helper, 0, "__nonnull")\n')
        check('removed explicit scalar contract refused',definition=base+'NATIVE_ARG(helper, 2, "__scalar")\n')
        def function_annotation(body, annotation):
            scope=next(line for line in body.splitlines() if 'distinct !DISubprogram(name: "helper",' in line)
            return body.replace(scope,scope[:-1]+', annotations: !99991)')+'\n!99990 = !{!"btf_decl_tag", !"'+annotation+'"}\n!99991 = !{!99990}\n'
        check('live context contract preserved after projection',
              body=function_annotation(ir,'context_release:(struct box *)(0 + (live))'),exported=True)
        tagged=subprocess.check_output(['llvm-dis-18',w/'output.bc','-o','-'],text=True)
        assert 'annotations:' in next(line for line in tagged.splitlines() if 'distinct !DISubprogram(name: "__ebpfos_native_live_helper",' in line)
        check('erased context argument refuses',body=function_annotation(ir,'context_release:unused'))
        for kind in ['context_require','context_require_shared','context_exclude']:
            check(kind+' live argument survives projection',
                  body=function_annotation(ir,kind+':live'),exported=True)
            check(kind+' erased argument refuses',body=function_annotation(ir,kind+':unused'))
        check('unknown function contract refuses',body=function_annotation(ir,'unknown_contract'))
        check('removed LLVM nonnull contract refused',body=ir.replace('ptr nocapture readnone %0','ptr nocapture nonnull readnone %0'))
        check('removed LLVM byval contract refused',body=ir.replace('ptr nocapture readnone %0','ptr nocapture byval(i64) readnone %0'))
        check('removed LLVM string contract refused',body=ir.replace('ptr nocapture readnone %0','ptr nocapture readnone \"ebpfos.contract\"=\"nonnull\" %0'))
        check('missing live debug mapping refused',body='\n'.join(line for line in ir.splitlines() if '@llvm.dbg.value(' not in line or line.startswith('declare ')))
        check('unsupported record register type refused',body=ir.replace('size: 64, encoding: DW_ATE_unsigned','size: 32, encoding: DW_ATE_unsigned'))
        check('undeclared function refused',name='absent')
        check('symbol collision refused',body=ir+'\ndeclare i64 @__ebpfos_native_live_helper(ptr)\n',failure=True)
        boolean_source = source.replace('struct box *unused, struct box *live, unsigned long dead',
            'struct box *unused, struct box *live, _Bool flag').replace('live->value * 13 + 17',
            'live->value * 13 + (flag ? 17 : 29)').replace('original(struct box *b) { return helper(b, b, 42)',
            'original(struct box *b, _Bool flag) { return helper(b, b, flag)')
        (w/'boolean.c').write_text(boolean_source)
        subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',w/'boolean.c','-o',w/'boolean.bc'],check=True,capture_output=True)
        boolean_ir = subprocess.check_output(['llvm-dis-18',w/'boolean.bc','-o','-'],text=True)
        check('exact C Boolean debug conversion retains the live bit',body=boolean_ir,exported=True)
        (w/'boolean-driver.c').write_text('''struct box { unsigned long value; };
extern unsigned long original(struct box *, _Bool);
extern unsigned long __ebpfos_native_live_helper(struct box *, _Bool);
int main(void) { for(unsigned long i=0;i<4096;i++) for(unsigned f=0;f<2;f++) {
 struct box a={i},b={i}; if(original(&a,f)!=__ebpfos_native_live_helper(&b,f) || a.value!=b.value) return 1;
} return 0; }
''')
        subprocess.run(['clang-18',w/'output.bc',w/'boolean-driver.c','-o',w/'boolean-differential'],check=True,capture_output=True)
        subprocess.run([w/'boolean-differential'],check=True)
        checks.append('8192 generic host Boolean result-and-store comparisons')
        check('different conversion width refuses',body=boolean_ir.replace('DW_OP_LLVM_convert, 8, DW_ATE_unsigned','DW_OP_LLVM_convert, 16, DW_ATE_unsigned'))
        check('signed Boolean conversion refuses',body=boolean_ir.replace('DW_OP_LLVM_convert, 1, DW_ATE_unsigned','DW_OP_LLVM_convert, 1, DW_ATE_signed'))
        print(json.dumps(dict(status='PASS',controls=len(checks),host_cases=12288,checks=checks),indent=2))


if __name__ == '__main__':
    main()
