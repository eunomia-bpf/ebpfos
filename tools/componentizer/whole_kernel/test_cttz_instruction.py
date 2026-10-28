"""Instruction binding/fallback controls; no timing or native KOp execution."""

from pathlib import Path

import argparse,subprocess,gzip,json,os

rows=[]


def main():
    global a, args, env, expected, intrinsic, ir, mode, name, out, p, q, source, table, value, want, width
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out
    out.mkdir(exist_ok=True,parents=True)
    for mode,table in [('bound','!{!0}'),('missing','!{}')]:
     for intrinsic,width in [('cttz',64),('cttz',32),('ctlz',64)]:
      name=f'{mode}-{intrinsic}{width}';source=f'''!ebpfos.koperation.bindings={table}
    !0=!{{!"tzcnt64",i32 42}}
    declare i{width} @llvm.{intrinsic}.i{width}(i{width},i1 immarg)
    define i{width} @value(i{width} %x) {{
     %count=call i{width} @llvm.{intrinsic}.i{width}(i{width} %x,i1 false)
     ret i{width} %count
    }}
    ''';(out/(name+'.ll')).write_text(source);args=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-lower-cttz,verify',out/(name+'.ll'),'-o',out/(name+'.bc')];env=dict(os.environ,P_X86_KOP_TZCNT64_BTF_ID='99');q=subprocess.run(list(map(str,args)),capture_output=True,env=env);q.check_returncode();ir=subprocess.check_output(['llvm-dis-18',out/(name+'.bc'),'-o','-'],text=True);want=mode=='bound' and intrinsic=='cttz' and width==64;assert ('!ebpfos.koperation.func' in ir)==want;
      if want:
       # Read-only R1 is specific to the registered TZCNT proof/native pair;
       # result, source-memory-free marker and scratch clobbers remain intact.
       assert '\"={r0},{r1},~{r2},~{r3},~{r4},~{r5},~{memory}\"' in ir
       assert 'ebpfos.koperation.source-memory-free' in ir
       assert 'ebpfos.asm.preserves-df' in ir
      subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/(name+'.bc'),'-o',out/(name+'.o')],check=True,capture_output=True);rows.append(dict(case=name,instruction=want))
    for intrinsic,width,value,expected in [('cttz',64,0,64),('cttz',64,1<<63,63),('ctlz',64,0,64),('ctlz',64,1,63),('cttz',32,0,32),('ctlz',32,0,32)]:
     name=f'constant-{intrinsic}{width}-{value}'
     source=f'!ebpfos.koperation.bindings=!{{!0}}\n!0=!{{!"tzcnt64",i32 42}}\ndeclare i{width} @llvm.{intrinsic}.i{width}(i{width},i1 immarg)\ndefine i{width} @value() {{ %n=call i{width} @llvm.{intrinsic}.i{width}(i{width} {value},i1 false)\n ret i{width} %n }}\n'
     (out/(name+'.ll')).write_text(source)
     subprocess.run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-lower-cttz,verify',out/(name+'.ll'),'-o',out/(name+'.bc')],check=True,capture_output=True)
     ir=subprocess.check_output(['llvm-dis-18',out/(name+'.bc'),'-o','-'],text=True)
     assert f'ret i{width} {expected}' in ir
     rows.append(dict(case=name,constant_result=expected))
    (out/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
    print(json.dumps(dict(controls=len(rows),all_passed=True)))
