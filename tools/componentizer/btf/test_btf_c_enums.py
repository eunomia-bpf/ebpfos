#!/usr/bin/env python3
"""Check named enum width/sign preservation through real BTF header emission."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write-contract',required=True,type=Path);p.add_argument('--imports',required=True,type=Path);a=p.parse_args()
 def run(argv,ok=True):
  r=subprocess.run([str(x) for x in argv],capture_output=True)
  if ok and r.returncode:raise RuntimeError(r.stderr.decode())
  return r
 with tempfile.TemporaryDirectory(prefix='btf-c-enums-') as temporary:
  w=Path(temporary)
  source='''
enum u8_kind {U8_ZERO=0,U8_LAST=6} __attribute__((packed));
enum s8_kind {S8_MIN=-128,S8_LAST=7} __attribute__((packed));
enum u16_kind : unsigned short {U16_ZERO=0,U16_LAST=7};
enum s16_kind : short {S16_MIN=-32768,S16_LAST=7};
enum u32_kind : unsigned int {U32_ZERO=0,U32_LAST=7};
enum s32_kind : int {S32_MIN=-1,S32_LAST=7};
enum u64_kind : unsigned long long {U64_ZERO=0,U64_LAST=7};
enum s64_kind : long long {S64_MIN=-1,S64_LAST=7};
struct envelope {enum u8_kind u8;enum s8_kind s8;enum u16_kind u16;enum s16_kind s16;enum u32_kind u32;enum s32_kind s32;enum u64_kind u64;enum s64_kind s64;};
unsigned evaluate(struct envelope *p){return p->u8;}
'''
  (w/'source.c').write_text(source)
  common=['clang-18','-target','bpf','-O2','-g','-fno-eliminate-unused-debug-types']
  run([*common,'-c',w/'source.c','-o',w/'source.o']);run([*common,'-emit-llvm','-c',w/'source.c','-o',w/'source.bc'])
  run([a.write_contract,'--audit-only','--input',w/'source.bc','--out',w/'audited.bc','--report',w/'writes.tsv','--btf',w/'source.o','--header',w/'fixture.h','--type','envelope'])
  text=(w/'fixture.h').read_text()
  for name,base in [('u8','unsigned char'),('s8','signed char'),('u16','unsigned short'),('s16','short'),('u32','unsigned int'),('s32','int'),('u64','unsigned long long'),('s64','long long')]:assert f'enum {name}_kind : {base} {{' in text,(name,text)
  tail='\nextern unsigned evaluate(struct envelope *);unsigned use(struct envelope *p){return evaluate(p);}\n'
  (w/'caller.c').write_text(text+tail);run([*common,'-emit-llvm','-c',w/'caller.c','-o',w/'caller.bc']);run([a.imports,w/'caller.bc',w/'bound.bc',w/'source.bc'])
  failures=[]
  for name,before,after in [('u8_sign','enum u8_kind : unsigned char','enum u8_kind : signed char'),('u16_sign','enum u16_kind : unsigned short','enum u16_kind : short'),('u64_sign','enum u64_kind : unsigned long long','enum u64_kind : long long'),('enum_value','U8_LAST = 6','U8_LAST = 5')]:
   assert before in text;(w/'bad.c').write_text(text.replace(before,after,1)+tail);run([*common,'-emit-llvm','-c',w/'bad.c','-o',w/'bad.bc']);output=w/(name+'.bc');r=run([a.imports,w/'bad.bc',output,w/'source.bc'],False)
   assert r.returncode and b'incompatible logical source prototype' in r.stderr and not output.exists(),(name,r.stdout,r.stderr)
   failures.append(name)
  # A constant's metadata sign is distinct from the enum storage sign.
  # Positive spelling differences roundtrip above; -1 must not equal UINT64_MAX.
  original=run(['llvm-dis-18',w/'caller.bc','-o','-']).stdout.decode()
  before='!DIEnumerator(name: "S32_MIN", value: -1)'
  assert before in original
  (w/'bad.ll').write_text(original.replace(before,'!DIEnumerator(name: "S32_MIN", value: 18446744073709551615, isUnsigned: true)',1))
  run(['llvm-as-18',w/'bad.ll','-o',w/'bad-math.bc']);output=w/'bad-math-bound.bc';r=run([a.imports,w/'bad-math.bc',output,w/'source.bc'],False)
  assert r.returncode and b'incompatible logical source prototype' in r.stderr and not output.exists()
  failures.append('negative_vs_unsigned_all_ones')
  # A packed address packet can have the same LLVM pointer register type
  # and retained source prototype as an unpacked source record.
  provider=run(['llvm-dis-18',w/'source.bc','-o','-']).stdout.decode()
  assert 'attributes #0 = {' in provider
  (w/'packed.ll').write_text(provider.replace('attributes #0 = {','attributes #0 = { "ebpfos.scalar-tail"="r;0:i64;"',1))
  run(['llvm-as-18',w/'packed.ll','-o',w/'packed.bc']);output=w/'packed-bound.bc';r=run([a.imports,w/'caller.bc',output,w/'packed.bc'],False)
  assert r.returncode and b'incompatible logical source prototype' in r.stderr and not output.exists(), (r.returncode,r.stdout,r.stderr)
  failures.append('packed_argument_role')
  print(json.dumps(dict(named_enum_width_sign_cases=8,complete_source_prototype_roundtrips=1,incompatible_prototypes_refused=failures,scope='host Clang/BTF/declaration checks; no KVM execution claim')))
