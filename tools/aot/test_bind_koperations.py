"""The shared compiler binds retained KOperation calls before instruction selection."""
from tools import toolchain
import csv
import io
import gzip
import os
from pathlib import Path
import struct
import subprocess

import pytest

from tests.toolchain import libbpf
from tools.aot.bind_koperations import TargetBindings, relocate
from tools.aot.elf import ELF
from runtime.link.pipeline import PipelineBug
from tools.kvm_guest import case_option

ROOT = Path(__file__).resolve().parents[2]


def emit_calls(folder, mode, target_btf=None):
    """Use the production LLVM emitter to create retained input calls."""
    source = folder/'calls.c'
    source.write_text('unsigned long bound_helper(void){return 0;}\n' if mode == 'guest-provider' else
                      'unsigned long bound_count(unsigned long v){return 32000+__builtin_ctzl(v)+v;}\n' if mode.startswith('guest') else
                      ''.join(f'unsigned long sample{i}(void){{return 32000;}}\n' for i in range(4)))
    seed = folder/'seed.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',source,'-o',seed],check=True)
    tool = toolchain.path('test-aot-koperation_calls')
    load = folder/'load.bc'
    subprocess.run([tool,seed,load,mode,*([target_btf] if target_btf else [])],check=True)
    return folder/'input.o'




