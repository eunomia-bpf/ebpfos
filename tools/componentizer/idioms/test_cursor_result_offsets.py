#!/usr/bin/env python3
"""Same-object writer results retain their pointer meaning across unit ABIs."""
import argparse, csv, json, re, subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
typedef unsigned char byte;
extern byte *unknown(byte *);
__attribute__((noinline,returns_nonnull)) byte *fixed(byte *p,word n) {
 p[3]=(byte)n;return n&1 ? p+4:p+2;
}
__attribute__((noinline)) byte *indexed(word n,byte *p) {
 p[7]=(byte)n;return p+(int)(n&7);
}
__attribute__((noinline)) byte *loop(byte *p,word n) {
 byte *q=p;
 #pragma clang loop unroll(disable)
 for(unsigned i=0;i<8;++i) {*(volatile byte *)q++=(byte)n;if((n>>i)&1)*q++=(byte)i;}
 *q=0;return q;
}
byte *zero(byte *p) {p[3]=1;return p;}
word caller(byte *p,word n) {return (word)(fixed(p,n)-p);}
byte *optional(byte *p,word n) {p[3]=1;return n ? p+4:0;}
byte *foreign(byte *p,byte *q) {p[3]=1;return q;}
byte *dynamic(byte *p,word n) {p[n]=1;return p+n;}
byte *negative(byte *p) {p[3]=1;return p-1;}
byte *forward(byte *p) {p[3]=1;return unknown(p);}
byte *readonly(byte *p) {return p+4;}
byte *tagged(byte *p __attribute__((btf_decl_tag("owner")))) {p[3]=1;return p+4;}
byte *const_view(const byte *p) {((byte *)p)[3]=1;return (byte *)p+4;}
byte *escaped(byte *p) {p[3]=1;return p+4;}
byte *(*callback)(byte *)=escaped;
byte *large(byte *p,word n) {
 #pragma clang loop unroll(disable)
 for(unsigned i=0;i<512;++i) {*(volatile byte *)p++=(byte)n;if((n>>(i&7))&1)*p++=1;}
 *p=0;return p;
}
'''

def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--units', type=Path, required=True)
    p.add_argument('--linker', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); commands = []
    def run(label, argv, failure=False):
        argv = list(map(str, argv)); result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, returncode=result.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        (a.out/(label+'.log')).write_text(result.stdout+result.stderr)
        if failure: assert result.returncode != 0, label
        else: result.check_returncode()
        return result.stdout+result.stderr
    def signature(text, name):
        return next(line for line in text.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
    def body(text, name):
        return re.search(r'^define [^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}', text, re.M|re.S).group(1)
    (a.out/'source.c').write_text(SOURCE)
    run('source', ['clang-18','-target','bpf','-O2','-g','-fno-delete-null-pointer-checks',
        '-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    for before, after in [('source.bc','prepared'),('prepared/linked.bc','twice')]:
        run(after, [a.units.resolve(),'--prepare','--input',a.out/before,'--out',a.out/after])
        run(after+'-verify', ['opt-18','-passes=verify',a.out/after/'linked.bc','-disable-output'])
    original = run('original-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
    revised = run('revised-ir',['llvm-dis-18',a.out/'prepared/linked.bc','-o','-'])
    twice = run('twice-ir',['llvm-dis-18',a.out/'twice/linked.bc','-o','-'])
    for name in ('fixed','indexed','loop','zero'):
        assert re.match(r'define .*i64 @'+name, signature(revised,name)), name
        assert 'ebpfos.source.value-abi' in signature(revised,name), name
        assert 'ret ptr' not in body(revised,name), name
        assert body(revised,name).count('store ') == body(original,name).count('store '), name
        assert body(revised,name).count('store volatile ') == body(original,name).count('store volatile '), name
        assert body(revised,name) == body(twice,name), name
    assert 'phi i64' in body(revised,'loop')
    assert 'call i64 @fixed' in body(revised,'caller') and 'getelementptr i8' in body(revised,'caller')
    for name in ('optional','foreign','dynamic','negative','forward','readonly','tagged','const_view','escaped','large'):
        assert re.match(r'define .*ptr @'+name,signature(revised,name)),name
    run('extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--out',a.out/'units'])
    rows = list(csv.DictReader((a.out/'units/functions-0.tsv').open(),delimiter='\t'))
    ids = {row['function']:row['id'] for row in rows}
    caller = run('caller-ir',['llvm-dis-18',a.out/'units'/(ids['caller']+'.bc'),'-o','-'])
    declaration = next(line for line in caller.splitlines() if line.startswith('declare ') and '@fixed(' in line)
    assert 'i64 @fixed' in declaration and '!ebpfos.source.value-abi' in declaration
    callee = run('callee-ir',['llvm-dis-18',a.out/'units'/(ids['fixed']+'.bc'),'-o','-'])
    (a.out/'members').write_text('caller\nfixed\n')
    for label, text in [('matching',callee),('missing',callee.replace('"ebpfos.cursor.result"="0"','')),
                        ('other-input',callee.replace('"ebpfos.cursor.result"="0"','"ebpfos.cursor.result"="1"'))]:
        (a.out/(label+'.ll')).write_text(text)
        run(label+'-ir',['opt-18','-passes=verify',a.out/(label+'.ll'),'-o',a.out/(label+'.bc')])
        (a.out/'index.tsv').write_text('function\tunit\ncaller\tunits/'+ids['caller']+'.bc\nfixed\t'+label+'.bc\n')
        run(label+'-link',[a.linker.resolve(),'--members',(a.out/'members').resolve(),
            '--units',(a.out/'index.tsv').resolve(),'--out',(a.out/(label+'-linked.bc')).resolve(),
            '--graph',(a.out/(label+'-graph.tsv')).resolve()], failure=label!='matching')
    summary = dict(offset_results=4,excluded_results=10,loop_phi=True,source_stores_preserved=True,
        idempotent=True,extracted_source_types=True,linker_rejects_return_convention_mismatch=True,
        admission_claim=False,execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary))

if __name__ == '__main__': main()
