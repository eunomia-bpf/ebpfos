"""Configure or rebuild an AOT rung in one reusable Kbuild directory.

--rebuild NAME --inputs DIR --out RAW runs the existing full source pipeline.
--resume retains successful stages. Committed source exports can supply
--source-state JSON and the matching encoder through --pahole.
"""
import argparse
import gzip
import json
import os
import sys
import tarfile
from pathlib import Path
import subprocess
from tools.common import file_lock

ROOT = Path(__file__).resolve().parents[2]
STORE = Path('/workspaces/store')


def shared_native(source, inputs, raw, fragments, state, encoder, jobs, *, encoder_command=None):
    """Reuse config/Native by consumed inputs, independently of a queue request."""
    import inspect
    import shutil
    import tempfile
    from tools import toolchain
    from tools.eval.measure import run_step
    from tools.eval.whole_image.cache import key
    from tools.eval.whole_image.publication import digest
    kernel = state['kernel']['tree']
    encoder_command = encoder if encoder_command is None else encoder_command
    llvm = dict(version=subprocess.check_output(['clang-18', '--version'], text=True),
                clang=digest(Path(shutil.which('clang-18')).read_bytes()),
                linker=digest(Path(shutil.which('ld.lld-18')).read_bytes()),
                library=digest(toolchain.path('libLLVM.so').read_bytes()))
    config_key = key(dict(kernel=kernel, llvm=llvm, fragments=[p.read_text() for p in fragments],
                          recipe=inspect.getsource(configure)))
    config_stage = STORE/'config'/config_key
    config_stage.mkdir(parents=True, exist_ok=True)
    config = config_stage/'kernel.config'
    with file_lock(config_stage/'lock'):
        if not config.exists():
            with tempfile.TemporaryDirectory(dir=config_stage) as temporary:
                generated = configure(source, Path(temporary), fragments)
                shutil.copyfile(generated, config.with_suffix('.tmp'))
                config.with_suffix('.tmp').replace(config)
    tools = {name: toolchain.path(name) for name in (
        'function-sections.so', 'aot-source-declarations.so', 'namespace-private-bodies')}
    recipe = {name: digest((ROOT/name).read_bytes()) for name in (
        'tools/aot/build.py', 'tools/aot/ld.py', 'tools/aot/native_sections.py',
        'tools/componentizer/native_set/compile_original_unit.py')}
    identity = key(dict(kernel=kernel, kernel_source=str(source), config=config.read_text(), recipe=recipe,
                        tools={name:digest(path.read_bytes()) for name,path in tools.items()},
                        encoder=digest(encoder.read_bytes()),
                        encoder_recipe=digest(encoder_command.read_bytes()),
                        llvm=llvm,
                        flags=['LLVM=-18', 'native-only', 'native-ir']))
    stage = STORE/'native'/identity
    stage.mkdir(parents=True, exist_ok=True)
    products, work = stage/'products', stage/'build'
    (stage/'raw').mkdir(exist_ok=True)
    with file_lock(stage/'lock'):
        status = stage/'raw/native-status.json'
        if not status.exists() or json.loads(status.read_text())['returncode']:
            run_step(stage/'raw', 'native', [sys.executable, '-m', 'tools.aot.build',
                '--kernel-source', str(source), '--work', str(work), '--inputs', str(products),
                '--config', str(config), '--native-ir', str(products/'linked-ir.bc'),
                '--pahole', str(encoder_command), '--native-only', '--jobs', str(jobs)], resume=True)
    for path in products.iterdir():
        target = inputs/path.name
        if path.name in ('link.json', 'native-kcflags.txt', 'kernel.config'):
            target.unlink(missing_ok=True)
            shutil.copyfile(path, target)
        else:
            if target.is_dir() and not target.is_symlink():
                target.rename(inputs/(path.name+'.previous-native-'+identity))
            else:
                target.unlink(missing_ok=True)
            target.symlink_to(path, target_is_directory=path.is_dir())
    for path in (stage/'raw').glob('native-*'):
        target = raw/path.name
        if not target.exists(): target.symlink_to(path)
    if (stage/'raw/native.log').exists() and not (raw/'native.log').exists():
        (raw/'native.log').symlink_to(stage/'raw/native.log')
    (raw/'shared-native.json').write_text(json.dumps(dict(key=identity, config_key=config_key,
        products=str(products), work=str(work)))+'\n')
    return inputs/'kernel.config', work


