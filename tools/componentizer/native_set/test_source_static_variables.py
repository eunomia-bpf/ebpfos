#!/usr/bin/env python3
"""Renamed file and function statics bind to the same native C declaration."""
import argparse
import gzip
import json
from pathlib import Path
import re
import subprocess

SOURCE='''typedef unsigned long word;
struct flag {word mask;const char *name;};
static const struct flag flags[3]={{1,"A"},{2,"B"},{4,"C"}};
static const char states[4]="ABC";
static word numbers[3]={11,13,17};
static word matrix[2][2]={{19,23},{29,31}};
static struct flag record={37,"D"};
static word scalar=41;
word observe(word i){return flags[i%3].mask+(unsigned char)flags[i%3].name[0]+states[i%3]+numbers[i%3]+matrix[i%2][i%2]+record.mask+scalar;}
int main(void){return observe(1);}
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ['encoder','after','out']:parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--before-has-source-lookup',action='store_true',
                        help='compare against the existing read-use-only lookup')
    parser.add_argument('--before',type=Path)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True);commands=[];rows=[]
    def run(label,argv,allow=False):
        argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True)
        commands.append(dict(label=label,argv=argv,rc=result.returncode))
        (args.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (args.out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
        if not allow:result.check_returncode()
        return result
    root=Path(__file__).resolve().parents[3];generator=args.out/'generator'
    run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),
        Path(__file__).with_name('test_direct_storage.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',generator])
    names={'flags','states','numbers','matrix','record','scalar'}
    use_cases={'writer':'scalar','escape':'numbers','call':'numbers',
               'publication':'scalar','atomic':'scalar','volatile-store':'scalar',
               'pointer-store':'record'}
    for case in ['poc','unrelated-spelling','existing','checksum','line','name','local-scope',
                 'nested-scope','wrong-function','wrong-function-line','same-line-functions',
                 *use_cases,'duplicate-source','extent','type']:
        folder=args.out/case;folder.mkdir(exist_ok=True);source=SOURCE
        if case=='writer':source+='void change(void){scalar=0;}\n'
        if case=='escape':source+='void sink(word *p){asm volatile(""::"r"(p):"memory");} void escape(void){sink(numbers);}\n'
        if case=='call':source+='word consume(const word *p){return p[0];} word called(void){return consume(numbers);}\n'
        if case=='publication':source+='word *publish(void){return &scalar;}\n'
        if case=='atomic':source+='word atomic_change(word v){return __atomic_fetch_add(&scalar,v,__ATOMIC_RELAXED);}\n'
        if case=='volatile-store':source+='void volatile_change(word v){*(volatile word *)&scalar=v;}\n'
        if case=='pointer-store':source+='void pointer_change(const char *v){record.name=v;}\n'
        if case in ['local-scope','nested-scope','wrong-function','wrong-function-line']:
            source=source.replace('static word scalar=41;','').replace('word observe(word i){','word observe(word i){static word scalar=41;')
        if case=='nested-scope':
            source=source.replace('word observe(word i){static word scalar=41;',
                'word observe(word i){if(i<1000){static word scalar=41;').replace('+scalar;}','+scalar;}return 0;}')
        if case=='same-line-functions':
            source+='word alpha(void){static word stamp=43;return stamp;} word beta(void){static word stamp=47;return stamp;}\n'
        file=folder/'source.c';file.write_text(source)
        run(case+'-native',['clang-18','-g','-gdwarf-5','-O0','-no-pie',file,'-o',folder/'native'])
        run(case+'-vocabulary',[generator,folder/'native','poc',folder/'vocabulary.btf'])
        run(case+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(folder/'vocabulary.btf'),folder/'native',folder/'image'])
        run(case+'-encoder',[args.encoder.resolve(),folder/'image',folder/'vocabulary.btf',folder/'native.btf'])
        run(case+'-native-types',['llvm-objcopy-18','--update-section=.BTF='+str(folder/'native.btf'),folder/'image',folder/'typed-image'])
        run(case+'-source',['clang-18','-target','bpf','-g','-O0','-S','-emit-llvm',file,'-o',folder/'source.ll'])
        text=(folder/'source.ll').read_text();spelling={}
        case_names=names|({'alpha.stamp','beta.stamp'}if case=='same-line-functions'else set())
        for index,name in enumerate(sorted(case_names)):
            actual='observe.scalar'if case in ['local-scope','nested-scope','wrong-function','wrong-function-line']and name=='scalar'else name
            renamed=actual if case=='existing'else 'compiler_'+str(index)if case=='unrelated-spelling'else actual+'.source.314'
            spelling[actual]=renamed;text=re.sub(r'@'+re.escape(actual)+r'(?=[^a-zA-Z0-9_.$]|$)','@'+renamed,text)
        if case=='checksum':text=re.sub(r'checksum: "[0-9a-f]{32}"','checksum: "'+('c'*32)+'"',text)
        if case=='line':text=re.sub(r'(!DIGlobalVariable\([^\n]*line: )(\d+)',lambda m:m[1]+str(int(m[2])+1),text)
        if case=='name':text=text.replace('!DIGlobalVariable(name: "scalar",','!DIGlobalVariable(name: "other",')
        if case=='wrong-function':text=text.replace('!DISubprogram(name: "observe",','!DISubprogram(name: "different",')
        if case=='wrong-function-line':
            text=re.sub(r'(!DISubprogram\(name: "observe",[^\n]*?line: )(\d+)',lambda m:m[1]+str(int(m[2])+1),text)
        if case=='extent':text,count=re.subn(r'(@scalar.source.314 = internal global )i64',r'\1i32',text);assert count==1
        if case=='type':
            text,count=re.subn(r'(!DIGlobalVariable\(name: "scalar",[^\n]*type: )!\d+',r'\1!999999',text);assert count==1
            text+='\n!999999 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)\n'
        if case=='duplicate-source':
            line=next(line for line in text.splitlines()if line.startswith('@scalar.source.314 ='))
            start=re.search(r'^@',text,re.M).start()
            text=text[:start]+line.replace('@scalar.source.314','@another_source_allocation',1)+'\n'+text[start:]
        (folder/'input.ll').write_text(text)
        functions=re.findall(r'^define [^\n]*@(\w+)\(',text,re.M)
        expected=names if case in ['poc','unrelated-spelling','existing','local-scope','nested-scope',*use_cases]else set()if case in ['checksum','line']else names-{'scalar'}
        if case=='same-line-functions':expected=case_names
        if 'observe.scalar' in spelling and 'scalar' in expected:expected=(expected-{'scalar'})|{'observe.scalar'}
        for arm,tool in [('before',args.before),('after',args.after)]:
            if tool is None:continue
            output=folder/(arm+'.bc');result=run(case+'-'+arm,[tool.resolve(),folder/'input.ll',folder/'typed-image',output])
            bindings=json.loads(result.stdout);bound={row['symbol']for row in bindings if row['status']=='typed kernel symbol'}
            if arm=='after' or (arm=='before' and args.before_has_source_lookup):
                wanted=expected
                if arm=='before' and case in use_cases:wanted=names-{use_cases[case]}
            else:wanted=names if case=='existing'else set()
            assert bound==wanted,(case,arm,bound,wanted,bindings)
            run(case+'-'+arm+'-text',['llvm-dis-18',output,'-o',folder/(arm+'.ll')])
            restored=(folder/(arm+'.ll')).read_text()
            # Native names are recovered for ordinary relocations as well
            # as typed bindings, including a mismatched storage extent.
            for native,old in spelling.items():
                restored=re.sub(r'@'+re.escape(native)+r'(?=[^a-zA-Z0-9_.$]|$)','@'+old,restored)
            (folder/(arm+'-projected.ll')).write_text(restored)
            run(case+'-'+arm+'-functions',['llvm-diff-18',folder/'input.ll',folder/(arm+'-projected.ll'),*functions])
            strict=folder/(arm+'-strict.bc');result=run(case+'-'+arm+'-strict',[tool.resolve(),folder/'input.ll',folder/'typed-image',strict,'--require-bound'],True)
            assert (result.returncode==0)==(arm=='after' or wanted==set(spelling)),(case,arm,result.returncode)
            if result.returncode:assert result.returncode==6 and not strict.exists()
            repeat=folder/(arm+'-repeat.bc');run(case+'-'+arm+'-repeat',[tool.resolve(),output,folder/'typed-image',repeat])
            run(case+'-'+arm+'-idempotent',['llvm-diff-18',output,repeat])
            rows.append(dict(case=case,arm=arm,bound=len(bound),source_functions_preserved=len(functions),strict_rc=result.returncode,executed=False))
    # One header declaration can denote different objects in different TUs.
    # Keep the optimized-out native instance as unresolved evidence, rather
    # than selecting the other TU's sole allocated copy.
    for case in ['header-instance','header-function-instance']:
        folder=args.out/case;folder.mkdir(exist_ok=True)
        (folder/'shared.h').write_text('static unsigned long common = INITIAL;\n' if case=='header-instance' else
            'static unsigned long read_header(void){static unsigned long common=INITIAL;return READ;}\n')
        for unit,initial,expression in [('one',1,'*(volatile unsigned long *)&common'),('two',2,'common')]:
            body=expression if case=='header-instance' else 'read_header()'
            (folder/(unit+'.c')).write_text(f'#define INITIAL {initial}\n#define READ ({expression})\n#include \"shared.h\"\nunsigned long {unit}(void){{return {body};}}\n')
        (folder/'main.c').write_text('#include <stdio.h>\nunsigned long one(void),two(void); int main(void){printf("%lu,%lu\\n",one(),two());return 0;}\n')
        run(case+'-native',['clang-18','-O2','-g','-gdwarf-5','-no-pie',
            folder/'one.c',folder/'two.c',folder/'main.c','-o',folder/'native'])
        assert run(case+'-native-values',[folder/'native']).stdout==b'1,2\n'
        run(case+'-vocabulary',[generator,folder/'native','poc',folder/'vocabulary.btf'])
        run(case+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(folder/'vocabulary.btf'),folder/'native',folder/'image'])
        run(case+'-encoder',[args.encoder.resolve(),folder/'image',folder/'vocabulary.btf',folder/'native.btf'])
        run(case+'-native-types',['llvm-objcopy-18','--update-section=.BTF='+str(folder/'native.btf'),folder/'image',folder/'typed-image'])
        run(case+'-source',['clang-18','-target','bpf','-O0','-g','-S','-emit-llvm',folder/'two.c','-o',folder/'source.ll'])
        symbol='common' if case=='header-instance' else 'read_header.common'
        text=re.sub(r'@'+re.escape(symbol)+r'(?=[^a-zA-Z0-9_.$]|$)','@common.source.instance',(folder/'source.ll').read_text())
        (folder/'input.ll').write_text(text)
        for arm,tool in [('before',args.before),('after',args.after)]:
            if tool is None:continue
            output=folder/(arm+'.bc')
            result=run(case+'-'+arm,[tool.resolve(),folder/'input.ll',folder/'typed-image',output])
            bindings=json.loads(result.stdout)
            bound=[r for r in bindings if r['status']=='typed kernel symbol']
            unsafe=case=='header-instance'and arm=='before'and args.before_has_source_lookup
            assert len(bound)==int(unsafe),(arm,bindings)
            restored=run(case+'-'+arm+'-text',['llvm-dis-18',output,'-o','-']).stdout.decode()
            if bound:restored=re.sub(r'@common(?=[^a-zA-Z0-9_.$]|$)','@common.source.instance',restored)
            (folder/(arm+'-projected.ll')).write_text(restored)
            run(case+'-'+arm+'-body',['llvm-diff-18',folder/'input.ll',folder/(arm+'-projected.ll'),'two'])
            result=run(case+'-'+arm+'-strict',[tool.resolve(),folder/'input.ll',folder/'typed-image',folder/(arm+'-strict.bc'),'--require-bound'],True)
            assert result.returncode==(0 if arm=='after' or unsafe else 6),(arm,result.returncode)
            assert arm=='after' or unsafe or not(folder/(arm+'-strict.bc')).exists()
            rows.append(dict(case=case,arm=arm,bound=len(bound),
                             source_functions_preserved=1,strict_rc=result.returncode,executed=False))
    (args.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(rows))
