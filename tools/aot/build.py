"""Build native and AOT kernels with the normal Kbuild link and objtool steps."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
from tools import toolchain
from tools.common import file_lock
from tools.componentizer.native_set.compile_original_unit import recipe_commands

from tools.aot.btf import required_ids, resolve
from tools.aot.x86 import build_decoder
from tools.aot.outputs import replace_if_changed, write_if_changed

ROOT = Path(__file__).resolve().parents[2]


def stock(source_repository, tree, native_config, revision, raw, *, seed, jobs=None, pahole=None):
    """Build an upstream stock baseline in its shared configuration tree.

    Source is an immutable git archive from the existing object database.
    Seed with existing Native build products on independent inodes, then let
    ordinary Kbuild own source/config/command changes. No producer pass is injected.
    """
    from tools.aot.outputs import write_if_changed
    tree, raw = Path(tree).resolve(), Path(raw).resolve()
    source, work = tree/'kernel', tree/'build'
    for folder in (tree, raw, source, work):
        folder.mkdir(parents=True, exist_ok=True)
    def command(label, arguments, **kwargs):
        with (raw/(label+'.log')).open('w') as log:
            subprocess.run(list(map(str, arguments)), stdout=log,
                           stderr=subprocess.STDOUT, check=True, **kwargs)
    marker = tree/'source.commit'
    if not marker.is_file():
        present = subprocess.run(['git', '-C', str(source_repository), 'cat-file',
                                  '-e', revision+'^{commit}'], capture_output=True)
        if present.returncode:
            command('stock-source-fetch', ['git', '-C', source_repository,
                    'fetch', '--no-tags', '--depth=1', 'origin', revision])
        with (raw/'stock-source-archive.log').open('w') as log:
            archive = subprocess.Popen(['git', '-C', str(source_repository),
                'archive', '--format=tar', revision], stdout=subprocess.PIPE, stderr=log)
            subprocess.run(['tar', '-x', '-C', source], stdin=archive.stdout,
                           stdout=log, stderr=log, check=True)
            archive.stdout.close()
            if archive.wait():
                raise subprocess.CalledProcessError(archive.returncode, archive.args)
        write_if_changed(marker, revision+chr(10))
    seeded = tree/'build.seed'
    if not seeded.is_file():
        command('stock-seed', ['cp', '-a', '--reflink=auto', str(Path(seed).resolve())+'/.', work])
        write_if_changed(seeded, str(Path(seed).resolve())+chr(10))
    # git archive preserves upstream times. When adopting Native build
    # products, changed stock sources must instead be newer than the copied
    # targets, just as files changed by a Git checkout are. Equal files keep
    # their time; Kbuild owns the resulting dependency traversal.
    transition = tree/'source.seed'
    if not transition.is_file():
        import filecmp
        original = Path(seed).resolve().parent/'kernel'
        for path in source.rglob('*'):
            peer = original/path.relative_to(source)
            if path.is_file() and not path.is_symlink() and (
                    not peer.is_file() or not filecmp.cmp(path, peer, shallow=False)):
                path.touch()
        write_if_changed(transition, str(original)+chr(10))
    requested = tree/'kernel.config'
    write_if_changed(requested, Path(native_config).read_text())
    write_if_changed(work/'.config', requested.read_text())
    jobs = len(os.sched_getaffinity(0)) if jobs is None else jobs
    make = ['make', '-C', str(source), 'O='+str(work), 'LLVM=-18', '-j'+str(jobs)]
    if pahole is not None:
        make.append('PAHOLE='+str(pahole))
    environment = dict(os.environ, SOURCE_DATE_EPOCH='0',
        KBUILD_BUILD_TIMESTAMP='1970-01-01 00:00:00 +0000', KBUILD_BUILD_USER='ebpfos',
        KBUILD_BUILD_HOST='ebpfos', KBUILD_BUILD_VERSION='1')
    command('stock-olddefconfig', [*make, 'olddefconfig'], env=environment)
    command('stock-build', [*make, 'bzImage', 'vmlinux'], env=environment)
    inputs = tree/'inputs'
    inputs.mkdir(exist_ok=True)
    _refresh(work/'arch/x86/boot/bzImage', inputs/'stock.bzImage')
    _refresh(work/'vmlinux', inputs/'stock.vmlinux')
    _refresh(work/'.config', inputs/'kernel.config')
    import difflib
    (raw/'stock-config.diff').write_text(''.join(difflib.unified_diff(
        Path(native_config).read_text().splitlines(True),
        (work/'.config').read_text().splitlines(True), fromfile='current Native',
        tofile='upstream stock')))
    (raw/'stock-build.json').write_text(json.dumps(dict(source_revision=revision,
        source=str(source), build=str(work), command=make,
        readahead_recipe=(work/'mm/.readahead.o.cmd').read_text(),
        compiler=subprocess.check_output(['clang-18','--version'], text=True),
        linker=subprocess.check_output(['ld.lld-18','--version'], text=True)), indent=2)+chr(10))
    return inputs/'stock.bzImage'


def compile_pass(source, output, *, plugin=True, libraries=('core', 'passes'), extra_flags=()):
    """Compatibility for retained jobs; the shared toolchain owns compilation."""
    name = Path(source).stem.replace('_', '-')
    if name == 'source-declarations':
        name = 'aot-source-declarations'
    options = {}
    for flag in extra_flags:
        flag = str(flag)
        if flag.endswith('.a'):
            options['library'] = Path(flag)
        elif flag.startswith('-I') and flag.endswith('/tools/lib'):
            options['kernel_source'] = Path(flag[2:]).parent.parent
    return toolchain.install(name + ('.so' if plugin else ''), output, **options)


def compiler_flags(inputs, plugin, producer, link_only, native_ir=None, *, source=None, work=None):
    recipe = inputs/'native-kcflags.txt'
    if link_only:
        # Retained inputs may predate entry reservations. Keep their build
        # flags; a relink cannot add machine-code space to their functions.
        return recipe.read_text().rstrip('\n') if recipe.exists() else \
            '-ffunction-sections -fpass-plugin='+str(plugin)
    passes = [plugin] if producer == plugin else [plugin, producer]
    frontend = ['-Xclang','-load','-Xclang',str(inputs/'source-declarations.so'),
                '-Xclang','-add-plugin','-Xclang','ebpfos-source-declarations',
                '-Xclang','-plugin-arg-ebpfos-source-declarations','-Xclang','abi-types']
    capture = ('-save-temps=obj -fsave-optimization-record -foptimization-record-passes=inline '
               if native_ir else '')
    flags = ('-ffunction-sections '+capture+' '.join(frontend)+' '+
             ' '.join('-fpass-plugin='+str(path) for path in passes))
    # Kbuild reruns a command when its text changes. The plugins' newest time
    # is part of the text, so a changed plugin recompiles what it compiles
    # (audit 2026-11-07 F03); an unchanged plugin keeps every object.
    tools = [Path(path) for path in (*passes, inputs/'source-declarations.so') if Path(path).exists()]
    if tools:
        flags += ' -D__EBPFOS_PLUGIN_EPOCH='+str(max(int(tool.stat().st_mtime) for tool in tools))
    if source is not None and work is not None:
        flags += (' -ffile-prefix-map='+str(source)+'=/ebpfos/source'
                  ' -ffile-prefix-map='+str(work)+'=/ebpfos/build')
    recipe.write_text(flags+'\n')
    return flags


def _relink(work):
    """Make Kbuild link vmlinux.o again: the previous one moves aside and
    nothing is deleted (operator, 2026-11-07: "工具链里面也没任何 rm")."""
    current = Path(work)/'vmlinux.o'
    if current.exists():
        os.replace(current, current.with_name('vmlinux.o.previous'))


def _link_tools(work, tools, reference=None):
    """The Native link runs the LTO plugin, ld.py and pahole, which Kbuild does
    not list: when one is newer than the last Native link (vmlinux.o, or after
    an AOT link the captured native.o), link again (audit F03, F09, F12)."""
    current = Path(work)/'vmlinux.o'
    reference = Path(reference) if reference else current
    newest = max((Path(tool).stat().st_mtime for tool in tools if tool and Path(tool).is_file()), default=0)
    if current.exists() and (not reference.exists() or newest > reference.stat().st_mtime):
        _relink(work)


def _stamp(path):
    return path.stat().st_mtime_ns if path.exists() else None


def native_storage_encoder(inputs, pahole, native_ir):
    """Complete Native storage in Kbuild's detached BTF before it is linked."""
    from tools.componentizer.native_set.relink_registered_image import storage_encoder_wrapper
    completer = inputs/'complete-global-vars'
    toolchain.install('complete-global-vars', completer)
    wrapper = inputs/'pahole-storage.py'
    write_if_changed(wrapper, storage_encoder_wrapper(None, pahole=Path(pahole),
        storage_completer=completer, storage_source=native_ir))
    wrapper.chmod(0o755)
    return wrapper