def source_receipt(raw, label, state):
    import time
    provenance = Path(raw)/('source-'+label+'-'+str(time.time_ns()))
    provenance.mkdir(parents=True)
    if state is not None:
        (provenance/'source-state.json').write_text(json.dumps(state, indent=2)+'\n')
    return provenance


def prepare_tools(inputs, raw, jobs=2, *, work=None, source_root=None):
    """Materialize the rung's tool stage from the shared toolchain store."""
    from tools import toolchain
    from tools.eval.whole_image.cache import Cache
    sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
    from tools.eval.whole_image import run as compiler
    inputs, raw = Path(inputs), Path(raw)
    tools = inputs/'compiler'
    tools.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    options = {} if source_root is None else dict(source_root=source_root)
    compiler.KERNEL_BUILD = Path(work) if work is not None else inputs/'build'
    previous = raw/'compiler'
    if previous.exists():
        previous.rename(raw/('compiler-previous-'+str(len(list(raw.glob('compiler-previous-*')))).zfill(3)))
    compiler.CACHE = Cache(inputs/'cache', tools)
    llvm = toolchain.path('libLLVM.so', **options)
    compiler.CACHE.context = dict(llvm=compiler.CACHE.file(llvm))
    compiler.FROZEN_STAGES = None
    try:
        compiler.build_all(tools, raw/'compiler', jobs, **options)
    finally:
        compiler.CACHE.close()
        compiler.CACHE = None
    for name in ('census-unit', 'constant-names', 'split', 'koperation-ids', 'native-functions'):
        toolchain.install(name, tools/name, **options)
    return tools


def submit_rung(args, *, root=ROOT, home=None):
    import base64, hashlib
    from tools.jobs import HOME, submit
    home = HOME if home is None else home
    revision = subprocess.check_output(['git', 'rev-parse', args.commit],
                                       cwd=root, text=True).strip()
    patches = [Path(p).read_bytes() for p in args.patch]
    if args.kernel_source.resolve() != (root/'kernel').resolve():
        kernel = subprocess.check_output(['git', '-C', str(args.kernel_source),
                                          'rev-parse', 'HEAD'], text=True).strip()
        original = subprocess.check_output(['git', 'rev-parse', revision+':kernel'],
                                           cwd=root, text=True).strip()
        patches.append(('diff --git a/kernel b/kernel\nindex '+original+'..'+kernel+
                        ' 160000\n--- a/kernel\n+++ b/kernel\n@@ -1 +1 @@\n-Subproject commit '+
                        original+'\n+Subproject commit '+kernel+'\n').encode())
    kernel_patches = [Path(p).read_bytes() for p in args.kernel_patch]
    request = dict(commit=revision,
                   patches=[hashlib.sha256(p).hexdigest() for p in patches],
                   kernel_patches=[hashlib.sha256(p).hexdigest() for p in kernel_patches])
    source_key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
    source = Path(home).parent/'snapshots'/source_key/'source'
    argv = ['--rung', args.rung, '--jobs', str(args.jobs), '--out', str(args.out.resolve()),
            '--kernel-source', str(source/'kernel')]
    if getattr(args, 'resume', False):
        argv.append('--resume')
    if args.resume_from:
        trial = args.resume_from.resolve()
        previous = json.loads((trial/'request.json').read_text())
        prior = previous['argv']
        def argument(name, default):
            return prior[prior.index('--'+name)+1] if '--'+name in prior else str(default)
        inputs = argument('work', trial.parents[1]/'work')
        raw = argument('raw', trial/'raw')
        status = Path(raw)/'compile-status.json'
        resume_at = 'source' if status.exists() and json.loads(status.read_text())['returncode'] else 'export' if all(
            (Path(raw)/(stage+'-status.json')).exists() and
            json.loads((Path(raw)/(stage+'-status.json')).read_text())['returncode'] == 0
            for stage in ('prepare', 'pools')) else 'corpus'
        argv[argv.index('--kernel-source')+1] = argument('kernel-source', Path(previous['snapshot'])/'kernel')
        argv += ['--resume-at', resume_at, '--work', inputs, '--raw', raw,
                 '--resume-from', str(trial)]
    if getattr(args, 'to', None):
        argv += ['--to', args.to]
    if args.engine_image is not None:
        argv += ['--engine-image', str(args.engine_image.resolve())]
    for name in ('raw', 'work'):
        if getattr(args, name) is not None and '--'+name not in argv:
            argv += ['--'+name, str(getattr(args, name).resolve())]
    spec = dict(commit=revision, patches=[base64.b64encode(p).decode() for p in patches],
                kernel_patches=[base64.b64encode(p).decode() for p in kernel_patches],
                snapshot=str(source), python=sys.executable, source_state=str(source.parent/'source-state.json'),
                argv=argv, group='kvm' if args.resume_from and resume_at != 'source' else 'heavy',
                priority=100-int(args.rung.split('-', 1)[0]))
    identity, request = submit(spec, home=home, after=args.after)
    print(json.dumps(dict(job=identity, state='submitted', snapshot=str(source),
                          receipt=str(request.parent/'receipt.json'))))
    return 0