@pytest.mark.guest
def test_rebound_operation_exports_and_executes(request, tmp_path, *, target_btf=None):
    compiler = case_option(request, '--codegen')
    exporter = case_option(request, '--export-driver')
    if not compiler or not exporter:
        pytest.skip('provide --codegen and --export-driver in --guest-config')
    from tools.aot.link import link
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'compiler-operation-bindings'
    output.mkdir(parents=True, exist_ok=True)
    target_btf = target_btf or case_option(request, '--target-btf', type=Path)
    if not target_btf:
        from tools.kvm_guest import guest
        guest(tmp_path/'image-guest',output/'image',kernel,{},
              'cp /sys/kernel/btf/vmlinux /output/vmlinux.btf\n','run',
              memory_mib=2048,timeout_seconds=180,retire_staging=True)
        target_btf = tmp_path/'guest.btf'
        target_btf.write_bytes(gzip.decompress((output/'image/run/vmlinux.btf.gz').read_bytes()))
    barrier = case_option(request, '--count-control') == 'barrier'
    original = emit_calls(tmp_path, 'guest-root-barrier' if barrier else 'guest-root', target_btf)
    (output/'declared-register-contract.btf').write_bytes((tmp_path/'load.bc.btf').read_bytes())
    (output/'source-contract.ll').write_bytes((tmp_path/'load.bc').read_bytes())
    # Same source and backend: quantify the contract's own emitted fixture,
    # separately from census/import/export and the executed root below.
    from runtime.link.pipeline import emit
    from concurrent.futures import ThreadPoolExecutor
    baseline = tmp_path/'default-contract'
    baseline.mkdir()
    emit_calls(baseline, 'guest-root-default-barrier' if barrier else 'guest-root-default')
    def body(item):
        label,folder=item
        obj=output/(label+'-body.o')
        emit(folder,folder/'load.bc',obj,codegen=compiler)
        image=ELF(obj,machine=247)
        name,section,start,size=next(row[1:] for row in image.functions() if row[1]=='bound_count')
        code=image.sections[section].data[start:start+size]
        insns=[];index=0
        while index<len(code):
            insn=struct.unpack_from('<BBhi',code,index);insns.append(insn)
            index+=16 if insn[0]==0x18 else 8
        return dict(contract=label,bpf_slots=len(code)//8,instructions=len(insns),
                    moves=sum(op&7 in (4,7) and op&0xf0==0xb0 for op,_,_,_ in insns),
                    frame_stores=sum(op&7 in (2,3) and regs&15==10 for op,regs,_,_ in insns),
                    frame_loads=sum(op&7==1 and regs>>4==10 for op,regs,_,_ in insns))
    with ThreadPoolExecutor(max_workers=2) as pool:
        bodies=list(pool.map(body,(('default',baseline),('declared',tmp_path))))
    with (output/'bodies.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(bodies[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(bodies)
    # A rejected emission preserves the old object and its failed partial
    # output, then the same node still exports/executes the valid program.
    preserved = output/'declared-body.o'
    original_bytes = preserved.read_bytes()
    invalid = output/'unsupported-result.ll'
    headers = [line for line in (tmp_path/'load.bc').read_text().splitlines()
               if line.startswith(('target datalayout', 'target triple'))]
    invalid.write_text('\n'.join(headers)+'\ndefine i256 @unsupported_result() { ret i256 0 }\n')
    failure = subprocess.run([compiler,invalid,'-o',preserved],capture_output=True)
    (output/'failed-emission.stderr').write_bytes(failure.stderr)
    (output/'failed-emission.stdout').write_bytes(failure.stdout)
    assert failure.returncode == 8, failure.stderr.decode(errors='replace')
    assert preserved.read_bytes() == original_bytes
    assert list(output.glob('declared-body.o.pending-*'))
    descriptor = os.memfd_create('emission-output-control')
    try:
        subprocess.run([compiler,tmp_path/'load.bc','-o','/proc/self/fd/'+str(descriptor)],
                       pass_fds=(descriptor,),check=True)
        os.lseek(descriptor,0,os.SEEK_SET)
        assert os.read(descriptor,4) == b'\x7fELF'
    finally:
        os.close(descriptor)
    provider = tmp_path/'provider'
    provider.mkdir()
    emit_calls(provider, 'guest-provider')
    # Both input modules assign32000 to different operations. Package each
    # against the target before their tables meet at the private import.
    import json
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'bound_helper': str(provider/'load.bc')}))
    native_symbols = tmp_path/'native-symbols.txt'
    native_symbols.write_text('')
    # A current source/native pair supplies the C entry's real BTF and oracle.
    native = tmp_path/'native.o'
    native_source = tmp_path/'native.c'
    native_source.write_text((tmp_path/'calls.c').read_text()+(provider/'calls.c').read_text())
    subprocess.run(['clang-18','-O2','-g','-ffunction-sections','-c',
                    native_source,'-o',native],check=True)
    subprocess.run([case_option(request, '--pahole', default='pahole'),'-J',native],check=True)
    ids = tmp_path/'ids'
    subprocess.run(['clang-18','-O2','-I'+str(ROOT/'kernel/tools/lib'),
                    '-I'+str(ROOT/'kernel/tools/include/uapi'),ROOT/'tools/aot/koperation_ids.c',
                    libbpf(),'-lelf','-lz','-lzstd','-o',ids],check=True)
    table = subprocess.check_output([ids,target_btf],input='32000\ttzcnt64\n',text=True)
    bindings = {int(r['old_id']):{k:int(v) for k,v in r.items()}
                for r in csv.DictReader(io.StringIO(table))}
    assert bindings[32000]['new_id'] and bindings[32000]['new_id'] != 32000
    census = case_option(request, '--census-compiler') or toolchain.path('test-aot-census_unit')
    source = tmp_path/'source.bc'
    (tmp_path/'load.bc').rename(source)
    # Linking first loses the origin of each call with ID 32000.
    mixed = tmp_path/'mixed.bc'
    subprocess.run(['llvm-link-18',source,provider/'load.bc','-o',mixed],check=True)
    resolve = TargetBindings(target_btf, census=census, ids=ids)
    rejected = subprocess.run([census,'--type-btf',target_btf,mixed,'bound_count',
                               tmp_path/'ambiguous.bc'],capture_output=True)
    assert rejected.returncode and b'conflicting KOperation ID 32000 for tzcnt64 and sfence' in rejected.stderr
    with pytest.raises(subprocess.CalledProcessError):
        resolve(mixed, 'bound_count', tmp_path/'mixed')
    root = resolve(source, 'bound_count', tmp_path/'root')
    assert root[32000] == bindings[32000]
    assert root[32001]['new_id'] == root[32002]['new_id'] == 0
    assert resolve(provider/'load.bc', 'bound_helper', tmp_path/'helper')[32000] != bindings[32000]
    # A numeric table from one input cannot disambiguate a prelinked call.
    table = tmp_path/'root/koperation-bindings.csv'
    for options in ([], ['--koperation-bindings='+str(table)]):
        rejected = subprocess.run([compiler,*options,mixed,'-o',preserved],capture_output=True)
        assert rejected.returncode == 3 and b'conflicting KOperation ID 32000' in rejected.stderr
        assert preserved.read_bytes() == original_bytes
    subprocess.run([census,'--type-btf',target_btf,'--imports',providers,native_symbols,
                    source,'bound_count',tmp_path/'load.bc'],check=True)
    # Unavailable names cannot share a synthetic binding at ID zero.
    rebound = resolve(tmp_path/'load.bc', 'bound_count', tmp_path/'rebound')
    assert len(rebound) == 2 and 0 not in rebound
    bound = tmp_path/'program.o'
    from runtime.link.pipeline import emit
    from tools.aot.prepare_image_inputs import prepare as prepare_image_inputs
    emit(tmp_path,tmp_path/'load.bc',bound,codegen=compiler,name='unbound-codegen')
    from tools.aot.sections import read_entry_program
    program = read_entry_program(bound)
    inputs = tmp_path/'image-inputs'
    inputs.mkdir()
    (inputs/'entries.json').write_text(json.dumps([
        dict(object=str(bound),program=program,target='bound_count',tier='auto')]))
    # No external numeric table can disambiguate the two original32000s.
    prepare_image_inputs(inputs,toolchain.path('test-aot-constant_names'),{},jobs=1,codegen=compiler,
                         target_image=target_btf,census=census,ids=ids)
    resolved=list(csv.DictReader((tmp_path/'target-bindings/koperation-bindings.csv').open()))
    assert {int(row['old_id']) for row in resolved} == {int(row['new_id']) for row in resolved}
    assert bindings[32000]['new_id'] in {int(row['new_id']) for row in resolved}
    assert len(resolved) == 2
    # Distinct input IDs must remain unambiguous after numeric rebinding.
    collision = tmp_path/'collision.csv'
    with collision.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=resolved[0].keys())
        writer.writeheader()
        for row in resolved:
            writer.writerow(dict(row, new_id=resolved[0]['new_id']))
    rejected = subprocess.run([compiler,'--koperation-bindings='+str(collision),
                               tmp_path/'load.bc','-o',preserved],capture_output=True)
    assert rejected.returncode == 3 and b'conflicting KOperation ID' in rejected.stderr
    assert preserved.read_bytes() == original_bytes
    (output/'preparation-bindings.csv').write_bytes(
        (tmp_path/'target-bindings/koperation-bindings.csv').read_bytes())
    if case_option(request, '--prepare-only', flag=True):
        return
    from runtime.tests.test_section_metadata_kvm import export_fixture, execute_pair
    bound = Path(json.loads((inputs/'entries.json').read_text())[0]['object'])
    entries = export_fixture(tmp_path,output,kernel,exporter,native,
        [dict(object=str(bound),program=program,target='bound_count',tier='auto')])
    assert any(e['function']=='bound_count' for e in entries)
    linked = tmp_path/'linked.o'
    link(native,linked,tmp_path/'tiers.csv',replacements=entries)
    execute_pair(tmp_path,output,kernel,native,linked,
        '#include <stdio.h>\nextern unsigned long bound_count(unsigned long);\n'
        'int main(void){for(unsigned i=0;i<256;i++){unsigned long v=(37UL*i+1)<<(i%32);'
        'if(bound_count(v)!=32000UL+__builtin_ctzl(v)+v)return 1;}'
        'puts("rebound count and preserved scalar arguments agree");return 0;}\n')
