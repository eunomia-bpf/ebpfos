"""The shared compiler binds retained KOperation calls before instruction selection."""
import csv
import io
import os
from pathlib import Path
import struct
import subprocess

import pytest

from tests.toolchain import build, libbpf
from tools.aot.bind_koperations import relocate
from tools.aot.elf import ELF
from runtime.link.pipeline import PipelineBug

ROOT = Path(__file__).resolve().parents[2]


def emit_calls(folder, mode):
    """Use the production LLVM emitter to create retained input calls."""
    source = folder/'calls.c'
    source.write_text('unsigned long bound_count(void){return 32008;}\n' if mode == 'guest' else
                      ''.join(f'unsigned long sample{i}(void){{return 32000;}}\n' for i in range(4)))
    seed = folder/'seed.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',source,'-o',seed],check=True)
    fixture = folder/'calls.cpp'
    fixture.write_text('#include "'+str(ROOT/'tools/componentizer/plan/koperation_emitter.h')+'"\n'+r'''
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc,char **argv){
 llvm::LLVMContext context;llvm::SMDiagnostic error;
 auto module=llvm::parseIRFile(argv[1],error,context);if(!module)return 1;
 module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 unsigned index=0;bool guest=llvm::StringRef(argv[3])=="guest";
 for(llvm::Function &f:*module){if(f.isDeclaration())continue;
  auto *scope=f.getSubprogram();f.deleteBody();f.setSubprogram(scope);
  f.removeFnAttr(llvm::Attribute::Memory);f.removeFnAttr(llvm::Attribute::NoSync);
  llvm::IRBuilder<> b(llvm::BasicBlock::Create(context,"entry",&f));
  unsigned id=32000+index;uint64_t payload=index==1?(uint64_t(id)<<8)|3:
    index==2?(uint64_t(id)<<24)|0xfedabc:id;
  llvm::SmallVector<llvm::Value *> args;if(guest)args.push_back(b.getInt64(256));
  auto *value=koperation_data::emitKoperation(b,id,payload,args,64);
  b.CreateRet(b.CreateAdd(value,b.getInt64(32000)));++index;
 }
 std::error_code ec;llvm::raw_fd_ostream output(argv[2],ec);if(ec)return 1;
 module->print(output,nullptr);return 0;
}
''')
    tool = build(str(fixture))
    load = folder/'load.bc'
    subprocess.run([tool,seed,load,mode],check=True)
    return folder/'input.o'




@pytest.mark.guest
def test_rebound_operation_exports_and_executes(request, tmp_path):
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    target_btf = os.environ.get('KOP_BINDING_TARGET_BTF')
    exporter = os.environ.get('KOP_BINDING_EXPORT_DRIVER')
    if not compiler or not exporter:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN and KOP_BINDING_EXPORT_DRIVER')
    from runtime.tests.test_section_metadata_kvm import export_fixture, execute_pair, read
    from tools.aot.link import link
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'compiler-operation-bindings'
    output.mkdir(parents=True, exist_ok=True)
    if not target_btf:
        from tools.kvm_guest import guest
        guest(tmp_path/'image-guest',output/'image',kernel,{},
              'cp /sys/kernel/btf/vmlinux /output/vmlinux.btf\n','run',
              memory_mib=2048,timeout_seconds=180,retire_staging=True)
        target_btf = tmp_path/'guest.btf'
        target_btf.write_bytes(read(output/'image','vmlinux.btf'))
    original = emit_calls(tmp_path, 'guest')
    # A current source/native pair supplies the C entry's real BTF and oracle.
    native = tmp_path/'native.o'
    subprocess.run(['clang-18','-O2','-g','-ffunction-sections','-c',
                    tmp_path/'calls.c','-o',native],check=True)
    subprocess.run([os.environ.get('RT_NATIVE_PAHOLE','pahole'),'-J',native],check=True)
    ids = tmp_path/'ids'
    subprocess.run(['clang-18','-O2','-I'+str(ROOT/'kernel/tools/lib'),
                    '-I'+str(ROOT/'kernel/tools/include/uapi'),ROOT/'tools/aot/koperation_ids.c',
                    libbpf(),'-lelf','-lz','-lzstd','-o',ids],check=True)
    table = subprocess.check_output([ids,target_btf],input='32000\ttzcnt64\n',text=True)
    bindings = {int(r['old_id']):{k:int(v) for k,v in r.items()}
                for r in csv.DictReader(io.StringIO(table))}
    assert bindings[32000]['new_id'] and bindings[32000]['new_id'] != 32000
    census = os.environ.get('KOP_BINDING_CENSUS_UNIT') or build('../aot/census_unit.cpp')
    source = tmp_path/'source.bc'
    (tmp_path/'load.bc').rename(source)
    subprocess.run([census,source,'bound_count',tmp_path/'load.bc'],check=True)
    bound = tmp_path/'program.o'
    from runtime.link.pipeline import emit
    from tools.aot.prepare_image_inputs import prepare as prepare_image_inputs
    import json
    emit(tmp_path,tmp_path/'load.bc',bound,codegen=compiler,name='unbound-codegen')
    from tools.aot.sections import read_entry_program
    program = read_entry_program(bound)
    inputs = tmp_path/'image-inputs'
    inputs.mkdir()
    (inputs/'entries.json').write_text(json.dumps([
        dict(object=str(bound),program=program,target='bound_count',tier='auto')]))
    prepare_image_inputs(inputs,build('../aot/constant_names.cpp'),bindings,jobs=1,codegen=compiler)
    entries = export_fixture(tmp_path,output,kernel,exporter,native,
        [dict(object=str(bound),program=program,target='bound_count',tier='auto')])
    assert any(e['function']=='bound_count' for e in entries)
    linked = tmp_path/'linked.o'
    link(native,linked,tmp_path/'tiers.csv',replacements=entries)
    execute_pair(tmp_path,output,kernel,native,linked,
        '#include <stdio.h>\nextern unsigned long bound_count(void);\n'
        'int main(void){if(bound_count()!=32008)return 1;puts("rebound count and ordinary scalar agree");return 0;}\n')