def configure(source, work, fragments):
    source, work = Path(source).resolve(), Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    make = ['make', '-C', str(source), 'O='+str(work), 'LLVM=-18']
    subprocess.run([*make, 'tinyconfig'], check=True)
    subprocess.run([str(source/'scripts/kconfig/merge_config.sh'), '-m', '-O', str(work),
                    str(work/'.config'), *map(str, fragments)], check=True)
    # Honor only the tiny base and requested fragments. olddefconfig would
    # enable unrelated defaults when a fragment opens a new Kconfig menu.
    subprocess.run([*make, 'KCONFIG_ALLCONFIG='+str(work/'.config'), 'allnoconfig'], check=True)
    return work/'.config'



def rebuild(name, inputs, raw, *, jobs=2, source=ROOT/'kernel', work=None,
            fragments=(), resume=False, source_state=None, pahole=None,
            resume_at=None, engine_image=None, to=None):
    """Build one configured source cohort through A; return its B measurement recipe."""
    from tools import toolchain
    from tools.eval.measure import run_step, retire_build_outputs
    sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
    from tools.eval.whole_image import run as compiler
    inputs, raw, source = (Path(p).resolve() for p in (inputs, raw, source))
    work = Path(work).resolve() if work is not None else inputs/'build'
    tools = inputs/'compiler'
    additional_fragments = fragments
    for path in (inputs, raw, tools):
        path.mkdir(parents=True, exist_ok=True)
    fragments = [ROOT/'configs/busybox-minimal.config', ROOT/'configs/aot-minimal.config']
    levels = ['01-minimal', '02-network', '03-filesystems', '04-isolation', '05-bpf', '06-full']
    level = levels.index(name) + 1
    for feature in ['network', 'filesystems', 'isolation'][:max(0, level-1)]:
        fragments.append(ROOT/'configs'/('aot-'+feature+'.config'))
    if level >= 5:
        fragments.append(ROOT/'experiments/measure/ladder/05-bpf.config')
    if level == 6:
        fragments.append(ROOT/'experiments/measure/ladder/06-full.config')
    fragments.extend(Path(path).resolve() for path in additional_fragments)
    # Preserve exact drafts, rather than presenting HEAD as the built source.
    def capture_state(label):
        identity = {}
        provenance = source_receipt(raw, label, source_state)
        if source_state is not None:
            return provenance
        for tree, repository in [('repository', ROOT), ('kernel', source)]:
            identity[tree] = dict(
                commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repository, text=True).strip(),
                status=subprocess.check_output(['git', 'status', '--porcelain'], cwd=repository, text=True))
            untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'],
                                                 cwd=repository, text=True).splitlines()
            with tarfile.open(provenance/(tree+'-untracked.tar.gz'), 'w:gz') as archive:
                for name_ in untracked:
                    path = repository/name_
                    if path.is_file() and path.suffix in {'.py', '.cpp', '.h', '.c', '.sh', '.json', '.config', '.inc', '.def', '.td', '.S', '.s', '.cmake'}:
                        archive.add(path, arcname=name_)
            patch = subprocess.check_output(['git', 'diff', '--binary', 'HEAD'], cwd=repository)
            (provenance/(tree+'-drafts.patch.gz')).write_bytes(gzip.compress(patch))
        (provenance/'source-state.json').write_text(json.dumps(identity, indent=2)+'\n')
        return provenance
    if resume_at:
        source_state = json.loads((source.parent.parent/'source-state.json').read_text())
        if (raw/'shared-native.json').exists():
            work = Path(json.loads((raw/'shared-native.json').read_text())['work'])
    if source_state is not None and (not resume_at or (raw/'shared-native.json').exists()):
        from tools.eval.whole_image.rebuild_snapshot import kernel_source
        source = kernel_source(Path('/workspaces/repository/kernel'), source_state['kernel']['tree'])
    provenance = capture_state("start")
    def step(stage, module, *args):
        run_step(raw, stage, [sys.executable, '-m', module, *map(str, args)], resume=resume)
    if resume_at:
        config = inputs/'kernel.config'
        original = json.loads((raw/'native-command.json').read_text())
        encoder_command = Path(original[original.index('--pahole')+1])
        os.environ['PAHOLE_BINARY'] = str(inputs/'pahole/build/pahole')
        modules = json.loads((inputs/'source-modules.json').read_text())
        inventories = [str(inputs/'inventory'/str(index)/'functions.tsv')
                       for index in range(len(modules))]
    else:
        config = inputs/'kernel.config'
        if source_state is None and not (resume and config.exists()):
            configure(source, work, fragments)
            config.write_bytes((work/'.config').read_bytes())
        # Kbuild uses the existing maintained encoder, built here from its pinned source.
        if pahole is None:
            run_step(raw, 'pahole', ['sh', str(ROOT/'scripts/build-pahole-globals.sh'),
                                   str(inputs/'pahole')], resume=resume, heavy=False)
        encoder = Path(pahole).resolve() if pahole is not None else inputs/'pahole/build/pahole'
        encoder_command = encoder if pahole is not None else ROOT/'scripts/pahole-globals.sh'
        os.environ['PAHOLE_BINARY'] = str(encoder)
        if source_state is not None and ((raw/'shared-native.json').exists() or
                not (resume and (raw/'native-status.json').exists())):
            config, work = shared_native(source, inputs, raw, fragments, source_state, encoder, jobs,
                                         encoder_command=encoder_command)
        else:
            step('native', 'tools.aot.build', '--kernel-source', source, '--work', work,
                 '--inputs', inputs, '--config', config, '--native-ir', inputs/'linked-ir.bc',
                 '--pahole', encoder_command, '--native-only', '--jobs', jobs)
        capture_state("native-built")
        if to == 'native':
            return None
        run_step(raw, "features", [sys.executable, str(ROOT/"tools/compiler.py"), "sections",
                 "capture-features", str(inputs/"native.bzImage"), str(inputs/"native.vmlinux"),
                 str(inputs)], resume=resume)
        tools_built = resume and any(raw.glob('source-tools-built-*/source-state.json'))
        if not tools_built:
            prepare_tools(inputs, raw, jobs, work=work)
            capture_state('tools-built')
        # A completed source cohort keeps its original compiler binaries. This
        # independent BTF reader also serves cohorts captured before it was built.
        if not (tools/'native-functions').exists():
            toolchain.install('native-functions', tools/'native-functions')
        step('exporter', 'tools.aot.build_export', '--kernel-source', source, '--output', inputs/'exporter')
        modules = json.loads((inputs/'source-modules.json').read_text())
        inventories = []
        for index, module in enumerate(modules):
            inventory = inputs/'inventory'/str(index)
            run_step(raw, 'inventory-'+str(index), [str(tools/'split'), '--input', module,
                     '--out', str(inventory), '--selection-file', '/dev/null'], resume=resume)
            inventories.append(str(inventory/'functions.tsv'))
    if not resume_at or resume_at == 'source':
        run_step(raw, 'compile', list(map(str, [sys.executable, ROOT/'tools/compiler.py', 'whole-kernel', 'compile-source',
             '--compiler', tools, '--native', inputs/'native.vmlinux', '--output', inputs/'compiled',
             '--cache', inputs/'cache', '--jobs', jobs,
             *[arg for module in modules for arg in ('--source', module)]])), resume=resume)
    if to == 'source':
        capture_state('source-complete')
        return None
    if resume_at != 'export':
        # Census consumes retained LLVM, not the Source backend's BPF objects.
        retirement = raw/'retired-compiler-originals.json'
        retired = json.loads(retirement.read_text()) if retirement.exists() else []
        retired.extend(retire_build_outputs(dict(build_outputs=[
            str(path) for path in (inputs/'compiled').glob('*/program.o')]), inputs/'receipts'))
        retirement.write_text(json.dumps(sorted(set(retired)))+'\n')
        run_step(raw, 'native-symbols', [str(tools/'native-functions'),
                 str(inputs/'native.vmlinux')], resume=resume, heavy=False)
        # Source BTF does not describe compiler-private calling conventions.
        # Reuse the original Native/Source planner's role authority; physical AOT
        # entry sites do not turn a private body into a public call boundary.
        if not (tools/'link-units').exists():
            toolchain.install('link-units', tools/'link-units')
        run_step(raw, 'native-entry-roles', [str(tools/'link-units'), modules[0],
                 str(inputs/'native.vmlinux'),
                 *[arg for module in modules[1:] for arg in ('--source-module', module)]], resume=resume)
        roles = json.loads((raw/'native-entry-roles.log').read_text())['entries']
        private = {entry['symbol'] for entry in roles if entry.get('private_to_holders')}
        callable_names = set((raw/'native-symbols.log').read_text().splitlines())-private
        namespace = inputs/'native-callable-symbols.txt'
        namespace.write_text(''.join(name+'\n' for name in sorted(callable_names)))
        step('prepare', 'tools.aot.census', '--census', inputs/'compiled',
             '--native', inputs/'native.o', '--output', inputs/'prepared',
             '--compiler', tools/'census-unit', '--codegen', tools/'bpf-codegen', '--jobs', jobs,
             '--native-symbols', namespace,
             *(['--reuse-prepared', inputs/'prepared'] if resume and
               (inputs/'prepared/preparation.csv').is_file() else []))
        run_step(raw, 'bindings', [str(tools/'koperation-ids'), str(inputs/'native.vmlinux'),
                                  str(inputs/'native.vmlinux')], resume=resume)
        step('pools', 'tools.aot.prepare_image_inputs', '--inputs', inputs/'prepared',
             '--names-tool', tools/'constant-names', '--bindings', raw/'bindings.log',
             '--codegen', tools/'bpf-codegen', '--jobs', jobs)
        # A failed pool stage keeps every IR input for retry. After its successful
        # receipt, this cohort resumes at export; those later stages read BPF,
        # pools and metadata. Original Native/optimizer inputs and lowered facts stay.
        originals = [str(path) for parent, name_ in ((inputs/'compiled', 'source.bc'),
                                                    (inputs/'prepared', 'load.bc'))
                     for path in parent.glob('*/'+name_)]
        retired.extend(retire_build_outputs(dict(build_outputs=originals), inputs/'receipts'))
        retirement.write_text(json.dumps(sorted(set(retired)))+'\n')
    exported = inputs/'export'
    export_failures = None
    try:
        step('A', 'tools.aot.census_export', '--files', inputs/'prepared/export/files.json',
             '--constant-pools', inputs/'prepared/pools.json', '--driver', inputs/'exporter/image_export',
             '--kernel-image', engine_image or inputs/'native.bzImage', '--run', raw/'verification-kvm',
             '--output', exported, '--native', inputs/'native.o',
             '--objtool', work/'tools/objtool/objtool', '--config', config, '--source-config', config,
             *(['--memory-mib', '8192'] if level == 2 else []),
             *(['--resume'] if resume else []))
    except RuntimeError:
        # B runs on the image built from what A exported; a function A
        # could not load stays native. The rung still reports A as failed.
        if not (exported/'manifest.json').is_file():
            raise
        export_failures = str(exported/'receipt.json')
    capture_state('A-complete')
    if to == 'export':
        return None
    # A's JIT objects carry only the runtime patch sites they emit; the link
    # also needs the census compiler's bound captures for each exported body.
    bound = exported/'bound-manifest.json'
    step('captures', 'tools.aot.capture_sites', '--native', inputs/'native.o',
         '--prepared', inputs/'prepared', '--manifest', exported/'manifest.json',
         '--compiler', tools/'census-unit', '--output', bound)
    # Keep the same workload as the published record; rebuild its disk bytes.
    block = inputs/'virtio-block.raw'
    with block.open('wb') as stream:
        stream.write(b'EBPFOS rung 1 virtio block\n')
        stream.truncate(1048576)
    workload = json.loads((ROOT/'experiments/aot/a3d'/('rung'+str(level))/'config.json').read_text())
    workload['extra_qemu_args'] = [arg.replace('/workspaces/rung1-inputs/virtio-block.raw', str(block))
                                   for arg in workload['extra_qemu_args']]
    if workload.get('filesystem_image_setup'):
        fixture = inputs/'filesystem-fixture'
        fixture.mkdir(exist_ok=True)
        (fixture/'oracle.txt').write_text('EBPFOS-EXT4\n')
        disk = inputs/'filesystems.raw'
        with disk.open('wb') as stream:
            stream.truncate(16777216)
        run_step(raw, 'filesystem-input', ['mke2fs', '-q', '-t', 'ext4', '-F',
                 '-d', str(fixture), str(disk)], heavy=False)
        workload['extra_qemu_args'] = [arg.replace('/workspaces/IMAGE-inputs/filesystems.raw', str(disk))
                                       for arg in workload['extra_qemu_args']]
    boot = {key: workload[key] for key in ('workloads', 'extra_qemu_args')}
    if 'native-subsystems' in workload.get('files', {}):
        probe = inputs/'native-subsystems'
        run_step(raw, 'bpf-input', ['cc', '-static', '-O2', '-pthread', '-D__EXPORTED_HEADERS__',
                 str(ROOT/'runtime/measure/native_subsystems.c'), '-o', str(probe)], heavy=False)
        boot['files'] = {'native-subsystems': str(probe)}
    boot.update(mode='aot', cycles=1, memory_mib=2048, timeout_seconds=180,
                native_image=str(inputs/'native.bzImage'), aot_image=str(inputs/'aot.bzImage'),
                aot_vmlinux=str(inputs/'aot.vmlinux'))
    recipe = dict(staged=True, measurement_rung=levels[level-1], definitions=inventories,
                  census=str(inputs/'compiled'), native_vmlinux=str(inputs/'native.vmlinux'),
                  native_source_root=str(source), inventory_source_root='/'.join(source.parts[-2:]),
                  verification_records=[str(p) for p in sorted(exported.glob('batch-*/objects/functions.csv'))],
                  export_records=[str(p) for p in sorted(exported.glob('batch-*/objects/functions.csv'))],
                  link=dict(kernel_source=str(source), work=str(work), inputs=str(inputs),
                            config=str(config), manifest=str(bound),
                            pahole=str(encoder_command), link_only=True, jobs=jobs),
                  boot=boot, source_state=str(provenance/'source-state.json'),
                  input_scope=('Retained producer stages; resumed export in ' if resume_at else
                               'Fresh source rebuild in ')+str(inputs)+
                              '; source commits and concurrent drafts retained under '+str(raw)+
                              '. No canonical retained compiler, export or image is substituted.')
    if resume_at:
        recipe['resumed_at'] = resume_at
    if export_failures:
        recipe['export_failures'] = export_failures
    if engine_image:
        recipe['export_engine_image'] = str(engine_image)
    (inputs/'measurement.json').write_text(json.dumps(recipe, indent=2)+'\n')
    return recipe

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-source', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--rebuild', help='prepare a complete source rung through KVM export')
    parser.add_argument('--prepare-tools', action='store_true', help='resume only the shared tool stage and record its completion')
    parser.add_argument('--source-root', type=Path, help='frozen source export for tool preparation')
    parser.add_argument('--inputs', type=Path, help='cohort inputs for --rebuild')
    parser.add_argument('--out', type=Path, help='raw execution output for --rebuild')
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--source-state', type=Path,
                        help='recorded source state for a committed source export')
    args = parser.parse_args()
    if args.prepare_tools:
        prepare_tools(args.inputs, args.out, args.jobs, work=args.work,
                      source_root=args.source_root)
        source_receipt(args.out, 'tools-built', json.loads(args.source_state.read_text()))
        return
    command = [sys.executable, '-m', 'tools.eval', 'measure', '--rung',
               args.rebuild or '01-minimal', '--kernel-source', str(args.kernel_source),
               '--jobs', str(args.jobs), '--work', str(args.inputs or args.work)]
    if args.out:
        command += ['--raw', str(args.out)]
    return subprocess.call(command, cwd=ROOT)


if __name__ == '__main__':
    main()
