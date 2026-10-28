"""Real ELF/BTF final-link storage controls; no kernel execution."""

from pathlib import Path

import subprocess,gzip,json,shutil,sys,importlib.util,struct

import argparse

root=Path(__file__).resolve().parents[3]

rows=[]

commands=[]

def run(label,argv,expected=0):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True);(r/(label+'.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));commands.append(dict(label=label,argv=argv,rc=q.returncode));(r/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert q.returncode==expected,(label,q.returncode,q.stderr.decode());return q


def main():
    global a, case, current, d, decl, extra, finalizer, fixture, init, p, prefix, qual, r, rejected, source
    p=argparse.ArgumentParser(description="Final linked storage coordinates preserve types and refuse changed allocations")
    p.add_argument('--finalizer',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    r=a.out.resolve()
    r.mkdir(exist_ok=True,parents=True)
    fixture=r/'storage-fixture'
    finalizer=a.finalizer.resolve()
    run('build-fixture',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),root/'tools/componentizer/native_set/test_retained_storage.cpp','-l:libbpf.so.1','-lelf','-lz','-o',fixture])
    for case in ['moved','readonly','bss','absent','size','section','ambiguous','stripped']:
     d=r/case;d.mkdir(exist_ok=True);qual='const 'if case=='readonly'else'';init=''if case=='bss'else'={23}';decl=qual+'struct cell retained_anchor'+init+';';source='struct cell {int value;};\n'+decl+'\nint retained_entry(int x){return x+1;}\nint main(void){return *(volatile const int *)&retained_anchor+retained_entry(1);}\n';(d/'before.c').write_text(source);run(case+'-before',['clang-18','-g','-O0','-no-pie',d/'before.c','-o',d/'before']);run(case+'-vocabulary',[fixture,d/'before',d/'types.btf',*(['--const-anchor']if case=='readonly'else[])])
     vocabulary=bytearray((d/'types.btf').read_bytes())
     struct.pack_into('<I',vocabulary,20,struct.unpack_from('<I',vocabulary,20)[0]+256)
     (d/'types.btf').write_bytes(vocabulary+bytes(256))
     prefix='const unsigned char prefix[37]={1};\n'if case=='readonly'else'unsigned char prefix[37]'+(';'if case=='bss'else'={1};')+'\n';current=prefix+source;extra=[]
     if case=='size':current=current.replace('struct cell {int value;}','struct cell {long value;}')
     if case=='section':current=current.replace('retained_anchor={23}','retained_anchor __attribute__((section(".other")))={23}')
     if case=='ambiguous':
      current=current.replace('struct cell retained_anchor','static struct cell retained_anchor');(d/'other.c').write_text('struct cell {int value;};static struct cell retained_anchor={31};int other(void){return retained_anchor.value;}');extra=[d/'other.c']
     if case=='absent':current=current.replace(decl,'').replace('*(volatile const int *)&retained_anchor+','')
     (d/'current.c').write_text(current);run(case+'-current',['clang-18','-g','-O0','-no-pie',d/'current.c',*extra,'-o',d/'machine'])
     if case=='stripped':run(case+'-strip',['llvm-strip-18','--strip-all',d/'machine'])
     rejected=case in['size','section','ambiguous','stripped'];run(case+'-relocate',[finalizer,d/'machine',d/'types.btf',d/'after.btf'],7 if rejected else 0)
     if rejected:assert not(d/'after.btf').exists()
     else:
      assert(d/'types.btf').stat().st_size==(d/'after.btf').stat().st_size
      run(case+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/'after.btf'),d/'machine',d/'image'])
      run(case+'-repeat',[finalizer,d/'image',d/'image',d/'repeat.btf']);assert(d/'after.btf').read_bytes()==(d/'repeat.btf').read_bytes()
     rows.append(dict(case=case,rejected=int(rejected),rc=7 if rejected else 0,partial_output=0,passed=1))
    (r/'outcomes.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(rows)
