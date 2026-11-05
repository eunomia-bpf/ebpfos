"""Continue this retained Native1 runtime experiment through shared modules.

This is experiment orchestration, not another compiler or publication path.
Run each phase explicitly; ``full`` or ``compose_full`` starts complete composition.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.eval.measure import run_step
from runtime.link.components import Components
from runtime.link.image import prepare


def host(inputs, raw, scratch):
    source = (ROOT/'kernel/kernel/bpf/fixups.c').read_text()
    begin = source.index('int bpf_jit_get_call_exception(')
    end = source.index('\nint bpf_validate_kop_single_entry(', begin)
    body = source[begin:end]
    # Compile the actual decoder body, with only its kernel data dependencies
    # represented by host fixtures. No second decoder implementation exists.
    harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <errno.h>
#include <linux/bpf.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef int64_t s64;
struct bpf_prog { const struct bpf_insn *insnsi; unsigned len; };
struct bpf_kop_exception { uint16_t insn_offset,fixup_offset; u32 data; };
struct bpf_kop {
 unsigned num_exentries,max_emit_bytes;
 int (*exception_entry)(u64,unsigned,struct bpf_kop_exception *);
};
static int entry(u64 payload,unsigned index,struct bpf_kop_exception *result)
{ (void)payload;(void)index;*result=(struct bpf_kop_exception){0,5,3};return 0; }
static const struct bpf_kop operation={1,5,entry};
static bool bpf_pseudo_call(const struct bpf_insn *p)
{ return p->code==(BPF_JMP|BPF_CALL) && p->src_reg==BPF_PSEUDO_CALL; }
static bool bpf_pseudo_kop_call(const struct bpf_insn *p)
{ return p->code==(BPF_JMP|BPF_CALL) && p->src_reg==BPF_PSEUDO_KOP_CALL; }
static int bpf_jit_get_kop_payload(const struct bpf_prog *p,const struct bpf_insn *i,
 const struct bpf_kop **kop,u64 *payload)
{ (void)p;(void)i;*kop=&operation;*payload=0;return 0; }
'''
    main = r'''
int main(void)
{
 struct bpf_insn code[5]={
  {.code=BPF_ALU64|BPF_MOV|BPF_K},
  {.code=BPF_JMP|BPF_EXIT},
  {.code=BPF_JMP|BPF_JCOND,.src_reg=BPF_MAY_GOTO,.off=1,.imm=3},
  {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_CALL},
  {.code=BPF_JMP|BPF_EXIT}
 };
 struct bpf_prog p={code,5};u32 recovery=99,data=99;
 for(unsigned i=0;i<5;i++)if(i!=3)
  assert(bpf_jit_get_call_exception(&p,code+i,&recovery,&data)==-ENOENT);
 assert(recovery==99 && data==99);
 assert(!bpf_jit_get_call_exception(&p,code+3,&recovery,&data));
 assert(recovery==4 && data==3);
 code[2].code=BPF_ALU64|BPF_MOV|BPF_K;
 assert(bpf_jit_get_call_exception(&p,code+3,0,0)==-ENOENT);
 code[2]=(struct bpf_insn){.code=BPF_JMP|BPF_JCOND,.off=1,.imm=1};
 code[3]=(struct bpf_insn){.code=BPF_ST|BPF_MEM|BPF_DW};
 assert(!bpf_jit_get_call_exception(&p,code+3,&recovery,&data));
 assert(recovery==4 && data==1);
 code[3]=(struct bpf_insn){.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KOP_CALL};
 code[4]=(struct bpf_insn){.code=BPF_JMP|BPF_JCOND,.dst_reg=1,.off=-2,.imm=3};
 assert(!bpf_jit_get_call_exception(&p,code+3,&recovery,&data));
 assert(recovery==3 && data==3);
 p.len=4;
 assert(bpf_jit_get_call_exception(&p,code+3,0,0)==-ENOENT);
 code[0]=code[3];
 code[1]=(struct bpf_insn){.code=BPF_JMP|BPF_JCOND,.dst_reg=1,.off=1,.imm=3};
 p.len=5;
 assert(!bpf_jit_get_call_exception(&p,code,&recovery,&data));
 assert(recovery==3 && data==3);
 return 0;
}
'''
    unit = scratch/'decoder.c'
    unit.write_text(harness+body+main)
    shutil.copyfile(unit, raw/'decoder.c')
    # Use the current UAPI declarations, including the annotation encoding.
    uapi = scratch/'uapi/linux'
    uapi.mkdir(parents=True, exist_ok=True)
    for name in ('bpf.h', 'bpf_common.h', 'bpf_kernel_rule.h'):
        subprocess.run(['sh', 'scripts/headers_install.sh',
            str(ROOT/'kernel/include/uapi/linux'/name), str(uapi/name)],
            cwd=ROOT/'kernel', check=True)
    run_step(raw, 'host-build', ['cc', '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-sign-compare',
        '-fsanitize=address,undefined', '-I'+str(scratch/'uapi'), str(unit),
        '-o', str(scratch/'decoder')], heavy=False)
    run_step(raw, 'host', [str(scratch/'decoder')], heavy=False)


def native(inputs, raw, scratch):
    source = inputs.parent/'runtime-source-ftrace'
    shutil.copyfile(ROOT/'kernel/kernel/bpf/fixups.c', source/'kernel/bpf/fixups.c')
    run_step(raw, 'native', [sys.executable, '-m', 'tools.aot.build',
        '--kernel-source', str(source), '--work', str(inputs.parent/'runtime-kbuild'),
        '--inputs', str(inputs), '--config', str(inputs/'requested.config'),
        '--pahole', '/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole',
        '--native-ir', str(inputs/'linked-ir.bc'), '--native-only', '--jobs', '6'],
        minimum_memory=12)


def finish_native(inputs, raw, scratch):
    # The interrupted build finished Kbuild but not its retained-input copy.
    # Reuse the build module's actual-source capture, without another link.
    from tools.aot.build import capture_native_sources, compile_pass
    work = inputs.parent/'runtime-kbuild'
    for source, target in ((work/'vmlinux', inputs/'native.vmlinux'),
            (work/'arch/x86/boot/bzImage', inputs/'native.bzImage'),
            (work/'.config', inputs/'kernel.config')):
        shutil.copyfile(source, target)
    namespace = inputs/'namespace-private-bodies'
    compile_pass(ROOT/'tools/componentizer/native_set/namespace_private_bodies.cpp',
        namespace, plugin=False, libraries=('all',))
    observations = []
    units = capture_native_sources(work, inputs/'native-units', namespace,
        optimizer_inputs=observations)
    capture = json.loads((inputs/'link.json').read_text())
    capture['native_inline_inputs'] = dict(source_archive=str(work/'vmlinux.a'),
        frontend=observations, lto=dict(input=str(inputs/'linked-ir.preopt.bc'),
        remarks=str(inputs/'linked-ir.opt.yaml')))
    (inputs/'link.json').write_text(json.dumps(capture, indent=2)+'\n')
    (inputs/'source-modules.json').write_text(json.dumps(
        [str(inputs/'linked-ir.bc'), *map(str, units)], indent=2)+'\n')
    print('Completed retained native/Source publication from the finished Kbuild', flush=True)


def finite(inputs, raw, scratch):
    compiler = Path('/workspaces/asm-inputs/build/rung2-compiler-global-types')
    extracted = inputs/'decoder-extracted'
    run_step(raw, 'extract', [str(compiler/'units'), '--input', str(inputs/'linked-ir.bc'),
        '--out', str(extracted), '--select-function=seq_putc,__x64_sys_umask'],
        minimum_memory=12)
    with (extracted/'functions-0.tsv').open() as stream:
        units = [extracted/(row['id']+'.bc') for row in csv.DictReader(stream, delimiter='\t')]
    compiled = inputs/'decoder-compiled'
    argv = [sys.executable, '-m', 'tools.componentizer.whole_kernel.compile_source',
        '--compiler', str(compiler), '--native', str(inputs/'native.vmlinux'),
        '--output', str(compiled), '--cache', str(scratch/'cache'), '--jobs', '1']
    for unit in units:
        argv += ['--source', str(unit)]
    run_step(raw, 'source', argv, minimum_memory=12)
    source = inputs/'decoder-selected.bc'
    run_step(raw, 'source-link', ['llvm-link-18', *map(str, units), '-o', str(source)], heavy=False)
    catalog = Components.discover(source, inputs/'native.vmlinux',
        work=inputs/'decoder-discovery', reader=inputs.parent/'runtime-reader-static',
        after_initmem=True)
    # This is explicitly a finite callable diagnostic, not all inline holders.
    catalog.catalog['components'] = [c for c in catalog.catalog['components']
        if c['id'] in ('function:seq_putc', 'function:__x64_sys_umask')]
    catalog.write(inputs/'decoder-catalog.json')
    recipe = json.loads((inputs/'finite-compose.json').read_text())
    recipe.update(catalog=str(inputs/'decoder-catalog.json'),
        units=str(compiled/'compilation.json'), resume=False)
    (inputs/'decoder-compose.json').write_text(json.dumps(recipe, indent=2)+'\n')
    run_step(raw, 'compose', [sys.executable, '-m', 'runtime.link.image_source',
        '--config', str(inputs/'decoder-compose.json'), '--out', str(inputs/'decoder-composed')],
        minimum_memory=12)
    run_step(raw, 'observer', ['make', '-C', str(inputs.parent/'runtime-source-ftrace'),
        'O='+str(inputs.parent/'runtime-kbuild'), 'LLVM=-18',
        'PAHOLE=/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole',
        'M='+str(inputs/'sequence-observer'),
        'KBUILD_EXTRA_SYMBOLS='+str(inputs.parent/'runtime-kbuild/vmlinux.symvers'), 'modules'],
        heavy=False)
    entries = json.loads((inputs/'decoder-composed/entries.json').read_text())
    live = inputs/'decoder-sequence-live'
    prepare([e for e in entries if e['target']=='seq_putc'], live/'core', pack_objects=True)
    (live/'module').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(inputs/'sequence-observer/image_source_fixture.ko', live/'module/image_source_fixture.ko')
    shutil.copyfile(inputs/'image-link', live/'image-link')
    environment = dict(os.environ, EBPFOS_IMAGE_SOURCE_INPUTS=str(live), EBPFOS_SOURCE_TARGET='seq_putc')
    for name in ('EBPFOS_IMAGE_SOURCE_MODULE', 'EBPFOS_SOURCE_CALLBACK', 'EBPFOS_EXPECT_TRUSTED_CALLX'):
        environment.pop(name, None)
    run_step(raw, 'sequence-kvm', [sys.executable, '-m', 'pytest', '--guest',
        '--kernel-image', str(inputs/'native.bzImage'), '--guest-results', str(raw/'sequence-kvm'),
        '--basetemp', str(scratch/'sequence-kvm'), '--junitxml', str(raw/'sequence-kvm.xml'),
        '-q', 'runtime/tests/test_image_source_kvm.py::test_image_source', '--tb=short'],
        env=environment, minimum_memory=12)
    state = inputs/'decoder-state-live'
    prepare([e for e in entries if e['target']=='__x64_sys_umask'], state, pack_objects=True)
    config = json.loads((inputs/'state-run.json').read_text())
    config['bundle'] = str(state)
    (inputs/'decoder-state-run.json').write_text(json.dumps(config, indent=2)+'\n')
    run_step(raw, 'state-kvm', [sys.executable, '-m', 'tools.eval', 'image-workloads',
        '--config', str(inputs/'decoder-state-run.json'), '--out', str(raw/'state-kvm')],
        minimum_memory=12)


def full(inputs, raw, scratch):
    # These are the operator's experiment prerequisites, not program checks.
    for phase in ('sequence-kvm', 'state-kvm'):
        if json.loads((raw/(phase+'-status.json')).read_text())['returncode']:
            raise RuntimeError('Complete composition awaits the finite global publication pass')
    print('Finite global checks passed; starting without the test lock per operator', flush=True)
    compiler = Path('/workspaces/asm-inputs/build/rung2-compiler-global-types')
    sources = json.loads((inputs/'source-modules.json').read_text())
    compiled = inputs/'full-compiled'
    argv = [sys.executable, '-m', 'tools.componentizer.whole_kernel.compile_source',
        '--compiler', str(compiler), '--native', str(inputs/'native.vmlinux'),
        '--output', str(compiled), '--cache', str(scratch/'cache'), '--jobs', '6']
    for source in sources:
        argv += ['--source', source]
    # Reuse available unit-cache records without growing node scratch.
    run_step(raw, 'full-source', argv, resume=True, minimum_memory=12,
        env=dict(os.environ, EBPFOS_WK_CACHE_POLICY='read-only'))
    catalog = inputs/'full-catalog/catalog.json'
    argv = [sys.executable, 'tools/rt.py', 'components', 'discover',
        '--ir', sources[0], '--image', str(inputs/'native.vmlinux'),
        '--reader', str(inputs.parent/'runtime-reader-static'),
        '--work', str(catalog.parent), '--out', str(catalog), '--after-initmem']
    for source in sources[1:]:
        argv += ['--source-module', source]
    run_step(raw, 'full-discovery', argv, resume=True, minimum_memory=12)
    compose_full(inputs, raw, scratch)


def compose_full(inputs, raw, scratch):
    # Reuse completed Source/catalog inputs when final packaging changes.
    compiled = inputs/'full-compiled'
    catalog = inputs/'full-catalog/catalog.json'
    os.environ['EBPFOS_TEST_TOOLS'] = str(scratch/'tools')
    from tests.toolchain import build
    recipe = json.loads((inputs/'finite-compose.json').read_text())
    recipe.update(catalog=str(catalog), units=str(compiled/'compilation.json'),
        linker=str(build('component_link/link.cpp')),
        packager=str(build('component_link/native_component.cpp')), resume=False, jobs=1)
    (inputs/'full-compose.json').write_text(json.dumps(recipe, indent=2)+'\n')
    run_step(raw, 'full-compose', [sys.executable, '-m', 'runtime.link.image_source',
        '--config', str(inputs/'full-compose.json'), '--out', str(inputs/'full-composed')],
        minimum_memory=12)
    finish_full(inputs, raw, scratch)


def pack_full(inputs, raw, scratch):
    run_step(raw, 'full-pack', [sys.executable, '-m', 'runtime.link.image',
        str(inputs/'full-composed/entries.json'), '--out', str(inputs/'full-composed'),
        '--pack-objects'], minimum_memory=12)


def extern_probe(inputs, raw, scratch, members=None):
    # Replay the actual failing boot-only holder without invoking its body.
    # The exporter exercises object intake and JIT through the shared route.
    recipe = json.loads((inputs/'full-compose.json').read_text())
    os.environ['EBPFOS_TEST_TOOLS'] = str(scratch/'tools')
    from tests.toolchain import build
    recipe.update(changed_members=members or ['zhaoxin_arch_events_quirk'],
        packager=str(build('component_link/native_component.cpp')))
    (inputs/'extern-probe.json').write_text(json.dumps(recipe, indent=2)+'\n')
    out = inputs/'extern-probe'
    run_step(raw, 'extern-compose', [sys.executable, '-m', 'runtime.link.image_source',
        '--config', str(inputs/'extern-probe.json'), '--out', str(out)], minimum_memory=12)
    # This retained diagnostic exporter predates gzip object intake. Use the
    # existing ordinary-ELF preparation mode; complete runtime stays packed.
    prepare(json.loads((out/'entries.json').read_text()), out)
    run_step(raw, 'extern-kvm', [sys.executable, '-m', 'tools.aot.export',
        '--files', str(out/'files.json'), '--driver', str(inputs.parent/'exporter/image_export'),
        '--kernel-image', str(inputs/'native.bzImage'), '--run', str(raw/'extern-kvm'),
        '--output', str(out/'export'), '--native', str(inputs/'native.o'),
        '--objtool', str(inputs.parent/'runtime-kbuild/tools/objtool/objtool'),
        '--config', str(inputs/'kernel.config'), '--source-config', str(inputs/'kernel.config'),
        '--memory-mib', '2048', '--cache', str(scratch/'extern-cache')], minimum_memory=12)


def finish_full(inputs, raw, scratch):
    # A completed composition is reusable when only delivery needs repair.
    config = json.loads((inputs/'state-run.json').read_text())
    config.update(bundle=str(inputs/'full-composed'), keep_native=False,
        coverage='complete-matching-runtime-input-set-global-publication')
    (inputs/'full-run.json').write_text(json.dumps(config, indent=2)+'\n')
    run_step(raw, 'full-runtime', [sys.executable, '-m', 'tools.eval', 'image-workloads',
        '--config', str(inputs/'full-run.json'), '--out', str(raw/'full-runtime')],
        minimum_memory=12)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('host', 'native', 'finish_native', 'finite', 'full', 'compose_full', 'pack_full', 'extern_probe', 'finish_full'))
    parser.add_argument('--inputs', type=Path, default=Path('/workspaces/nums-inputs/build/runtime-native-ftrace'))
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--scratch', type=Path, default=Path('/var/tmp/link-exception-decoder'))
    parser.add_argument('--member', action='append', help='Source member whose holders the extern probe loads')
    args = parser.parse_args()
    args.raw = args.raw.resolve()
    args.raw.mkdir(parents=True, exist_ok=True)
    args.scratch.mkdir(parents=True, exist_ok=True)
    if args.phase == 'extern_probe':
        extern_probe(args.inputs, args.raw, args.scratch, args.member)
    else:
        globals()[args.phase](args.inputs, args.raw, args.scratch)


if __name__ == '__main__':
    main()
