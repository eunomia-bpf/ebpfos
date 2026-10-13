#!/usr/bin/env python3
"""Host diagnostics for explicit exported storage in the typed runtime contract."""
import argparse,gzip,json,shutil,tarfile
from pathlib import Path
from run_minmax import HERE,command,packed,retained_work_members

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out-name',default='storage-contract-tests');a=p.parse_args();out=a.run/a.out_name;out.mkdir();work=out/'work';work.mkdir()
 tool=work/'runtime-contract';tool.write_bytes(retained_work_members(a.run,('runtime-contract',))['runtime-contract']);tool.chmod(0o755)
 packed(out/'test.py.gz',Path(__file__).read_bytes());packed(out/'fixture.c.gz',(HERE/'runtime_storage_contract_test.c').read_bytes());checks=[]
 for v in (1,2):
  command(out,['clang-18','-target','bpf','-O2','-g',*(['-DRT_REORDER_STORAGE'] if v==2 else []),'-c',HERE/'runtime_storage_contract_test.c','-o',work/f'v{v}.o'],f'compile{v}')
  command(out,[tool,work/f'v{v}.o','entry',work/f'plain{v}.bin',work/f'plain{v}.json'],f'plain{v}')
  command(out,[tool,work/f'v{v}.o','entry',work/f'storage{v}.bin',work/f'storage{v}.json','--storage-type','owned'],f'storage{v}')
 assert (work/'plain1.bin').read_bytes()==(work/'plain2.bin').read_bytes()
 assert (work/'storage1.bin').read_bytes()[:64]==(work/'storage2.bin').read_bytes()[:64]
 assert (work/'storage1.bin').read_bytes()[64:]!=(work/'storage2.bin').read_bytes()[64:]
 checks.append(dict(case='same_size_reordered_global',prototype_equal=True,old_without_storage_equal=True,with_storage_layouts_equal=False,verdict='different type version, no guest/execution'))
 import subprocess
 r=subprocess.run([str(tool),str(work/'v1.o'),'entry',str(work/'missing.bin'),str(work/'missing.json'),'--storage-type','missing'],capture_output=True)
 packed(out/'missing.log.gz',json.dumps(dict(rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 assert r.returncode==1 and b'missing or ambiguous storage layout: missing' in r.stderr
 checks.append(dict(case='missing_storage_type',verdict='refused',rc=1))
 # The real linked manager includes equivalent named declarations from several C units.
 for v in (1,2):
  report=json.loads(gzip.decompress((a.run/f'runtime-contract{v}.json.gz').read_bytes()));versions=json.loads(report['type_versions'])
  assert all(versions.get(n) for n in ('rt_entry_set_data','pcpu_block_md','pcpu_block_md_v2','rt_runtime_hold'))
 checks.append(dict(case='real_manager_duplicate_equivalent_declarations',verdict='one version per supplied storage type'))
 packed(out/'checks.json.gz',json.dumps(checks,indent=2).encode())
 with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as t:t.add(work,arcname='work')
 shutil.rmtree(work);print(json.dumps(checks))
if __name__=='__main__':main()
