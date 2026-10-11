#!/usr/bin/env python3
"""Focused ordinary-memory bitwise retry control; WK owns the full run."""
import csv
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-percpu-core-next'
RAW=ROOT/'results/u-atomic-bitwise-20261011'
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
NAME='__acpi_release_global_lock'
MUTATOR = r'''
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv){if(argc!=4)return 1;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 1;bool changed=false;
for(auto &b:*m->getFunction("__wk_load_test"))for(auto &i:b)if(auto *call=dyn_cast<CallInst>(&i))if(call->getCalledFunction() && call->getCalledFunction()->getName()==argv[2]){call->setArgOperand(0,ConstantPointerNull::get(PointerType::getUnqual(c)));changed=true;}
if(!changed||verifyModule(*m,&errs()))return 2;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 3;WriteBitcodeToFile(*m,out);}
'''

def import_file(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return module

def main():
    control=import_file('u_bitwise_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    control.RAW=RAW;control.BUILD=BUILD
    packed,run,guest=control.packed,control.run,control.guest
    RAW.mkdir(exist_ok=True);BUILD.mkdir(exist_ok=True,parents=True)
    (BUILD/'invalid.cpp').write_text(MUTATOR)
    import shlex
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True))
    run('invalid-tool-build',['clang++-18','-O2',*flags,'-std=c++17',BUILD/'invalid.cpp','-o',BUILD/'invalid'])
    sources=['tools/componentizer/idioms/atomic_retry_updates.h',
             'tools/componentizer/idioms/memory_loops.cpp',
             'tools/componentizer/idioms/test_atomic_retry_updates.py',
             'tools/componentizer/idioms/writable_scalar_arguments.h',
             'experiments/u-imports/atomic-retry-execute.cpp',
             'experiments/u-imports/atomic-bitwise-20261011.py']
    for path in sources:packed(RAW/'sources'/(path.replace('/','_')+'.gz'),(ROOT/path).read_bytes())
    packed(RAW/'sources/invalid.cpp.gz',(BUILD/'invalid.cpp').read_bytes())
    packed(RAW/'host.json.gz',(BUILD/'host.json').read_bytes())
    packed(RAW/'canonical-unit.bc.gz',(BUILD/'retries/1841.bc').read_bytes())
    sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
    wk=import_file('u_bitwise_wk',ROOT/'experiments/wk-whole-kernel/run.py')
    wk.KERNEL_BUILD=ROOT/'.build/u-percpu-symbols/kernel'
    for arm, tools in [('old', ROOT/'.build/u-percpu-area-effects/tools'), ('new', BUILD/'tools')]:
        stage, diagnostic, obj=wk.lower(tools, BUILD/'retries/1841.bc', BUILD/('release-'+arm), RAW/'lower'/arm)
        assert obj is not None, (stage, diagnostic)
    rows=[]
    for arm in ['old','new']:
        work=BUILD/('release-'+arm)
        run(arm+'-driver',[ROOT/'.build/u-percpu-symbols/driver','--input',work/'types.bc',
                           '--entry',NAME,'--btf',CANONICAL/'vmlinux.btf','--out',work/'driver.bc'])
        run(arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'driver.bc','-o',BUILD/(arm+'.o')])
        packed(RAW/(arm+'.o.gz'),(BUILD/(arm+'.o')).read_bytes())
        packed(RAW/(arm+'.ll.gz'),run(arm+'-ir',['llvm-dis-18',work/'driver.bc','-o','-']))
        for stage in work.glob('*.bc'):packed(RAW/'compile'/arm/(stage.name+'.gz'),stage.read_bytes())
        rows.append(dict(function=NAME,arm=arm,body_instructions=wk.instruction_count(BUILD/(arm+'.o'),NAME)))
    run('invalid-argument',[BUILD/'invalid',BUILD/'release-new/driver.bc',NAME,BUILD/'invalid.bc'])
    run('invalid-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',BUILD/'invalid.bc','-o',BUILD/'invalid.o'])
    packed(RAW/'invalid.o.gz',(BUILD/'invalid.o').read_bytes())
    run('native-wrapper',[ROOT/'.build/u-atomic-retry/replay/wrapper',BUILD/'retries/1841.bc',NAME,'native',BUILD/'native-source.bc'])
    run('native-codegen',['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',BUILD/'native-source.bc','-o',BUILD/'native-source.o'])
    common=['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
    libraries=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
    execute=ROOT/'experiments/u-imports/atomic-retry-execute.cpp'
    run('native-build',[*common,'-DNATIVE_ORACLE',execute,BUILD/'native-source.o',
                        ROOT/'.build/u-atomic-retry/replay/irq_work_claim-native.o',
                        ROOT/'.build/u-atomic-retry/replay/ring_buffer_record_off-native.o','-pthread','-o',BUILD/'native'])
    run('bpf-build',[*common,execute,*libraries,'-pthread','-o',BUILD/'bpf'])
    files=[(ROOT/'.build/u-atomic-retry/replay/loader','loader')]+[(BUILD/(arm+'.o'),arm+'.o') for arm in ['old','new','invalid']]
    # Retain the original stock counterexample; it was loaded, never run.
    import tarfile
    if not (RAW/'bitwise-stock-load-outputs.tar.gz').exists():
        guest('bitwise-stock-load',CANONICAL/'image.bzImage',
              '\n'.join(f'/loader /{arm}.o /output/{arm} > /output/{arm}.libbpf 2>&1' for arm in ['old','new','invalid']),files)
    with tarfile.open(RAW/'bitwise-stock-load-outputs.tar.gz') as archive:
        stock={member.name.removeprefix('./'):archive.extractfile(member).read()
               for member in archive if member.isfile()}
    loads=guest('bitwise-l1-load',wk.KERNEL_BUILD/'arch/x86/boot/bzImage',
                '\n'.join(f'/loader /{arm}.o /output/{arm} > /output/{arm}.libbpf 2>&1' for arm in ['old','new','invalid']),files)
    base=rows+[dict(function=NAME,arm='invalid',body_instructions=rows[1]['body_instructions'])]
    rows=[]
    for guest_name, outputs in [('stock',stock),('l1',loads)]:
        for original in base:
            row=dict(original,guest=guest_name,executed=False);arm=row['arm']
            row.update(json.loads(outputs[arm+'.json']))
            log=outputs[arm+'.verifier'].decode(errors='replace')
            row['verifier_summary']=next((line for line in reversed(log.splitlines()) if line.startswith('processed ')),'')
            row['verifier_message']=next((line for line in reversed(log.splitlines()) if 'too complex' in line or 'expected=' in line or 'expected to be non-NULL' in line),'')
            row['global_safe']='safe for any args that match' in log
            expected=arm=='new' or (guest_name=='stock' and arm=='invalid')
            assert (row['rc']==0 and row['global_safe']) if expected else row['rc']!=0,row
            rows.append(row)
    packed(RAW/'verdicts.json.gz',json.dumps(rows,indent=2).encode())
    command=f'/execute /new.o {NAME} 4 > /output/effects.csv 2> /output/effects.err; echo $? > /output/effects.rc'
    native=guest('bitwise-native',CANONICAL/'image.bzImage',command,[(BUILD/'native','execute')])
    bpf=guest('bitwise-bpf',wk.KERNEL_BUILD/'arch/x86/boot/bzImage',command,
              [(BUILD/'bpf','execute'),(BUILD/'new.o','new.o')])
    for output in [native,bpf]:assert output['effects.rc'].strip()==b'0',output['effects.err']
    left=list(csv.DictReader(io.StringIO(native['effects.csv'].decode())))
    right=list(csv.DictReader(io.StringIO(bpf['effects.csv'].decode())))
    assert len(left)==len(right)==4128
    assert all(row['outside']==row['errors']=='0' for row in left+right)
    differences=sum(a!=b for a,b in zip(left,right));assert not differences,differences
    differential=dict(function=NAME,sequential_cases=4096,concurrent_rounds=32,concurrent_calls_per_arm=8192,differences=differences)
    packed(RAW/'differential.json.gz',json.dumps(differential,indent=2).encode())
    paths=[CANONICAL/'image.bzImage',wk.KERNEL_BUILD/'arch/x86/boot/bzImage',
           ROOT/'.build/u-percpu-area-effects/tools/memory.so',BUILD/'tools/memory.so',
           ROOT/'.build/u-percpu-symbols/driver',ROOT/'.build/u-atomic-retry/replay/loader',
           BUILD/'native',BUILD/'bpf',BUILD/'old.o',BUILD/'new.o',BUILD/'invalid.o',BUILD/'retries/1841.bc']
    identities=[dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in paths]
    packed(RAW/'identities.json.gz',json.dumps(identities,indent=2).encode())
    print(json.dumps(dict(verdicts=rows,differential=differential)),flush=True)

if __name__=='__main__':main()
