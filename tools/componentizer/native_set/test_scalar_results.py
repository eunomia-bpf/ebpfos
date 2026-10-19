#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Two-register scalar result exports; host checks are diagnostics only."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    temporary = tempfile.TemporaryDirectory() if args.out is None else None
    work = args.out or Path(temporary.name)
    work.mkdir(parents=True, exist_ok=True)
    tool = args.tool.resolve()
    checks = []
    source = '''typedef unsigned long word;
struct result { long first; word second; };
__attribute__((noinline)) struct result original(word x) {
 return (struct result){(long)(x ^ 0x8000000000000000UL), x * 0x9e3779b97f4a7c15UL + 17};
}
'''
    def check(label, text=source, definition='NATIVE_FUNCTION(original, original, KF_DESTRUCTIVE)\n', exported=False, inferred=False):
        (work / 'source.c').write_text(text)
        subprocess.run(['clang-18', '-O1', '-g', '-fshort-wchar', '-fno-pie', '-fno-pic', '-emit-llvm', '-c',
                        work / 'source.c', '-o', work / 'source.bc'], check=True, capture_output=True)
        (work / 'native.def').write_text('' if inferred else definition)
        (work / 'names').write_text('original\n')
        (work / 'output.bc').unlink(missing_ok=True)
        selection = '--scalar-interfaces='+str(work/'names') if inferred else work/'names'
        p = subprocess.run([tool, work / 'source.bc', work / 'native.def', selection,
                            work / 'output.bc', work / 'fragment.def'], check=True, capture_output=True)
        report = json.loads(p.stdout)
        assert report['exported'] == int(exported), (label, report)
        if exported:
            subprocess.run(['opt-18', '-passes=verify', '-disable-output', work / 'output.bc'], check=True, capture_output=True)
            subprocess.run(['llvm-diff-18', work / 'source.bc', work / 'output.bc', 'original'], check=True, capture_output=True)
        else:
            assert not (work / 'output.bc').exists()
        checks.append({'check': label, 'exported': exported, 'report': report})
        return report
    check('complete signed/unsigned scalar result', exported=True)
    (work / 'valid.bc').write_bytes((work / 'output.bc').read_bytes())
    (work / 'original.bc').write_bytes((work / 'source.bc').read_bytes())
    (work / 'valid.def').write_bytes((work / 'fragment.def').read_bytes())
    (work / 'driver.c').write_text('''typedef unsigned long word;
struct result { long first; word second; };
extern struct result original(word);
extern void __ebpfos_native_result_original(word,struct result *);
int main(void) { for(word i=0;i<8192;i++) {
 word x=i*0x9e3779b97f4a7c15UL; struct result a=original(x),b={0,0};
 __ebpfos_native_result_original(x,&b);
 if(a.first!=b.first || a.second!=b.second)return 1;
 } return 0; }
''')
    subprocess.run(['clang-18', '-no-pie', work / 'valid.bc', work / 'driver.c', '-o', work / 'compare'], check=True, capture_output=True)
    subprocess.run([work / 'compare'], check=True)
    checks.append({'check': '8192 complete host result comparisons', 'pairs': 8192})
    check('preserve prefix contract', definition='NATIVE_FUNCTION(original, original, KF_DESTRUCTIVE)\nNATIVE_ARG(original, 0, "arg:scalar")\n', exported=True)
    assert 'NATIVE_ARG(__ebpfos_native_result_original, 0, "arg:scalar")' in (work / 'fragment.def').read_text()
    check('pointer-bearing result refuses', source.replace('long first;', 'long *first;').replace('(long)(x ^ 0x8000000000000000UL)', '(long *)x'))
    check('floating result refuses', source.replace('long first;', 'double first;'))
    check('short record refuses', source.replace('long first;', 'int first;'))
    check('union result refuses', source.replace('struct result', 'union result').replace(', x * 0x9e3779b97f4a7c15UL + 17', ''))
    check('result bitfield refuses', source.replace('long first;', 'long first:63;'))
    check('three-word result refuses', source.replace('word second;', 'word second, third;'))
    check('more than four input registers refuses', source.replace('original(word x)', 'original(word x, word a, word b, word c, word d)'))
    check('out-of-range contract cannot be dropped', definition='NATIVE_FUNCTION(original, original, KF_DESTRUCTIVE)\nNATIVE_ARG(original, 1, "arg:trusted")\n')
    check('missing native definition refuses', definition='NATIVE_FUNCTION(absent, absent, KF_DESTRUCTIVE)\n')
    check('ordinary source for attribute control', exported=True)
    text = subprocess.check_output(['llvm-dis-18', work / 'source.bc', '-o', '-'], text=True)
    assert 'i64 noundef %0)' in text
    (work / 'inreg.ll').write_text(text.replace('i64 noundef %0)', 'i64 noundef inreg %0)', 1))
    p = subprocess.run([tool, work / 'inreg.ll', work / 'native.def', work / 'names',
                        work / 'refused.bc', work / 'refused.def'], check=True, capture_output=True)
    assert json.loads(p.stdout)['exported'] == 0
    checks.append({'check': 'special register attribute refuses', 'exported': False})
    record_input = '''typedef unsigned long word;
struct result { long first; word second; };
extern void observe(struct result *);
__attribute__((noinline)) struct result original(word x, struct result value) {
 observe(&value); return (struct result){(long)((word)value.first+x),value.second^x};
}
'''
    check('complete record argument entry stores', record_input, exported=True)
    (work/'record-valid.bc').write_bytes((work/'output.bc').read_bytes())
    record_ir = subprocess.check_output(['llvm-dis-18', work/'source.bc', '-o', '-'], text=True)
    (work/'record-driver.c').write_text('''typedef unsigned long word;
struct result { long first; word second; };
void observe(struct result *p) { p->first ^= 0x12345678; p->second *= 13; }
extern struct result original(word,struct result);
extern void __ebpfos_native_result_original(word,long,word,struct result *);
int main(void) { for(word i=0;i<8192;i++) {
 struct result input={(long)(i*17),i*29},a=original(i,input),b={0,0};
 __ebpfos_native_result_original(i,input.first,input.second,&b);
 if(a.first!=b.first || a.second!=b.second)return 1;
 } return 0; }
''')
    subprocess.run(['clang-18','-no-pie',work/'record-valid.bc',work/'record-driver.c',
                    '-o',work/'record-compare'],check=True,capture_output=True)
    subprocess.run([work/'record-compare'],check=True)
    checks.append({'check':'8192 complete record argument/result host pairs','pairs':8192})
    check('record input cannot erase a contract',record_input,
          definition='NATIVE_FUNCTION(original, original, KF_DESTRUCTIVE)\nNATIVE_ARG(original, 1, "arg:scalar")\n')
    check('record input size-name contract refuses',record_input.replace('value','value__sz'))
    check('direct prefix contract retained with record input',record_input,
          definition='NATIVE_FUNCTION(original, original, KF_DESTRUCTIVE)\nNATIVE_ARG(original, 0, "arg:scalar")\n',exported=True)
    def check_record_ir(label,text,exported=False):
        (work/'record-input.ll').write_text(text)
        (work/'native.def').write_text('NATIVE_FUNCTION(original, original, KF_DESTRUCTIVE)\n')
        p=subprocess.run([tool,work/'record-input.ll',work/'native.def',work/'names',
                          work/'record-output.bc',work/'record-fragment.def'],check=True,capture_output=True)
        assert json.loads(p.stdout)['exported']==int(exported),(label,p.stdout)
        checks.append({'check':label,'exported':exported})
    assert 'llvm.dbg.assign' in record_ir
    check_record_ir('whole-address assignment marker supported',record_ir,True)
    # Keep real stores and fragments, remove only the complete address marker.
    missing='\n'.join(line for line in record_ir.splitlines()
                      if '@llvm.dbg.assign(metadata i1 undef,' not in line)
    check_record_ir('missing whole-record address marker refuses',missing)
    swapped=record_ir.replace('store i64 %1,','store i64 %SWAP,').replace(
        'store i64 %2,','store i64 %1,').replace('store i64 %SWAP,','store i64 %2,')
    check_record_ir('reversed source record word order refuses',swapped)
    prefix='  store i64 %1, ptr %4,'
    assert prefix in record_ir
    observed=record_ir.replace(prefix,'  call void @observe(ptr %4)\n'+prefix,1)
    check_record_ir('record observed before complete initialization refuses',observed)
    subprocess.run(['clang-18','-O1','-g','-Xclang','-fexperimental-assignment-tracking=disabled',
                    '-emit-llvm','-c',work/'source.c','-o',work/'record-declare.bc'],check=True,capture_output=True)
    declared=subprocess.check_output(['llvm-dis-18',work/'record-declare.bc','-o','-'],text=True)
    assert 'llvm.dbg.declare' in declared
    check_record_ir('whole-address declaration marker supported',declared,True)
    check('infer complete memory-free record result', exported=True, inferred=True)
    inferred_ir=subprocess.check_output(['llvm-dis-18',work/'source.bc','-o','-'],text=True)
    check('inference rejects native shared memory',
          source.replace('struct result original(word x)', 'struct result original(word x)').replace(
              ' return (struct result)', ' extern word shared; x += shared; return (struct result)'), inferred=True)
    check('inference rejects pointer result field',source.replace('long first;', 'long *first;').replace(
          '(long)(x ^ 0x8000000000000000UL)', '(long *)x'),inferred=True)
    # Retain the configured source/debug prototype while varying the actual
    # aggregate flow. Definedness is required on every returned/extracted word.
    start=inferred_ir.index('define ');begin=inferred_ir.index('{',inferred_ir.index('!dbg ',start))
    end=inferred_ir.index('\n}',begin)
    debug_input=next(line for line in inferred_ir[begin:end].splitlines() if '@llvm.dbg.value(metadata i64 %0,' in line)
    def inferred_body(label,body,accept=False):
        (work/'flow.ll').write_text(inferred_ir[:begin+1]+'\n'+debug_input+'\n'+body+'\n'+inferred_ir[end:])
        (work/'native.def').write_text('')
        p=subprocess.run([tool,work/'flow.ll',work/'native.def','--scalar-interfaces='+str(work/'names'),
                          work/'flow.bc',work/'flow.def'],check=True,capture_output=True)
        report=json.loads(p.stdout)
        assert report['exported']==int(accept),(label,report)
        checks.append({'check':label,'exported':accept,'report':report})
    complete='%a = insertvalue { i64, i64 } poison, i64 %0, 0\n%b = insertvalue { i64, i64 } %a, i64 0, 1\n'
    inferred_body('complete overwritten poison base',complete+'ret { i64, i64 } %b',True)
    inferred_body('partial result refuses','%a = insertvalue { i64, i64 } poison, i64 %0, 0\nret { i64, i64 } %a')
    inferred_body('undefined inserted scalar refuses','%a = insertvalue { i64, i64 } zeroinitializer, i64 undef, 0\nret { i64, i64 } %a')
    flow=complete+'''%c = icmp eq i64 %0, 0
br i1 %c, label %left, label %right
left:
br label %join
right:
br label %join
join:
%result = phi { i64, i64 } [ %b, %left ], [ OTHER, %right ]
ret { i64, i64 } %result'''
    inferred_body('all PHI paths define both words',flow.replace('OTHER','zeroinitializer'),True)
    inferred_body('one PHI path leaves undefined word',flow.replace('OTHER','%a'))
    inferred_body('undefined extracted word refuses','%a = insertvalue { i64, i64 } poison, i64 %0, 0\n%x = extractvalue { i64, i64 } %a, 1\n%b = insertvalue { i64, i64 } %a, i64 %x, 1\nret { i64, i64 } %b')
    inferred_body('defined extraction retained',complete+'%x = extractvalue { i64, i64 } %a, 0\n%c = insertvalue { i64, i64 } %b, i64 %x, 1\nret { i64, i64 } %c',True)
    inferred_body('record select requires both alternatives',complete+'%c = icmp eq i64 %0, 0\n%s = select i1 %c, { i64, i64 } %a, { i64, i64 } %b\nret { i64, i64 } %s')
    # The shared input proof must compose with the existing two-word result
    # adapter, preserving the native input pointer and both output words.
    readonly_source=source.replace('struct result {', 'struct input { word value, other; };\nstruct result {').replace(
        'original(word x)', 'original(const struct input *input)').replace(
        ' return (struct result)', ' word x=input->value; return (struct result)')
    check('infer fixed scalar input with complete record result',readonly_source,exported=True,inferred=True)
    (work/'readonly-valid.bc').write_bytes((work/'output.bc').read_bytes())
    (work/'readonly-driver.c').write_text('''typedef unsigned long word;
struct input { word value, other; }; struct result { long first; word second; };
extern struct result original(const struct input *);
extern void __ebpfos_native_result_original(const struct input *,struct result *);
int main(void) { for(word i=0;i<8192;i++) {
 struct input input={i*0x9e3779b97f4a7c15UL,i};
 struct result a=original(&input),b={0,0};
 __ebpfos_native_result_original(&input,&b);
 if(a.first!=b.first || a.second!=b.second)return 1;
 } return 0; }
''')
    subprocess.run(['clang-18','-no-pie',work/'readonly-valid.bc',work/'readonly-driver.c',
                    '-o',work/'readonly-compare'],check=True,capture_output=True)
    subprocess.run([work/'readonly-compare'],check=True)
    checks.append({'check':'8192 scalar input and complete record result host pairs','pairs':8192})
    check('inference refuses pointer-bearing input with scalar result',
          readonly_source.replace('word value, other;', 'word value; word *other;'),inferred=True)
    check('inference refuses native input name contract',readonly_source.replace(
          ' *input)', ' *input__ign)').replace('input->','input__ign->'),inferred=True)
    # Optimized by-value records use two complete debug fragments rather
    # than entry allocas. The inference and exporter share this exact proof.
    fragmented = """typedef unsigned long word;
struct input { word first,second; };
struct result { long first; word second; };
__attribute__((noinline)) struct result original(struct input value,word key) {
 return (struct result){(long)(value.first^key),value.second+key*3};
}
"""
    (work/'fragment-source.c').write_text(fragmented)
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',work/'fragment-source.c',
                    '-o',work/'fragment-source.bc'],check=True,capture_output=True)
    fragment_ir=subprocess.check_output(['llvm-dis-18',work/'fragment-source.bc','-o','-'],text=True)
    assert 'DW_OP_LLVM_fragment, 0, 64' in fragment_ir and 'DW_OP_LLVM_fragment, 64, 64' in fragment_ir
    def fragment_check(label,text,accept=False):
        (work/'fragments.ll').write_text(text);(work/'fragment-empty.def').write_text('')
        p=subprocess.run([tool,work/'fragments.ll',work/'fragment-empty.def',
            '--scalar-interfaces='+str(work/'names'),work/'fragment-output.bc',work/'fragment-output.def'],
            check=True,capture_output=True)
        report=json.loads(p.stdout);assert report['exported']==int(accept),(label,report)
        if accept:
            subprocess.run(['llvm-diff-18',work/'fragment-source.bc',work/'fragment-output.bc','original'],
                            check=True,capture_output=True)
        checks.append({'check':label,'exported':accept,'report':report})
    fragment_check('infer complete optimized record fragments',fragment_ir,True)
    (work/'fragment-valid.bc').write_bytes((work/'fragment-output.bc').read_bytes())
    high=next(line for line in fragment_ir.splitlines() if '@llvm.dbg.value' in line and 'DW_OP_LLVM_fragment, 64, 64' in line)
    fragment_check('missing optimized word refuses',fragment_ir.replace(high,''))
    fragment_check('partial optimized word refuses',fragment_ir.replace('DW_OP_LLVM_fragment, 64, 64','DW_OP_LLVM_fragment, 64, 32'))
    fragment_check('misaligned optimized word refuses',fragment_ir.replace('DW_OP_LLVM_fragment, 64, 64','DW_OP_LLVM_fragment, 32, 64'))
    fragment_check('repeated optimized register refuses',fragment_ir.replace(high,high.replace('metadata i64 %1,','metadata i64 %0,')))
    (work/'fragment-source.c').write_text(fragmented.replace('word key','unsigned char key'))
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',work/'fragment-source.c',
                    '-o',work/'fragment-source.bc'],check=True,capture_output=True)
    small_ir=subprocess.check_output(['llvm-dis-18',work/'fragment-source.bc','-o','-'],text=True)
    fragment_check('complete record fragments with small scalar register',small_ir,True)
    tagged=fragmented.replace('word key)', 'word key, int __attribute__((btf_type_tag("rcu"))) *unused)')
    (work/'fragment-source.c').write_text(tagged)
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',work/'fragment-source.c',
                    '-o',work/'fragment-source.bc'],check=True,capture_output=True)
    tagged_ir=subprocess.check_output(['llvm-dis-18',work/'fragment-source.bc','-o','-'],text=True)
    fragment_check('record inference retains pointer type contracts',tagged_ir)
    (work / 'checks.json').write_text(json.dumps(checks, indent=2) + '\n')
    print(f'{len(checks)} controls passed; 24576 host pairs; KVM execution remains separate')


if __name__ == '__main__':
    main()
