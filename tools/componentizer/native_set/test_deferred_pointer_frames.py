from pathlib import Path

import importlib.util,subprocess,os,gzip,json,re

import argparse

commands=[]

def run(label,args,env=None,good=True):
 p=subprocess.run(list(map(str,args)),env=env,capture_output=True,timeout=180);(raw/(label+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr));commands.append(dict(label=label,argv=list(map(str,args)),rc=p.returncode));(raw/'frame-control-commands.json.gz').write_bytes(gzip.compress(json.dumps(commands,indent=2).encode()));
 if good:assert not p.returncode,p.stderr.decode()[-1800:]
 return p

def body(s):
 text=re.search(r'^define [^\n]*@caller\([^\n]*\).*?^}',s,re.M|re.S)[0];text='\n'.join(x for x in text.splitlines() if '@llvm.dbg.' not in x);return re.sub(r'(?:, )?![a-zA-Z.]+ !\d+','',re.sub(r'#\d+','#attributes',text))


def main():
    global after, args, before, d, direct, env, name, new, old, parser, raw, source, text, w
    parser=argparse.ArgumentParser(description='Host pointer-frame/native-call ABI controls; no kernel execution')
    for name in ['work','evidence','plugin','baseline','pahole']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    w=args.work.resolve()
    raw=args.evidence.resolve()
    w.mkdir(exist_ok=True,parents=True)
    raw.mkdir(exist_ok=True,parents=True)
    d=w/'frame-control'
    d.mkdir(exist_ok=True)
    source=d/'pointer.c'
    source.write_text('''
struct object { unsigned long field; };
static __attribute__((always_inline)) inline struct object *native_pointer_frame(void) {
 struct object *value; asm volatile("" : "=r"(value) : : "memory"); return value;
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_pointer_frame) const __attribute__((used)) retained = &native_pointer_frame;
#endif
struct object *caller(void) { return native_pointer_frame(); }
''')
    run('pointer-source',['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',d/'source.bc'])
    run('pointer-reference',['clang-18','-O1','-g','-DRETAIN_ORIGINAL','-emit-llvm','-c',source,'-o',d/'retained.bc'])
    run('pointer-object',['clang-18','-O1','-g','-DRETAIN_ORIGINAL','-c',source,'-o',d/'image.o'])
    run('pointer-btf',[args.pahole.resolve(),'-j1','-J',d/'image.o'])
    (d/'set.def').write_text('NATIVE_INLINE_FUNCTION(native_pointer_frame, native_pointer_frame, KF_RET_NULL)\n')
    env={**os.environ,'EBPFOS_NATIVE_SET':str(d/'set.def'),'EBPFOS_TYPE_BTF':str(d/'image.o'),'EBPFOS_NATIVE_INLINE_IR':str(d/'retained.bc')}
    before=run('pointer-source-dis',['llvm-dis-18',d/'source.bc','-o','-']).stdout.decode()
    old=run('pointer-old-rule',['opt-18','-load-pass-plugin='+str(args.baseline.resolve()),'-passes=ebpfos-native-set,verify',d/'source.bc','-o',d/'before.bc'],env,False)
    assert old.returncode and 'single fixed-argument scalar or void boundary' in old.stderr.decode()
    new=run('pointer-new-rule',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-native-set,verify',d/'source.bc','-o',d/'after.bc'],env)
    assert '"native_inline_frames":0' in new.stdout.decode() and 'refused frame' in new.stderr.decode()
    after=run('pointer-after-dis',['llvm-dis-18',d/'after.bc','-o','-']).stdout.decode()
    assert body(before)==body(after)
    assert 'call ptr @native_pointer_frame' not in after
    source.write_text('''
struct object { unsigned long field; };
extern struct object *native_pointer_frame(void);
struct object *direct_caller(void) { return native_pointer_frame(); }
''')
    run('pointer-direct-source',['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',d/'direct.bc'])
    direct=run('pointer-direct-bind',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-native-set,verify',d/'direct.bc','-o',d/'direct-after.bc'],env)
    assert '"native_calls":1' in direct.stdout.decode()
    text=run('pointer-direct-dis',['llvm-dis-18',d/'direct-after.bc','-o','-']).stdout.decode()
    assert 'section ".ksyms"' in text and 'call ptr @native_pointer_frame' in text
    (raw/'pointer-frame-controls.tar.gz').write_bytes(subprocess.check_output(['tar','-czf','-','-C',str(w),'frame-control']))
    (raw/'test_deferred_pointer_frames.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print('3 host controls pass: old pointer-frame abort, unchanged refused frame, checked direct pointer call',flush=True)
