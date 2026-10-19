#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generic optimized-body C export controls; no Linux entry execution."""
import argparse
import json
import re
from pathlib import Path
import subprocess
import tempfile
from contextlib import nullcontext


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--merge-tool', type=Path)
    args = parser.parse_args()
    tool = args.tool.resolve()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    with (nullcontext(str(args.out)) if args.out else tempfile.TemporaryDirectory()) as directory:
        work = Path(directory)
        source = '''struct box { unsigned long value; };
static __attribute__((noinline)) unsigned long helper(unsigned long unused, struct box *b) {
    b->value = b->value * 13 + 17; return b->value;
}
unsigned long original(struct box *b) { return helper(42, b); }
'''
        def compile_body(text=source):
            (work / 'body.c').write_text(text)
            subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', work / 'body.c',
                            '-o', work / 'body.bc'], check=True, capture_output=True)
        compile_body()
        text = subprocess.check_output(['llvm-dis-18', work / 'body.bc', '-o', '-']).decode()
        base = 'NATIVE_FUNCTION(helper, helper, KF_DESTRUCTIVE)\n'
        checks = []
        def check(label, body=text, definition=base, requested='helper', exported=False, fail=False, prefix=None):
            (work / 'input.ll').write_text(body)
            (work / 'native.def').write_text(definition)
            (work / 'requests').write_text(requested + '\n')
            command = [tool, work / 'input.ll', work / 'native.def', work / 'requests',
                       work / 'output.bc', work / 'fragment.def']
            if prefix is not None:
                command.append(prefix)
            result = subprocess.run(command, capture_output=True, text=True)
            if fail:
                assert result.returncode, (label, result.stdout, result.stderr)
            else:
                assert result.returncode == 0, (label, result.stderr)
                if 'bitfield' in label:
                    # LLVM can warn and drop invalid debug descriptions.
                    # That is not the intended bitfield ABI refusal.
                    assert not result.stderr, (label, result.stderr)
                report = json.loads(result.stdout)
                assert report['exported'] == int(exported), (label, report)
                subprocess.run(['opt-18', '-passes=verify', '-disable-output', work / 'output.bc'],
                               check=True, capture_output=True)
            checks.append(label)
        check('C export of actual optimized one-argument body', exported=True)
        # Bulk selection covers each physical entry once; aliases follow the
        # same replacement through merge_exports instead of duplicating it.
        def bulk(body, definition, mode='--all'):
            (work/'bulk.ll').write_text(body)
            (work/'bulk.def').write_text(definition)
            result=subprocess.run([tool,work/'bulk.ll',work/'bulk.def',mode,
                                   work/'bulk.bc',work/'bulk-fragment.def'],
                                  capture_output=True,text=True)
            assert result.returncode==0,result.stderr
            subprocess.run(['opt-18','-passes=verify','-disable-output',work/'bulk.bc'],
                           check=True,capture_output=True)
            return json.loads(result.stdout)
        bulk_definition=base+'NATIVE_ALIAS("helper.alias", helper)\nNATIVE_FUNCTION(original, original, 0)\n'
        report=bulk(text,bulk_definition)
        assert report['exported']==1 and len(report['entries'])==2,report
        assert (work/'bulk-fragment.def').read_text().count('NATIVE_FUNCTION(')==1
        checks.append('bulk aliases select one physical export')
        matching=next(x for x in report['entries'] if x['function']=='original')
        assert matching['status']=='refused',matching
        subprocess.run(['llvm-diff-18',work/'input.ll',work/'bulk.bc','original','helper'],
                       check=True,capture_output=True)
        checks.append('bulk matching ABI and original body remain unchanged')
        report=bulk(text,bulk_definition,'--all-interfaces')
        assert report['exported']==report['retained']==1,report
        assert next(x for x in report['entries'] if x['function']=='original')['status']=='retained'
        assert (work/'bulk-fragment.def').read_text().count('NATIVE_FUNCTION(')==2
        subprocess.run(['llvm-diff-18',work/'input.ll',work/'bulk.bc','original','helper'],
                       check=True,capture_output=True)
        checks.append('interface recovery retains complete C instructions and original entry')
        (work/'selected-interfaces').write_text('original\n')
        report=bulk(text,bulk_definition,'--interfaces='+str(work/'selected-interfaces'))
        assert report['exported']==0 and report['retained']==1 and len(report['entries'])==1,report
        assert (work/'bulk-fragment.def').read_text().count('NATIVE_FUNCTION(')==1
        subprocess.run(['llvm-diff-18',work/'input.ll',work/'bulk.bc','original','helper'],
                       check=True,capture_output=True)
        checks.append('selected complete C interface keeps direct ABI and other bodies unchanged')
        report=bulk(text,bulk_definition+'NATIVE_ARG(original, 0, "__scalar")\n','--all-interfaces')
        assert report['retained']==1,report
        assert 'NATIVE_ARG("original", "0", "__scalar")' in (work/'bulk-fragment.def').read_text()
        checks.append('recovered C interface retains its argument contracts')
        # Full source-formal mapping is required even when the physical C
        # register count coincides: a permuted/erased private ABI is not the
        # original C interface.
        reordered=text.replace('!DILocalVariable(name: "b", arg: 1,',
                               '!DILocalVariable(name: "b", arg: 2,')
        report=bulk(reordered,bulk_definition,'--all-interfaces')
        assert report['retained']==0,report
        checks.append('C interface recovery refuses a contradictory source formal')
        inreg=re.sub(r'(@original\()ptr',r'\1ptr inreg',text,count=1)
        assert inreg!=text
        report=bulk(inreg,bulk_definition,'--all-interfaces')
        assert report['retained']==0,report
        checks.append('C interface recovery refuses inreg')
        # Optimization can keep a public formal's debug identity while
        # describing its later value rather than its entry SSA argument.
        changed_debug=text.replace('metadata ptr %0, metadata',
                                  'metadata ptr poison, metadata')
        assert changed_debug!=text
        report=bulk(changed_debug,bulk_definition,'--all-interfaces')
        assert report['retained']==1,report
        checks.append('public complete C ABI retains source types after debug value changes')
        private=changed_debug.replace('define dso_local i64 @original',
                                      'define internal i64 @original')
        assert private!=changed_debug
        report=bulk(private,bulk_definition,'--all-interfaces')
        assert report['retained']==0,report
        checks.append('private C entry still needs an actual entry-value mapping')
        expiring=re.sub(r'(define[^\n]*@original\([^\n]*)( !dbg)',
                        r'\1 section ".init.text"\2',text,count=1)
        assert expiring!=text
        report=bulk(expiring,bulk_definition,'--all-interfaces')
        assert report['retained']==0 and 'expiring' in next(x for x in report['entries'] if x['function']=='original')['reason']
        checks.append('interface recovery never extends an init body lifetime')
        report=bulk(text,bulk_definition)
        replaced=(work/'bulk-fragment.def').read_text()+'NATIVE_FUNCTION(original, original, 0)\n'
        report=bulk(subprocess.check_output(['llvm-dis-18',work/'bulk.bc','-o','-']).decode(),replaced)
        assert report['exported']==0,report
        checks.append('bulk declared exports are idempotent')
        report=bulk(text,bulk_definition+'NATIVE_ARG(helper, 0, "__scalar")\n')
        assert report['exported']==0,report
        checks.append('bulk removed-argument contracts still refuse')
        output = subprocess.check_output(['llvm-dis-18', work / 'output.bc', '-o', '-']).decode()
        def original_body(ir):
            start = ir.index('define internal fastcc')
            end = ir.index('\n}', start) + 2
            # Debug node numbering is serialization-dependent; compare code after stripping debug.
            return ir[start:end]
        for name in ('input.ll', 'output.bc'):
            subprocess.run(['opt-18', '-passes=strip', '-S', work / name, '-o', work / (name + '.stripped')],
                           check=True, capture_output=True)
        assert original_body((work / 'input.ll.stripped').read_text()) == original_body((work / 'output.bc.stripped').read_text())
        checks.append('original native body instructions unchanged')
        (work / 'driver.c').write_text('''#include <stdio.h>
struct box { unsigned long value; };
extern unsigned long original(struct box *);
extern unsigned long __ebpfos_native_abi_helper(struct box *);
int main(void) { for (unsigned long i=0;i<4096;i++) { struct box a={i},b={i};
 if (original(&a)!=__ebpfos_native_abi_helper(&b) || a.value!=b.value) return 1; }
 puts("complete_result_store_pairs,4096\\ndifferences,0"); return 0; }
''')
        subprocess.run(['clang-18', work / 'output.bc', work / 'driver.c', '-o', work / 'differential'],
                       check=True, capture_output=True)
        assert subprocess.check_output([work / 'differential'], text=True) == 'complete_result_store_pairs,4096\ndifferences,0\n'
        (work / 'erased-scalar-exported.bc').write_bytes((work / 'output.bc').read_bytes())
        checks.append('4096 generic host result-and-store comparisons')
        check('existing provider name with the same source-formal proof',
              prefix='__ebpfos_native_live_', exported=True)
        named = subprocess.check_output(['llvm-dis-18', work / 'output.bc', '-o', '-']).decode()
        assert '@__ebpfos_native_live_helper(' in named and '@__ebpfos_native_abi_helper(' not in named
        assert 'NATIVE_FUNCTION(helper, __ebpfos_native_live_helper,' in (work / 'fragment.def').read_text()
        check('existing provider name collision refuses', prefix='__ebpfos_native_live_',
              body=text+'\ndeclare i64 @__ebpfos_native_live_helper(ptr)\n', fail=True)
        assert 'metadata i64 poison,' in text and 'metadata ptr %0,' in text
        check('killed erased debug value is not an argument value',
              body=text.replace('metadata i64 poison,', 'metadata !{},'), exported=True)
        killed = '\n'.join(line.replace('metadata ptr %0,', 'metadata !{},')
                           if '@llvm.dbg.value(' in line else line for line in text.splitlines())
        check('killed live debug value cannot establish a formal map', body=killed)
        check('live source argument contract remapped', definition=base+'NATIVE_ARG(helper, 1, "__nonnull")\n', exported=True)
        assert 'NATIVE_ARG(__ebpfos_native_abi_helper, 0, "__nonnull")' in (work / 'fragment.def').read_text()
        check('erased contracted formal refuses', definition=base+'NATIVE_ARG(helper, 0, "__scalar")\n')
        check('undeclared request refuses', requested='absent')
        check('missing member body refuses', definition=base+'NATIVE_FUNCTION(absent, absent, KF_DESTRUCTIVE)\n', requested='absent')
        check('missing debug formal refuses', body='\n'.join(line for line in text.splitlines() if '@llvm.dbg.value(' not in line or line.startswith('declare ')))
        check('ambiguous formal refuses', body=text.replace('arg: 2,', 'arg: 1,'))
        check('C body without optimized signature refuses', body=text.replace('fastcc', 'ccc'))
        check('retained integer width must match physical return', body=text.replace('size: 64, encoding: DW_ATE_unsigned', 'size: 32, encoding: DW_ATE_unsigned'))
        check('symbol collision refuses', body=text+'\ndeclare i64 @__ebpfos_native_abi_helper(ptr)\n', fail=True)
        compile_body('''struct box { unsigned long value; };
static __attribute__((noinline)) unsigned long helper(unsigned long n, struct box *b) {
 b->value = b->value * 13 + n; return b->value;
}
unsigned long original(unsigned long n, struct box *b) { return helper(n, b); }
''')
        complete = subprocess.check_output(['llvm-dis-18', work / 'body.bc', '-o', '-']).decode()
        check('complete Fast body has a direct C export', body=complete, exported=True)
        exported_complete = subprocess.check_output(['llvm-dis-18', work / 'output.bc', '-o', '-']).decode()
        assert re.search(r'^define[^\n]*@__ebpfos_native_abi_helper\(i64[^,]*, ptr', exported_complete, re.M)
        assert not re.search(r'^define[^\n]*fastcc[^\n]*@__ebpfos_native_abi_helper', exported_complete, re.M)
        (work / 'complete-exported.bc').write_bytes((work / 'output.bc').read_bytes())
        (work / 'complete-driver.c').write_text('''#include <stdio.h>
struct box { unsigned long value; };
extern unsigned long original(unsigned long, struct box *);
extern unsigned long __ebpfos_native_abi_helper(unsigned long, struct box *);
int main(void) { for (unsigned long i=0;i<4096;i++) { struct box a={i},b={i};
 if (original(i ^ 0x12345, &a)!=__ebpfos_native_abi_helper(i ^ 0x12345, &b) || a.value!=b.value) return 1; }
 puts("complete_result_store_pairs,4096\\ndifferences,0"); return 0; }
''')
        subprocess.run(['clang-18', work / 'complete-exported.bc', work / 'complete-driver.c',
                        '-o', work / 'complete-differential'], check=True, capture_output=True)
        assert subprocess.check_output([work / 'complete-differential'], text=True) == 'complete_result_store_pairs,4096\ndifferences,0\n'
        checks.append('4096 complete Fast-to-C host result-and-store comparisons')
        check('complete matching C body keeps its existing entry', body=complete.replace('fastcc', 'ccc'))
        check('complete Fast inreg parameter cannot be described as ordinary C',
              body=complete.replace('i64 noundef %0, ptr', 'i64 inreg noundef %0, ptr'))
        compile_body(source.replace('unsigned long unused', 'struct box *unused').replace('helper(42, b)', 'helper(0, b)'))
        pointer = subprocess.check_output(['llvm-dis-18', work / 'body.bc', '-o', '-']).decode()
        check('explicit erased uncontracted pointer exports', body=pointer, exported=True)
        (work/'erased-pointer-exported.bc').write_bytes((work/'output.bc').read_bytes())
        assert 'metadata ptr poison,' in pointer
        check('unknown erased pointer refuses', body=pointer.replace('metadata ptr poison,', 'metadata ptr undef,'))
        erased = next(line for line in pointer.splitlines() if 'metadata ptr poison,' in line)
        check('missing erased pointer witness refuses', body=pointer.replace(erased, ''))
        lines=pointer.replace(erased, '').splitlines()
        first=next(i for i,line in enumerate(lines) if ' = load ' in line)
        lines.insert(first+1, erased)
        check('late erased pointer witness refuses', body='\n'.join(lines))
        check('erased pointer contract refuses', body=pointer,
              definition=base+'NATIVE_ARG(helper, 0, "__nonnull")\n')
        check('erased pointer acquire interface refuses', body=pointer,
              definition=base.replace('KF_DESTRUCTIVE', 'KF_ACQUIRE'))
        check('erased pointer release interface refuses', body=pointer,
              definition=base.replace('KF_DESTRUCTIVE', 'KF_RELEASE'))
        def function_annotation(body, annotation):
            scope=next(line for line in body.splitlines() if 'distinct !DISubprogram(name: "helper",' in line)
            return body.replace(scope,scope[:-1]+', annotations: !99991)')+'\n!99990 = !{!"btf_decl_tag", !"'+annotation+'"}\n!99991 = !{!99990}\n'
        check('live context expression survives source-formal projection',
              body=function_annotation(pointer,'context_release:(struct box *)(0 + (b))'),exported=True)
        tagged=subprocess.check_output(['llvm-dis-18',work/'output.bc','-o','-']).decode()
        assert 'annotations:' in next(line for line in tagged.splitlines() if 'distinct !DISubprogram(name: "__ebpfos_native_abi_helper",' in line)
        check('context expression referring to erased formal refuses',
              body=function_annotation(pointer,'context_release:unused'))
        check('unknown function contract refuses',body=function_annotation(pointer,'unknown_contract'))
        check('escaped context identifier refuses',body=function_annotation(pointer,'context_release:unuse\\5Cu0064'))
        boolean_source=source.replace('unsigned long unused, struct box *b','struct box *unused, struct box *b, _Bool flag').replace('13 + 17','13 + (flag ? 17 : 29)').replace('original(struct box *b) { return helper(42, b)','original(struct box *b, _Bool flag) { return helper(0, b, flag)')
        compile_body(boolean_source)
        boolean=subprocess.check_output(['llvm-dis-18',work/'body.bc','-o','-']).decode()
        check('exact Boolean debug value maps beside erased source pointer',body=boolean,exported=True)
        (work/'boolean-exported.bc').write_bytes((work/'output.bc').read_bytes())
        (work/'boolean-source.c').write_text(boolean_source)
        check('different Boolean conversion width refuses',body=boolean.replace('DW_OP_LLVM_convert, 8, DW_ATE_unsigned','DW_OP_LLVM_convert, 16, DW_ATE_unsigned'))
        check('signed Boolean conversion refuses',body=boolean.replace('DW_OP_LLVM_convert, 1, DW_ATE_unsigned','DW_OP_LLVM_convert, 1, DW_ATE_signed'))
        annotation='\n!99990 = !{!"btf_decl_tag", !"__nonnull"}\n!99991 = !{!99990}\n'
        variable=next(line for line in pointer.splitlines() if 'DILocalVariable(name: "unused",' in line)
        check('erased pointer variable annotation refuses',
              body=pointer.replace(variable,variable[:-1]+', annotations: !99991)')+annotation)
        descriptor=next(line for line in pointer.splitlines() if 'DIDerivedType(tag: DW_TAG_pointer_type,' in line)
        check('erased pointer type annotation refuses',
              body=pointer.replace(descriptor,descriptor[:-1]+', annotations: !99991)')+annotation)
        pointee=descriptor.split('baseType: ',1)[1].split(',',1)[0]
        qualifier='\n!99992 = !DIDerivedType(tag: DW_TAG_const_type, baseType: '+pointee+', annotations: !99991)\n'
        check('erased pointer pointee qualifier annotation refuses',
              body=pointer.replace(descriptor,descriptor.replace('baseType: '+pointee, 'baseType: !99992'))+annotation+qualifier)
        aggregate = '''typedef struct { unsigned low, high; } value_record;
struct box { unsigned long value; };
static __attribute__((noinline)) value_record aggregate_helper(value_record v, struct box *b) {
 b->value = b->value * 13 + v.low + ((unsigned long)v.high << 17);
 return (value_record){v.high ^ (unsigned)b->value, v.low + (unsigned)(b->value >> 32)};
}
value_record aggregate_original(unsigned long bits, struct box *b) {
 return aggregate_helper((value_record){(unsigned)bits,(unsigned)(bits >> 32)}, b);
}
struct request { unsigned long argument[5], result; };
#ifdef PHYSICAL_CONTROL
extern unsigned long __ebpfos_native_abi_aggregate_helper(unsigned long,struct box *);
#endif
__attribute__((noinline)) int aggregate_observe(struct request *r) {
 struct box b={r->argument[1]}; unsigned long bits=r->argument[0] ^ (r->argument[2] << 32);
#ifdef PHYSICAL_CONTROL
 unsigned long result=__ebpfos_native_abi_aggregate_helper(bits,&b);
 unsigned low=(unsigned)result, high=(unsigned)(result >> 32);
#else
 value_record result=aggregate_original(bits,&b);
 unsigned low=result.low, high=result.high;
#endif
 r->argument[0]=low; r->argument[1]=high; r->argument[2]=b.value;
 r->argument[3]=bits; r->argument[4]=(unsigned long)low ^ ((unsigned long)high << 32);
 r->result=b.value ^ r->argument[4]; return 0;
}
__attribute__((section("syscall"),noinline)) int __v_scalar_driver(struct request *r) {
 return aggregate_observe(r);
}
'''
        compile_body(aggregate)
        aggregate_ir = subprocess.check_output(['llvm-dis-18', work/'body.bc','-o','-']).decode()
        aggregate_base='NATIVE_FUNCTION(aggregate_helper, aggregate_helper, 0)\n'
        check('complete ordinary C scalar record register ABI', body=aggregate_ir.replace('fastcc','ccc'),
              definition=aggregate_base, requested='aggregate_helper', exported=True)
        check('scalar-only record argument and result C registers', body=aggregate_ir,
              definition=aggregate_base, requested='aggregate_helper', exported=True)
        subprocess.run(['llvm-dis-18',work/'output.bc','-o',work/'aggregate-exported.ll'],check=True)
        subprocess.run(['llvm-link-18',work/'output.bc','-o',work/'aggregate-exported.bc'],check=True)
        (work/'aggregate-source.c').write_text(aggregate)
        (work/'aggregate-source.bc').write_bytes((work/'body.bc').read_bytes())
        subprocess.run(['clang-18','-O2','-g','-emit-llvm','-DPHYSICAL_CONTROL','-c',
                        work/'aggregate-source.c','-o',work/'aggregate-caller.bc'],check=True,capture_output=True)
        subprocess.run(['llvm-link-18',work/'aggregate-exported.bc','--override='+str(work/'aggregate-caller.bc'),
                        '-o',work/'aggregate-control.bc'],check=True,capture_output=True)
        (work/'aggregate-driver.c').write_text('''struct box { unsigned long value; };
typedef struct { unsigned low,high; } value_record;
extern value_record aggregate_original(unsigned long, struct box *);
extern unsigned long __ebpfos_native_abi_aggregate_helper(unsigned long, struct box *);
int main(void) { for(unsigned long i=0;i<4096;i++) {
 unsigned long bits=(i*0x12345678UL)<<32 | (i*7919); struct box a={i},b={i};
 value_record x=aggregate_original(bits,&a); unsigned long y=__ebpfos_native_abi_aggregate_helper(bits,&b);
 if(x.low!=(unsigned)y || x.high!=(unsigned)(y>>32) || a.value!=b.value)return 1;
} return 0; }
''')
        subprocess.run(['clang-18',work/'aggregate-exported.bc',work/'aggregate-driver.c',
                        '-o',work/'aggregate-differential'],check=True,capture_output=True)
        subprocess.run([work/'aggregate-differential'],check=True)
        checks.append('4096 scalar-record argument, result and store host comparisons')
        check('scalar record parameter contract refuses', body=aggregate_ir,
              definition=aggregate_base+'NATIVE_ARG(aggregate_helper, 0, "__nonnull")\n',requested='aggregate_helper')
        check('scalar record physical width mismatch refuses', body=aggregate_ir.replace('size: 64,', 'size: 32,'),
              definition=aggregate_base,requested='aggregate_helper')
        incomplete='\n'.join(line for line in aggregate_ir.splitlines()
                             if 'metadata !DIExpression' not in line or 'DW_OP_LLVM_fragment, 32, 32)' not in line)
        check('incomplete physical register fragments refuse', body=incomplete,
              definition=aggregate_base,requested='aggregate_helper')
        check('shifted physical register fragment refuses',
              body=aggregate_ir.replace('DW_OP_LLVM_fragment, 32, 32)', 'DW_OP_LLVM_fragment, 16, 32)'),
              definition=aggregate_base,requested='aggregate_helper')
        bitfields = '''struct box { unsigned long value, other; };
typedef struct { unsigned low32:16; signed delta32:7; unsigned flag32:1; } bits32;
typedef struct { unsigned long low64:48; signed long delta64:11; unsigned long flag64:1; } bits64;
static __attribute__((noinline)) bits32 bits32_helper(struct box *p, unsigned long x) {
 p->value ^= x*13; p->other += p->value;
 return (bits32){(unsigned)x,(int)(x>>17),(unsigned)(p->other>>9)};
}
static __attribute__((noinline)) bits64 bits64_helper(struct box *p, unsigned long x) {
 p->other ^= x*17; p->value += p->other;
 return (bits64){x,(long)(x>>41),p->value>>7};
}
bits32 bits32_original(struct box *p, unsigned long x) { return bits32_helper(p,x); }
bits64 bits64_original(struct box *p, unsigned long x) { return bits64_helper(p,x); }
'''
        compile_body(bitfields)
        bitfield_ir = subprocess.check_output(['llvm-dis-18',work/'body.bc','-o','-']).decode()
        bitfield_base = ('NATIVE_FUNCTION(bits32_helper, bits32_helper, 0)\n'
                         'NATIVE_FUNCTION(bits64_helper, bits64_helper, 0)\n')
        check('bounded signed/unsigned bitfield result registers', body=bitfield_ir,
              definition=bitfield_base, requested='bits32_helper\nbits64_helper', exported=2)
        (work/'bitfield-exported.bc').write_bytes((work/'output.bc').read_bytes())
        (work/'bitfield-source.bc').write_bytes((work/'body.bc').read_bytes())
        subprocess.run(['llvm-diff-18',work/'body.bc',work/'output.bc',
                        'bits32_helper','bits64_helper','bits32_original','bits64_original'],
                       check=True,capture_output=True)
        checks.append('original bitfield bodies and callers remain unchanged')
        def bitfield_change(field, old, new):
            lines=bitfield_ir.splitlines(True); changed=0
            for i,line in enumerate(lines):
                if 'name: "'+field+'"' in line and 'DIFlagBitField' in line:
                    lines[i]=line.replace(old,new); changed+=lines[i]!=line
            assert changed==1,(field,old)
            return ''.join(lines)
        check('overlapping bitfields refuse',
              body=bitfield_change('delta32','offset: 16','offset: 8'),
              definition=bitfield_base,requested='bits32_helper')
        check('zero-width described bitfield refuses',
              body=bitfield_change('low32','size: 16','size: 0'),
              definition=bitfield_base,requested='bits32_helper')
        check('bitfield exceeds underlying integer width refuses',
              body=bitfield_change('delta32','size: 7','size: 33'),
              definition=bitfield_base,requested='bits32_helper')
        check('bitfield result width mismatch refuses',
              body=re.sub(r'(DICompositeType\(tag: DW_TAG_structure_type,[^\n]*?)size: 32,',
                          r'\1size: 64,',bitfield_ir),
              definition=bitfield_base,requested='bits32_helper')
        check('unmoved pointer argument contracts remain',body=bitfield_ir,
              definition=bitfield_base+'NATIVE_ARG(bits32_helper, 0, "__nonnull")\n',
              requested='bits32_helper',exported=True)
        (work/'bitfield-driver.c').write_text('''#include <stdio.h>
struct box { unsigned long value,other; };
typedef struct { unsigned low:16; signed delta:7; unsigned flag:1; } bits32;
typedef struct { unsigned long low:48; signed long delta:11; unsigned long flag:1; } bits64;
extern bits32 bits32_original(struct box *,unsigned long);
extern bits64 bits64_original(struct box *,unsigned long);
extern unsigned __ebpfos_native_abi_bits32_helper(struct box *,unsigned long);
extern unsigned long __ebpfos_native_abi_bits64_helper(struct box *,unsigned long);
int main(void) {
 unsigned long seed=0x81923912aUL;
 for(unsigned i=0;i<16384;i++) {
  seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
  struct box a={seed,~seed},b=a; bits32 x=bits32_original(&a,seed);
  unsigned y=__ebpfos_native_abi_bits32_helper(&b,seed);
  int delta=(int)(y<<9)>>25;
  if(x.low!=(y&65535) || x.delta!=delta || x.flag!=((y>>23)&1) ||
     a.value!=b.value || a.other!=b.other)return 1;
  bits64 z=bits64_original(&a,~seed);unsigned long v=__ebpfos_native_abi_bits64_helper(&b,~seed);
  long wide=(long)(v<<5)>>53;
  if(z.low!=(v&0xffffffffffffUL) || z.delta!=wide || z.flag!=((v>>59)&1) ||
     a.value!=b.value || a.other!=b.other)return 2;
 }
 puts("complete_result_store_pairs,32768\\ndifferences,0");return 0;
}
''')
        subprocess.run(['clang-18','-O2','-static',work/'bitfield-exported.bc',
                        work/'bitfield-driver.c','-o',work/'bitfield-family'],check=True,capture_output=True)
        result=subprocess.check_output([work/'bitfield-family']).decode()
        assert result=='complete_result_store_pairs,32768\ndifferences,0\n',result
        checks.append('32768 signed/unsigned bitfield results and complete store host pairs')
        # A pointer record may use its unchanged pointer register, never a
        # scalar native description just because the storage width matches.
        pointer_record='''struct pointer_record { void *p; };
static __attribute__((noinline)) unsigned long pointer_helper(struct pointer_record v) {
 return (unsigned long)v.p;
}
unsigned long pointer_original(void *p) { return pointer_helper((struct pointer_record){p}); }
'''
        compile_body(pointer_record)
        pointer_ir=subprocess.check_output(['llvm-dis-18',work/'body.bc','-o','-']).decode()
        check('pointer-bearing value record preserves its pointer', body=pointer_ir,
              definition='NATIVE_FUNCTION(pointer_helper, pointer_helper, 0)\n',requested='pointer_helper',exported=True)
        projected=subprocess.check_output(['llvm-dis-18',work/'output.bc','-o','-']).decode()
        assert '@__ebpfos_native_abi_pointer_helper(ptr' in projected
        if args.merge_tool:
            merge=args.merge_tool.resolve()
            original=('NATIVE_FUNCTION(helper, helper, KF_DESTRUCTIVE)\n'
                      'NATIVE_ARG(helper, 1, "arg:nonnull")\n'
                      'NATIVE_ALIAS("source.alias", helper)\n'
                      'NATIVE_FUNCTION(other, other, KF_SLEEPABLE)\n'
                      'NATIVE_PROTOTYPE(other)\n'
                      'NATIVE_STATIC_CALL(source_call, native_call, ops, slot, 0)\n')
            replacement=('NATIVE_FUNCTION(helper, exported, KF_DESTRUCTIVE)\n'
                         'NATIVE_ARG(exported, 1, "arg:nonnull")\n')
            (work/'merge-original.def').write_text(original)
            def merge_check(label,fragment,accept=True,extra=()):
                (work/'merge-fragment.def').write_text(fragment)
                p=subprocess.run([merge,work/'merge-original.def',work/'merged.def',
                                  work/'merge-fragment.def',*extra],capture_output=True)
                (work/(label+'.log')).write_bytes(p.stdout+p.stderr)
                assert (p.returncode==0)==accept,label
                checks.append(label)
            merge_check('complete registration directives survive',replacement)
            merged=(work/'merged.def').read_text()
            assert 'NATIVE_PROTOTYPE(other)' in merged
            assert 'NATIVE_ALIAS("source.alias", exported)' in merged
            assert 'NATIVE_STATIC_CALL(source_call, native_call, ops, slot, 0)' in merged
            assert 'NATIVE_ARG(exported, 1, "arg:nonnull")' in merged
            merge_check('lost buffer or lifetime contract refuses',replacement.splitlines()[0]+'\n',False)
            merge_check('changed parameter contract refuses',replacement.replace('arg:nonnull','arg:nullable'),False)
            merge_check('changed native flags refuse',replacement.replace('KF_DESTRUCTIVE','0'),False)
            merge_check('undeclared replacement refuses',replacement.replace('helper, exported','absent, exported'),False)
            merge_check('repeated replacement refuses',replacement,False,[work/'merge-fragment.def'])
        print(json.dumps({'controls': len(checks), 'host_cases': 4096, 'complete_host_cases': 4096,
                          'aggregate_host_cases': 4096,
                          'status': 'PASS', 'checks': checks}, indent=2))


if __name__ == '__main__':
    main()
