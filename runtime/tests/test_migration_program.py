"""The public builder compiles generated conversion IR through the BPF backend."""
import json
from pathlib import Path
import subprocess

import pytest

from runtime.link.component_version import ComponentVersion
from tests.toolchain import build


def test_generated_migration_body(tmp_path):
    linker=build('migrate/link_migration.cpp')
    generator=build('migrate/version_pass.cpp')
    schema=tmp_path/'schema.c'
    schema.write_text('struct old {unsigned a,b;unsigned long spare;};struct old x;\n'
                      'struct next {unsigned long a,b;};struct next y;\n')
    types=tmp_path/'schema.o'
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',types],check=True)
    conversion=tmp_path/'conversion.bc'
    generated=subprocess.run([generator,'--old-btf',types,'--new-btf',types,'--old-type','old',
        '--new-type','next','--elf',types,'--out',tmp_path/'layout.h','--llvm-out',conversion,
        '--field-widen','a','--field-widen','b','--field-remove','spare'],check=True,capture_output=True)
    def wrapper(name,size='unsigned long',target='bpf'):
        source=tmp_path/(name+'.c');ir=tmp_path/(name+'.bc')
        source.write_text('extern int gm_migrate_generated(const void *,'+size+',void *,'+size+');\n'
            'struct buffers {unsigned char source[16],target[16];};struct buffers buffers;\n'
            '__attribute__((noinline)) int migrate(unsigned action) {\n'
            'return gm_migrate_generated(buffers.source,16,buffers.target,16);}\n'
            '__attribute__((section("component/migrate"))) int entry(unsigned long *ctx){return migrate(ctx[0]);}\n'
            '__attribute__((section("license"))) char LICENSE[]="GPL";\n')
        subprocess.run(['clang-18','-target',target,'-O2','-g','-emit-llvm','-c',source,'-o',ir],check=True)
        return ir
    out=ComponentVersion.build_migration(dict(members=['migrate'],entry_points=['migrate']),
        wrapper('callback'),conversion,symbol='gm_migrate_generated',tool=linker,
        work=tmp_path/'build',out=tmp_path/'program.o')
    population=ComponentVersion.build_population_migration(conversion,json.loads(generated.stdout),
        entry='migrate_population',max_objects=32,
        helpers=dict(prepare='bpf_population_prepare',commit='bpf_population_commit',restore='bpf_population_restore'),
        tool=linker,work=tmp_path/'population',out=tmp_path/'population.o')
    imports=subprocess.check_output(['llvm-nm-18','--undefined-only',population],text=True)
    assert 'gm_migrate_generated'not in imports
    assert all(name in imports for name in ['bpf_population_prepare','bpf_population_commit','bpf_population_restore'])
    grouped=ComponentVersion.build_population_epoch([
        dict(conversion_ir=conversion, layout=json.loads(generated.stdout), max_objects=32,
             helpers=dict(prepare='bpf_first_prepare',commit='bpf_first_commit',restore='bpf_first_restore')),
        dict(conversion_ir=conversion, layout=json.loads(generated.stdout), max_objects=7,
             helpers=dict(prepare='bpf_second_prepare',commit='bpf_second_commit',restore='bpf_second_restore'))],
        entry='migrate_group',tool=linker,work=tmp_path/'group',out=tmp_path/'group.o')
    imports=subprocess.check_output(['llvm-nm-18','--undefined-only',grouped],text=True)
    assert all('bpf_'+n+'_'+p in imports for n in ['first','second'] for p in ['prepare','commit','restore'])
    assert 'gm_migrate_generated'not in imports
    assert json.loads((tmp_path/'group/epoch.json').read_text())['populations']==2
    # No native conversion import survives LLVM linking or actual BPF emission.
    symbols=subprocess.check_output(['llvm-nm-18',out],text=True)
    assert 'gm_migrate_generated'not in symbols
    assert json.loads((tmp_path/'build/migration.json').read_text())['native_conversion_import']is False
    for name,ir,message in [('wrong-size',wrapper('wrong-size','unsigned'),b'exact declaration'),
                            ('wrong-endian',wrapper('wrong-endian',target='bpfeb'),b'little-endian')]:
        result=subprocess.run([linker,ir,conversion,'gm_migrate_generated',tmp_path/(name+'.out.bc'),
                               tmp_path/(name+'.json')],capture_output=True)
        assert result.returncode and message in result.stderr