def _link_mode(work, mode=None):
    """Which link produced the tree's vmlinux.o: 'native' or 'aot'."""
    marker = Path(work)/'.ebpfos-link-mode'
    if mode is not None:
        marker.write_text(mode)
    return marker.read_text() if marker.is_file() else None


def _refresh(source, target):
    """Copy unless the target is this source's copy (copy2 keeps the time), so
    an unchanged target keeps its time and any other source is copied, older
    ones too (audit 2026-11-07 F31)."""
    source, target = Path(source), Path(target)
    if (target.is_file() and target.stat().st_mtime_ns == source.stat().st_mtime_ns
            and target.stat().st_size == source.stat().st_size):
        return
    shutil.copy2(source, target)


def capture_native_sources(work, output, namespace_tool, *, optimizer_inputs=None, environment=None):
    """Retain original optimizer inputs and C units omitted by full LTO."""
    work, output = Path(work).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    seen, modules = set(), []

    def visit(path, prefix='', unit=None):
        path = (work/path).resolve()
        key = (path, prefix)
        if key in seen: return
        seen.add(key)
        unit = path if unit is None else unit
        if path.suffix == '.a':
            for member in subprocess.check_output(['llvm-ar-18', 't', path], text=True).splitlines():
                visit(Path(member), prefix)
            return
        with path.open('rb') as stream:
            magic = stream.read(4)
        args = recipe_commands(path.with_name('.'+path.name+'.cmd'))[0]
        if 'objcopy' in Path(args[0]).name:
            namespace = ''
            for i, arg in enumerate(args):
                if arg.startswith('--prefix-symbols='): namespace = arg.split('=', 1)[1]
                elif arg == '--prefix-symbols': namespace = args[i+1]
            visit(Path(args[-2]), prefix+namespace, unit)
            return
        if '-c' in args:
            source = Path(args[-1])
            if source.suffix in ('.S', '.s'):
                return  # assembly source keeps its declared native exception
            index = args.index('-o')
            relative = unit.relative_to(work)
            retained = output/relative
            retained.parent.mkdir(parents=True, exist_ok=True)
            command = retained.with_suffix('.cmd')
            _refresh(path.with_name('.'+path.name+'.cmd'), command)
            observed = dict(object=str(relative), symbol_prefix=prefix, command=str(command),
                            input=None, remarks=None)
            if optimizer_inputs is not None:
                optimizer_inputs.append(observed)
            if '-save-temps=obj' in args and '-fsave-optimization-record' in args:
                # These are the actual frontend optimizer input and remarks,
                # not a later replay attributed to the original Native build.
                produced = (work/args[index+1]).resolve()
                original_input = retained.with_suffix('.preopt.bc')
                remarks = retained.with_suffix('.opt.yaml')
                _refresh(produced.with_suffix('.bc'), original_input)
                _refresh(produced.with_suffix('.opt.yaml'), remarks)
                observed.update(input=str(original_input), remarks=str(remarks))
                # Native objects and required optimizer inputs are retained.
                # Preprocessed text and generated assembly are only scratch.
                for suffix in ('.i', '.s'):
                    produced.with_suffix(suffix).unlink(missing_ok=True)
            if magic in (b'BC\xc0\xde', b'\xde\xc0\x17\x0b'):
                return  # this optimized input is in the full-LTO module
            original = output/relative.with_suffix('.source.bc')
            renamed = output/relative.with_suffix('.bc')
            original.parent.mkdir(parents=True, exist_ok=True)
            if namespace_tool is None:
                # Finalize owning producer observations from the same retained
                # build without replaying or attributing a new compiler run.
                if not renamed.is_file():
                    raise FileNotFoundError(renamed)
                modules.append(renamed)
                return
            if renamed.is_file() and renamed.stat().st_mtime >= path.stat().st_mtime:
                modules.append(renamed)  # Kbuild did not rebuild this object
                return
            args[index+1] = str(original)
            # This existing Source replay must not overwrite or masquerade
            # as the original Native optimizer evidence copied above.
            args = [arg for arg in args if arg not in ('-save-temps=obj',
                    '-fsave-optimization-record', '-foptimization-record-passes=inline')]
            args.insert(args.index('-c'), '-emit-llvm')
            args = [('-Wp,-MMD,'+str(original)+'.d') if arg.startswith('-Wp,-MMD,')
                    else arg for arg in args]
            with original.with_suffix('.log').open('w') as log:
                subprocess.run(args, cwd=work, stdout=log, stderr=subprocess.STDOUT,
                               check=True, env=environment)
            subprocess.run([namespace_tool, '--prefix', original, prefix, renamed],
                           check=True, env=environment)
            modules.append(renamed)
            return
        # A native relocatable link can combine ordinary C and assembly units.
        # Follow those recorded inputs, instead of predicting function eligibility.
        if '-r' in args:
            index = args.index('-o')
            for i, arg in enumerate(args):
                if i != index+1 and not arg.startswith('-') and Path(arg).suffix in ('.o', '.a'):
                    visit(Path(arg), prefix)
            return
        raise RuntimeError('unhandled native Kbuild producer: '+shlex.join(args))

    visit(work/'vmlinux.a')
    return modules


