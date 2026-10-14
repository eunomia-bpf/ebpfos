#!/usr/bin/env python3
"""Host controls for version namespaces and actual ELF data-section contracts."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def run(args):return subprocess.check_output(list(map(str,args)),text=True,stderr=subprocess.STDOUT)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--version',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--prepare',type=Path,required=True);p.add_argument('--previous-version',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='rt-shared-data-') as directory:
  d=Path(directory);source=d/'input.c';bc=d/'input.bc';reports=[]
  for case in ('base','initializer','reordered','signed'):
   first=('int' if case=='signed' else 'unsigned int')+' first __attribute__((section(".data.shared")))='+('99' if case=='initializer' else '1')+';\n'
   second='unsigned int second __attribute__((section(".data.shared")))=2;\n'
   source.write_text((second+first if case=='reordered' else first+second)+'struct sample {unsigned value;};\n__attribute__((section("syscall"),used)) int entry(struct sample *p){p->value+=first;return p->value+second;}\n')
   run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',source,'-o',bc])
   namespaced=d/(case+'-version.bc');run([a.version.resolve(),bc,namespaced,'v_','--share-data']);ir=run(['llvm-dis-18',namespaced,'-o','-']);assert '@first =' in ir and '@second =' in ir and '@v_entry(' in ir and '@v_first =' not in ir
   if case=='base':
    private=d/'private.bc';run([a.version.resolve(),bc,private,'v_']);text=run(['llvm-dis-18',private,'-o','-']);assert '@v_first =' in text and '@v_second =' in text
    if a.previous_version:
     previous=d/'previous.bc';run([a.previous_version.resolve(),bc,previous,'v_']);assert previous.read_bytes()==private.read_bytes()
   prepared=d/(case+'-prepared.bc');run(['opt-18','-load-pass-plugin='+str(a.prepare.resolve()),'-passes=ebpfos-component-elf,verify',namespaced,'-o',prepared]);obj=d/(case+'.o');run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',prepared,'-o',obj]);report=d/(case+'.json');run([a.contract.resolve(),obj,'entry',d/(case+'.bin'),report,'--btf-name','v_entry','--storage-section','all']);reports.append(json.loads(report.read_text()))
  assert reports[0]==reports[1],reports
  assert all(r['symbol_hash']==reports[0]['symbol_hash'] and r['prototype_hash']==reports[0]['prototype_hash'] for r in reports)
  versions=[json.loads(r['type_versions'])['section:.data.shared'] for r in reports];assert versions[0]==versions[1] and len({versions[0],versions[2],versions[3]})==3
  missing=d/'missing.bin';failure=subprocess.run(list(map(str,[a.contract.resolve(),d/'base.o','entry',missing,d/'missing.json','--btf-name','v_entry','--storage-section','.absent'])),capture_output=True,text=True);assert failure.returncode and 'missing storage section' in failure.stderr and not missing.exists()
  repeated=subprocess.run(list(map(str,[a.version.resolve(),bc,d/'bad.bc','v_','--share-data','--share-data'])),capture_output=True,text=True);assert repeated.returncode and 'repeated' in repeated.stderr
 print(json.dumps(dict(shared_namespaces=4,private_namespace=1,default_namespace_checked=True,unchanged_default=bool(a.previous_version),initializer_change_compatible=True,same_size_reorder_distinguished=True,same_size_signedness_distinguished=True,missing_section_refused=True,repeated_option_refused=True,scope='host LLVM/BTF/ELF diagnostics; no KVM admission claim')))
if __name__=='__main__':main()
