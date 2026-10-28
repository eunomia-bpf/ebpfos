"""Check probe-only native entry transport and its capability exclusions."""

from pathlib import Path

import argparse,subprocess,gzip,json,ctypes

def run(label,a):
 p=subprocess.run(list(map(str,a)),capture_output=True);(RAW/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,a)),rc=p.returncode,stdout=p.stdout.decode(),stderr=p.stderr.decode())).encode()));p.check_returncode();return p.stdout.decode()

base='''struct state {const long *p;long i;};
__attribute__((noinline)) long callback(struct state *s){return *s->p+s->i;}
extern long unknown(const long*);extern const long *escape;
__attribute__((noinline)) long reader(const long *p){return *p;}
__attribute__((noinline)) long root(const long *p,long i){BODY}
EXTRA
'''

cases=[('read','return *p+i;',1),('outlined','return *p+i;',1),('nested','return p[0][i];',1),('nullable-chain','return p?(p[0]?p[0][i]:-2):-1;',1),('nullable','return p?*p+i:-1;',1),('indexed','return p[i];',1),('volatile','return *(volatile const long*)p;',1),('forwarded','return reader(p)+i;',1),('store','*(long*)p=i;return i;',0),('atomic','return __atomic_load_n(p,5);',1),('escape','escape=p;return *p;',1),('unknown','return unknown(p);',1),('numeric-only','return (unsigned long)p+i;',1),('primitive','return *p;',1),('typed-record','return p->value;',0),('local-state','struct state s={p,i};return callback(&s);',1),('nonnull','return *p;',0),('trusted','return *p;',0),('size-contract','return *p;',0),('caller','return *p;',0),('missing-source','return *p;',0),('source-mismatch','return *p;',0)]

rows=[]

pairs=0


def main():
    global RAW, a, address, args, arm, arr, b, body, contract, d, empty, expected, i, j, lib, mode, name, native, native_source, pairs, parser, result, seed, start, text
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    RAW=args.out.resolve()
    RAW.mkdir(parents=True,exist_ok=True)
    native=RAW/'native.c'
    native.write_text(base.replace('BODY','return p?*p+i:0;').replace('EXTRA','int main(void){return 0;}'))
    run('native',['clang-18','-O1','-g','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',native,'-o',RAW/'native'])
    run('btf',['pahole','-J',RAW/'native'])
    for name,body,expected in cases:
     d=RAW/name;d.mkdir();text=base.replace('BODY',body).replace('EXTRA','long caller(const long *p){return root(p,1);}'if name=='caller'else'')
     if name in ['nested','nullable-chain']:
      text=text.replace('root(const long *p','root(const long *const *p')
      native_source=d/'native.c';native_source.write_text(base.replace('BODY','return 0;').replace('EXTRA','int main(void){return 0;}').replace('root(const long *p','root(const long *const *p'))
      run(name+'-native',['clang-18','-O1','-g','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',native_source,'-o',d/'native']);run(name+'-btf',['pahole','-J',d/'native'])
     if name=='typed-record':
      text='struct object{long value;long next;};\n'+text.replace('root(const long *p','root(struct object *p')
      native_source=d/'native.c';native_source.write_text(text+'\nint main(void){return 0;}')
      run(name+'-native',['clang-18','-O1','-g','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',native_source,'-o',d/'native']);run(name+'-btf',['pahole','-J',d/'native'])
     if name=='source-mismatch':text=text.replace('root(const long *p','root(const unsigned long *p')
     (d/'source.c').write_text(text)
     run(name+'-source',['clang-18','-g','-O1','-fPIC','-fno-semantic-interposition','-emit-llvm','-c',d/'source.c','-o',d/'source.bc'])
     contract={'nonnull':'arg:untrusted,arg:nonnull','trusted':'arg:trusted','size-contract':'arg:untrusted,arg:sz=8'}.get(name,'arg:untrusted');mode='typed'if name in ['primitive','typed-record']else name if name in ['missing-source','outlined']else'erased'
     result=json.loads(run(name+'-control',[args.tool.resolve(),d/'source.bc',(d/'native' if name in ['nested','nullable-chain','typed-record']else RAW/'native'),contract,mode,d/'after.bc',expected]));assert result['changed']==expected and result['repeat']==0 and not result['retained_pointer_profile'];rows.append(dict(control=name,**result))
     if expected and name not in ['atomic','escape','unknown','numeric-only']:
      for arm in ['source','after']:run(name+'-'+arm+'-host',['clang-18','-O1','-fPIC','-shared',d/(arm+'.bc'),'-o',d/(arm+'.so')])
      a=ctypes.CDLL(str(d/'source.so'));b=ctypes.CDLL(str(d/'after.so'))
      for lib in [a,b]:lib.root.argtypes=[ctypes.c_void_p,ctypes.c_long];lib.root.restype=ctypes.c_long
      for seed in range(16):
       arr=(ctypes.c_long*8)(*[seed*17+j for j in range(8)]);start=bytes(arr)
       for i in range(8):
        address=ctypes.pointer(ctypes.cast(arr,ctypes.POINTER(ctypes.c_long)))if name in ['nested','nullable-chain']else arr
        assert a.root(address,i)==b.root(address,i);assert bytes(arr)==start;pairs+=1
      if name in ['nullable','nullable-chain']:assert a.root(None,3)==b.root(None,3)==-1;pairs+=1
      if name=='nullable-chain':
       empty=ctypes.c_void_p();assert a.root(ctypes.byref(empty),3)==b.root(ctypes.byref(empty),3)==-2;pairs+=1
    (RAW/'summary.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
    (RAW/'host-differential.json.gz').write_bytes(gzip.compress(json.dumps(dict(pairs=pairs,differences=0,scope='host original and lowered same C bodies; no KVM claim')).encode()))
    print('controls',len(rows),'pairs',pairs,flush=True)