def build(source, work, inputs, config, **options):
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    with file_lock(work/'.kernel-link.lock'):
        return _build(source, work, inputs, config, **options)


def _build(source, work, inputs, config, *, jobs=8, manifest=None, link_only=False,
          function_pass=None, pahole=None, native_ir=None, native_only=False, stage=None):
    # `stage` is a candidate destination: the three products are written there and
    # `inputs/` is left as it was, so a candidate that fails its boot never replaces
    # the installed image. Installing is a separate step after that boot.
    source, work, inputs = (Path(p).resolve() for p in (source, work, inputs))
    products = Path(stage).resolve() if stage else inputs
    products.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    inputs.mkdir(parents=True, exist_ok=True)
    plugin = Path(function_pass).resolve() if function_pass else inputs/'init-sections.so'
    producer = inputs/'lto-sections.so' if function_pass else plugin
    make = ['make', '-C', str(source), 'O='+str(work), 'LLVM=-18', f'-j{jobs}']
    original_pahole = pahole
    if not link_only and pahole and native_ir:
        pahole = native_storage_encoder(inputs, pahole, Path(native_ir).resolve())
    if pahole:
        make.append('PAHOLE='+str(Path(pahole).resolve()))
    if not link_only:
        toolchain.install('function-sections.so', producer)
        toolchain.install('aot-source-declarations.so', inputs/'source-declarations.so')
    # One prepared build serves multiple images. A retained-object link must
    # restore its requested configuration before Kbuild reads generated inputs.
    config_changed = Path(config).resolve() != work/'.config' and (
        not (work/'.config').exists() or
        Path(config).read_bytes() != (work/'.config').read_bytes())
    if config_changed:
        shutil.copyfile(config, work/'.config')
    if not link_only or config_changed:
        subprocess.run([*make, 'olddefconfig'], check=True)
    if 'CONFIG_X86_KERNEL_IBT=y\n' not in (work/'.config').read_text() and not any(
            line in (work/'.config').read_text() for line in
            ('CONFIG_LTO_CLANG_FULL=y\n', 'CONFIG_LTO_CLANG_THIN=y\n')):
        raise ValueError('Use an IBT or LTO configuration: the final link must consume vmlinux.o')
    make.append('KCFLAGS='+compiler_flags(inputs, plugin, producer, link_only, native_ir,
                                         source=source, work=work))
    native = inputs/'native.o'
    path = inputs/'link.json'
    env = dict(os.environ, AOTLINK_CONFIG=str(path), SOURCE_DATE_EPOCH='0',
               KBUILD_BUILD_TIMESTAMP='1970-01-01 00:00:00 +0000',
               KBUILD_BUILD_USER='ebpfos', KBUILD_BUILD_HOST='ebpfos', KBUILD_BUILD_VERSION='1',
               EBPFOS_NATIVE_SOURCE_TREE=str(source), EBPFOS_NATIVE_BUILD_TREE=str(work))
    if not link_only:
        # Save the relocatable native input before objtool mutates it, while
        # allowing the original native link to continue without replacement.
        capture = dict(native_object=str(native), capture_native=True,
                       lto_pass=str(inputs/'lto-sections.so' if function_pass else plugin))
        if native_ir:
            capture['native_ir'] = str(Path(native_ir).resolve())
        path.write_text(json.dumps(capture)+'\n')
        # Kbuild relinks vmlinux.o only when an input changed; an unchanged
        # tree keeps the native object and IR it captured last time.
        mode = _link_mode(work)
        if mode not in ('native', 'aot'):
            _relink(work)
        _link_tools(work, [capture['lto_pass'], ROOT/'tools/aot/ld.py',
                           os.environ.get('PAHOLE_BINARY', ''), original_pahole,
                           pahole, inputs/'complete-global-vars'], native if mode == 'aot' else None)
        native_make = [*make, 'LD='+str(ROOT/'tools/aot/ld.py'), 'bzImage', 'vmlinux']
        outputs = [work/'vmlinux.o', work/'vmlinux', work/'arch/x86/boot/bzImage']
        before = [_stamp(output) for output in outputs]
        subprocess.run(native_make, env=env, check=True)
        after = [_stamp(output) for output in outputs]
        # After an AOT link the tree's vmlinux.o is the AOT one. Kbuild keeps
        # it when no Native input changed since, and then the Native outputs
        # in inputs/ are current: no Native link runs (audit 2026-11-07 F12).
        # When Kbuild kept it but remade the final images, those came from the
        # AOT vmlinux.o, so the Native link runs again.
        relinked = not (mode == 'aot' and before[0] is not None and after[0] == before[0])
        if not relinked and after != before:
            _relink(work)
            subprocess.run(native_make, env=env, check=True)
            relinked = True
        if relinked:
            _link_mode(work, 'native')
            _refresh(work/'vmlinux', inputs/'native.vmlinux')
            _refresh(work/'arch/x86/boot/bzImage', inputs/'native.bzImage')
        if native_ir:
            namespace_tool = inputs/'namespace-private-bodies'
            toolchain.install('namespace-private-bodies', namespace_tool)
            optimizer_inputs = []
            units = capture_native_sources(work, inputs/'native-units', namespace_tool,
                                           optimizer_inputs=optimizer_inputs, environment=env)
            capture['native_inline_inputs'] = dict(source_archive=str(work/'vmlinux.a'),
                frontend=optimizer_inputs, lto=dict(
                    input=str(Path(native_ir).resolve().with_suffix('.preopt.bc')),
                    remarks=str(Path(native_ir).resolve().with_suffix('.opt.yaml'))))
            path.write_text(json.dumps(capture, indent=2)+'\n')
            # Keep separate native compilation models. In particular, early
            # position-independent C must not inherit the main code model.
            modules = [str(Path(native_ir).resolve()), *map(str, units)]
            listing = json.dumps(modules, indent=2)+'\n'
            if not (inputs/'source-modules.json').is_file() or (inputs/'source-modules.json').read_text() != listing:
                (inputs/'source-modules.json').write_text(listing)
        if native_only:
            _refresh(work/'.config', inputs/'kernel.config')
            return dict(native_image=str(inputs/'native.bzImage'))
    legacy = work/'vmlinux.native.o'
    if link_only and not native.exists() and legacy.is_file():
        shutil.copyfile(legacy, native)
    settings = dict(native_object=str(native),
                    tiers_csv=str(inputs/'tiers.csv'), counts_json=str(inputs/'counts.json'),
                    reuse_native=native.is_file())
    if path.is_file():
        previous = json.loads(path.read_text())
        if 'native_inline_inputs' in previous:
            settings['native_inline_inputs'] = previous['native_inline_inputs']
    names = set()
    if manifest:
        settings['manifest'] = str(Path(manifest).resolve())
        names = required_ids(json.loads(Path(manifest).read_text()))
    if manifest:
        tool = inputs/'btf-ids'
        tool_sources = [ROOT/'tools/aot/btf_ids.c', work/'tools/bpf/resolve_btfids/libbpf/libbpf.a']
        if not tool.is_file() or max(path.stat().st_mtime for path in tool_sources) > tool.stat().st_mtime:
            subprocess.run(['clang-18', '-O2', '-I'+str(source/'tools/lib'),
                            '-I'+str(source/'tools/include/uapi'), *map(str, tool_sources),
                            '-lelf', '-lz', '-lzstd', '-o', str(tool)], check=True)
        settings.update(btf_ids_tool=str(tool), btf_image=str(inputs/'native.vmlinux'))
        decoder = inputs/'native-insn.so'
        build_decoder(source, work, decoder)
        settings['x86_decoder'] = str(decoder)
    path.write_text(json.dumps(settings, indent=2)+'\n')
    link_make = [*make, '-W', 'vmlinux.a']
    if settings['reuse_native']:
        # The wrapper consumes the retained native.o, not these frontend
        # inputs. Keep Kbuild's final link and objtool without recompiling
        # unused archives when this build last served another image input.
        subprocess.run([*make, 'outputmakefile'], env=env, check=True)
        boot_recipe = work/'arch/x86/boot/compressed/.vmlinux.cmd'
        if boot_recipe.is_file():
            libraries = [os.path.relpath(work/arg, work)
                         for arg in recipe_commands(boot_recipe)[0]
                         if not arg.startswith('-') and Path(arg).suffix == '.a'
                         and not (work/arg).is_file()]
            if libraries:
                subprocess.run([*make, *dict.fromkeys(libraries)], env=env, check=True)
        link_make = [*make]
        # -o is not inherited by recursive make. Start in Kbuild's prepared
        # output directory and suppress its directory-printing re-exec so
        # it applies before walking native prerequisites.
        link_make[2] = str(work)
        # Cached linker scripts and module lists also depend on Kbuild's
        # phony whole-source frontend. They belong to this prepared build.
        old_inputs = ['--no-print-directory', '-o', '.']
        ignored = {'vmlinux.a'}
        recipe = work/'.vmlinux.o.cmd'
        if recipe.is_file():
            command = recipe_commands(recipe)[0]
            result = command[command.index('-o')+1] if '-o' in command else ''
            ignored.update(arg for arg in command if not arg.startswith('-')
                           and arg != result and Path(arg).suffix in ('.a', '.o', '.lds'))
        for name in sorted(ignored):
            dependency = Path(name)
            if dependency.is_absolute() and dependency.is_relative_to(work):
                name = str(dependency.relative_to(work))
            old_inputs += ['-o', name]
        # Kbuild recurses again for vmlinux.o; GNU make drops -o from
        # MAKEFLAGS. Keep the retained graph in those invocations too.
        link_make += [*old_inputs, 'MAKE='+shlex.join([make[0], *old_inputs])]
    # The manifest/JSON contents are not Kbuild prerequisites. Force the
    # wrapper to consume this invocation's inputs even when LD is unchanged.
    _relink(work)
    _link_mode(work, 'aot')
    subprocess.run([*link_make, 'LD='+str(ROOT/'tools/aot/ld.py'),
                    'bzImage', 'vmlinux'], env=env, check=True)
    counts = json.loads((inputs/'counts.json').read_text())
    if names and resolve(tool, work/'vmlinux', names) != counts['btf_ids']:
        # Linking JIT code may change BTF ordering. Resolve against that final
        # BTF, then link the constants again; code values do not create types.
        shutil.copyfile(work/'vmlinux', inputs/'btf-source.vmlinux')
        settings['btf_image'] = str(inputs/'btf-source.vmlinux')
        path.write_text(json.dumps(settings, indent=2)+'\n')
        _relink(work)
        subprocess.run([*link_make, 'LD='+str(ROOT/'tools/aot/ld.py'),
                        'bzImage', 'vmlinux'], env=env, check=True)
        counts = json.loads((inputs/'counts.json').read_text())
    # The products land in `products`, which is `inputs/` unless a candidate stage was
    # named. An install step copies them into `inputs/` only after the candidate boots.
    replace_if_changed(work/'vmlinux', products/'aot.vmlinux')
    replace_if_changed(work/'arch/x86/boot/bzImage', products/'aot.bzImage')
    replace_if_changed(work/'.config', products/'kernel.config')
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-source', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--jobs', type=int, default=8)
    parser.add_argument('--link-only', action='store_true', help='reuse the prepared native baseline after linker-only changes')
    parser.add_argument('--function-pass', type=Path,
                        help='reuse the native build\'s pass path and avoid changing its compiler flags')
    parser.add_argument('--pahole', type=Path, help='BTF encoder from the source-image recipe')
    parser.add_argument('--native-ir', type=Path,
                        help='retain the full-LTO optimized source used for the native machine code')
    parser.add_argument('--native-only', action='store_true',
                        help='capture the native baseline without an identity AOT relink')
    parser.add_argument('--stage', type=Path,
                        help='write the image products to this candidate directory instead of '
                             'inputs/, so a candidate that fails its boot never replaces the '
                             'installed image; an install step copies it in after the boot')
    args = parser.parse_args()
    print(json.dumps(build(args.kernel_source, args.work, args.inputs, args.config,
                           jobs=args.jobs, manifest=args.manifest, link_only=args.link_only,
                           function_pass=args.function_pass, pahole=args.pahole,
                           native_ir=args.native_ir, native_only=args.native_only,
                           stage=args.stage)))


if __name__ == '__main__':
    main()
