"""Whole-image compilation and stock-KVM admission; Python only orchestrates."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
from verifier_diagnostics import classify, verifier_failure, message
import shlex
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import tempfile
from contextlib import nullcontext

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess
HERE = ROOT / 'experiments/wk-whole-kernel'
CODE = Path(__file__).resolve().parent
TOOLS = ROOT / 'tools/componentizer'
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')
DEFAULT_KERNEL_BUILD = None  # Whole-image measurements default to canonical KVM.
KERNEL_BUILD = None
NATIVE_SET = None
NATIVE_REGISTRY = None
FROZEN_STAGES = None
BPF_CPU = None
CACHE = None
NATIVE_UNITS = None
NATIVE_PREPARATION_SET = None
PRESERVE_SOURCE_BODIES = False
PREPARATION_LINKER_MAP = None
GUEST_MEMORY_MB = 4096


from tools.eval.cli import command as evaluation_command

class GuestIncomplete(RuntimeError):
    """No complete guest transport; never a function rejection."""


PLUGINS = [
    ('source-control', 'whole_kernel/source_control.cpp', 'core passes'),
    ('stack-records', 'idioms/stack_record_choices.cpp', 'core analysis passes scalaropts transformutils'),
    ('sections', 'sections/pass.cpp', 'core analysis passes mc mcparser x86'),
    ('clamp', 'idioms/user_pointer_clamp.cpp', 'core passes mc mcparser x86'),
    ('fences', 'idioms/hardware_fences.cpp', 'core passes mc mcparser x86'),
    ('kop-bindings', 'idioms/koperation_bindings.cpp', 'core analysis passes mc mcparser x86 transformutils'),
    ('assembly', 'plan/x86_ir_pass.cpp', 'core analysis passes mc mcparser x86 transformutils'),
    ('memory', 'idioms/memory_loops.cpp', 'core analysis passes transformutils'),
    ('bounds', 'idioms/coupled_bounds.cpp', 'core analysis passes'),
    ('cttz', 'whole_kernel/lower_cttz.cpp', 'core passes'),
    ('types', 'btf_type_pass.cpp', 'core analysis passes'),
    ('kernel-globals', 'native_set/kernel_global_storage_pass.cpp', 'core analysis passes'),
    ('abi', 'abi/abi_debug_pass.cpp', 'core passes'),
    ('subprograms', 'whole_kernel/subprograms.cpp', 'core analysis passes transformutils ipo'),
    ('returns', 'source_return_types.cpp', 'core passes'),
    ('induction', 'idioms/pointer_induction.cpp', 'core analysis passes'),
    ('loop-counts', 'idioms/constant_loop_counts.cpp', 'core analysis passes transformutils'),
    ('offsets', 'idioms/constant_pointer_offsets.cpp', 'core analysis passes'),
    ('scaled', 'idioms/scaled_nonzero_guards.cpp', 'core analysis passes'),
    ('rounded', 'idioms/rounded_indices.cpp', 'core analysis passes'),
    ('identities', 'idioms/pointer_identities.cpp', 'core analysis passes'),
    ('roundtrips', 'idioms/guarded_integer_roundtrips.cpp', 'core analysis passes'),
    ('tables', 'idioms/constant_table_loads.cpp', 'core analysis passes transformutils ipo'),
    ('scalar-switches', 'idioms/constant_scalar_switches.cpp', 'core passes transformutils'),
    ('wide-integers', 'idioms/wide_integer.cpp', 'core passes'),
    ('asm-files', 'plan/asm_file_batch.cpp', 'all'),
]


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''): h.update(block)
    return h.hexdigest()


def image_btf():
    return KERNEL_BUILD/'vmlinux' if KERNEL_BUILD else CANONICAL/'vmlinux.btf'


def codegen_flags():
    from runtime.link.pipeline import codegen_flags as target_flags
    return target_flags(BPF_CPU or ("v4" if KERNEL_BUILD else "v3"))


def codegen_binary(build):
    # Historical frozen compilers have only llc; new builds use its ordinary
    # LLVM target pipeline with natural scalar spill layout.
    candidate = build/'bpf-codegen'
    return candidate if candidate.is_file() else Path(shutil.which('llc-18'))


def image_binary():
    return KERNEL_BUILD/'arch/x86/boot/bzImage' if KERNEL_BUILD else CANONICAL/'image.bzImage'


def canonical_input(path):
    return Path(path).resolve().is_relative_to(CANONICAL.parent.resolve())


def capture_native_inline(run, source):
    # Canonical inputs are durable borrowed assets, including the small native
    # frame IR. Its digest is already in identity.json; do not duplicate it in
    # raw output. Noncanonical derived inputs can disappear with lane scratch.
    if not canonical_input(source):
        packed(run/'native-inline.bc.gz', Path(source).read_bytes())


def native_inline_ir(build=None):
    if not NATIVE_SET or not KERNEL_BUILD:
        return None
    frozen = build/'inputs/native-inline.bc' if build else None
    if frozen is not None and frozen.is_file():
        return frozen
    emitted = KERNEL_BUILD/'kernel/ebpfos/native_inline.o'
    if not emitted.is_file():
        return None
    if frozen is None:
        return emitted
    if canonical_input(emitted):
        frozen.parent.mkdir(parents=True, exist_ok=True)
        frozen.symlink_to(emitted.resolve())
        return frozen
    # This derived compiler input may be borrowed through a lane's build
    # symlink. Keep its actual bytes before that lane retires its scratch.
    data = emitted.read_bytes()
    frozen.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=frozen.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        temporary.replace(frozen)
    finally:
        temporary.unlink(missing_ok=True)
    return frozen


def libbpf_archive():
    override = os.environ.get('EBPFOS_LIBBPF_ARCHIVE')
    if override:
        return Path(override).resolve()
    # L1 adds pre-load field-access options. The stock prebuilt archive drops
    # them even when its callback is compiled with the matching headers.
    if KERNEL_BUILD:
        source = (KERNEL_BUILD.parent/'source/tools/lib/bpf/libbpf.a').resolve()
        image = (KERNEL_BUILD/'tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve()
        return source if source.is_file() or not image.is_file() else image
    return (CANONICAL/'libbpf-current-cc0b.a').resolve()


def configure_image(args, identity=None):
    global KERNEL_BUILD, NATIVE_SET, NATIVE_REGISTRY, NATIVE_UNITS, NATIVE_PREPARATION_SET, BPF_CPU, PRESERVE_SOURCE_BODIES, PREPARATION_LINKER_MAP
    requested_cpu = getattr(args,"bpf_cpu",None)
    recorded_cpu = identity.get("bpf_cpu","v3") if identity is not None else None
    if requested_cpu and recorded_cpu and requested_cpu != recorded_cpu:
        raise RuntimeError("resume requires the recorded BPF CPU; use fresh compilation for a different ISA")
    BPF_CPU = requested_cpu or recorded_cpu
    selected = args.kernel_build
    if selected is None:
        selected = identity.get('kernel_build') if identity is not None else DEFAULT_KERNEL_BUILD
    KERNEL_BUILD = Path(selected).resolve() if selected else None
    native_set = getattr(args, 'native_set', None)
    if native_set is None and identity is not None:
        native_set = identity.get('native_set')
    NATIVE_SET = Path(native_set).resolve() if native_set else None
    registry = getattr(args, 'native_registry', None)
    if registry is None and identity is not None:
        registry = identity.get('native_registry')
    NATIVE_REGISTRY = Path(registry).resolve() if registry else None
    def option(name):
        return getattr(args, name, None) or (identity.get(name) if identity else None)
    preparation = option('native_preparation_set')
    NATIVE_PREPARATION_SET = Path(preparation).resolve() if preparation else None
    PRESERVE_SOURCE_BODIES = bool(option('preserve_source_bodies'))
    linker_map=option('preparation_linker_map')
    PREPARATION_LINKER_MAP=Path(linker_map).resolve()if linker_map else None
    boundary = option('native_boundary_data')
    if boundary:
        from per_function_native import NativeUnits
        NATIVE_UNITS = NativeUnits(boundary, option('native_support'))
    else:
        NATIVE_UNITS = None
    if identity is not None:
        if PRESERVE_SOURCE_BODIES!=bool(identity.get('preserve_source_bodies')):
            raise RuntimeError('resume requires the recorded source-body preparation recipe')
        if PREPARATION_LINKER_MAP is not None and digest(PREPARATION_LINKER_MAP)!=identity['input'].get('linker.map'):
            raise RuntimeError('resume requires the recorded preparation linker map')
        # Numeric KOperation IDs in completed objects belong to this BTF/image.
        # Changing the image requires compilation, not replaying stale objects.
        for name, path in [('vmlinux.btf', image_btf()), ('image.bzImage', image_binary())]:
            if digest(path) != identity['input'][name]:
                raise RuntimeError('resume requires the recorded descriptor BTF and image; recompile for a different kernel')
        recorded = identity['input'].get('native-set.def')
        if (digest(NATIVE_SET) if NATIVE_SET else None) != recorded:
            raise RuntimeError('resume requires the recorded native-set list; use a fresh preparation for changed native entries')
        if (digest(NATIVE_PREPARATION_SET) if NATIVE_PREPARATION_SET else None) != identity['input'].get('native-preparation.def'):
            raise RuntimeError('resume requires the recorded global preparation boundary')
        if (digest(NATIVE_UNITS.data_path) if NATIVE_UNITS else None) != identity['input'].get('native-boundary-data'):
            raise RuntimeError('resume requires the recorded per-function native boundary')
        if NATIVE_UNITS:
            support_hash = hashlib.sha256(json.dumps(sorted(NATIVE_UNITS.support)).encode()).hexdigest()
            if support_hash != identity['input'].get('native-support'):
                raise RuntimeError('resume requires the recorded real eBPF support set')
        inline = native_inline_ir()
        if identity['input'].get('native-inline.bc') != (digest(inline) if inline else None):
            raise RuntimeError('resume requires the recorded original inline bodies; recompile after changing them')


def source_key():
    try:
        return _source_key()
    except FileNotFoundError as error:
        raise PreparationInputsMissing([Path(error.filename)]) from error


def _source_key():
    h = hashlib.sha256()
    sources = [p for p in TOOLS.rglob('*') if p.suffix in {'.c', '.cpp', '.h'}]
    # The linker also compiles this implementation outside componentizer.
    # Its build recipe already hashes both files; the watcher must see them
    # before that recipe can rebuild and invalidate affected preparations.
    sources += [ROOT/'tools/componentizer/btf'/name for name in ('btf_model.cpp', 'btf_model.h')]
    sources += [TOOLS/'scope/prepare.py', TOOLS/'scope/argument_preparation.py',
                ROOT/'runtime/link/pipeline.py']
    for p in sorted(sources):
        h.update(str(p.relative_to(ROOT)).encode()); h.update(p.read_bytes())
    for p in sorted(CODE.glob('*.py')): h.update(p.read_bytes())
    if NATIVE_SET:
        h.update(digest(NATIVE_SET).encode())
        if NATIVE_PREPARATION_SET:
            h.update(digest(NATIVE_PREPARATION_SET).encode())
        if NATIVE_UNITS:
            h.update(digest(NATIVE_UNITS.data_path).encode())
            h.update(json.dumps(sorted(NATIVE_UNITS.support)).encode())
            h.update((HERE.parent/'wk-busybox-open/scoped.py').read_bytes())
        inline = native_inline_ir()
        if inline:
            h.update(digest(inline).encode())
    # Assembly input preparation is outside this directory. Its retained
    # source objects restore relocation/constant metadata lost by stripped
    # extents; changed preparation must reach the next image snapshot.
    for p in [ROOT/'experiments/p-asm-files'/name for name in ('prepare-batch.py','rebind-objects.cpp','image_input.py')]:
        h.update(p.read_bytes())
    catalog = ROOT/'experiments/p-asm-files/canonical-catalog.csv'
    if catalog.is_file(): h.update(catalog.read_bytes())
    assembly_objects=CANONICAL/'assembly-source-objects.tar.gz'
    if assembly_objects.exists():h.update(digest(assembly_objects).encode())
    for p in [image_btf(), image_binary(), libbpf_archive(), *[CANONICAL/name for name in
            ['linked-ir.bc','vmlinux.btf','linker.map','p-source-table.tsv','feature-bits.tsv']]]:
        h.update(digest(p).encode())
    return h.hexdigest()


def packed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, 'wb', compresslevel=6) as stream: stream.write(data)


def packed_compiler_output(path, data, share=False):
    """Reuse the cache's validated compression of this actual compiled output."""
    if CACHE is None:
        return packed(path, data)
    from cache import InvalidBlob
    identity = CACHE.blob(data)
    def preserve_raw():
        CACHE.atomic(path, lambda temporary: temporary.write_bytes(gzip.compress(data, compresslevel=6)))
    if not CACHE.path('blobs', identity, '.gz').is_file():
        return preserve_raw()
    try:
        body = CACHE.read_packed_blob(identity)
    except (InvalidBlob, FileNotFoundError):
        # The producer's real bytes are available here. Preserve damaged
        # cache evidence and repair it; never substitute an older output.
        try:
            body = CACHE.read_packed_blob(CACHE.blob(data))
        except (InvalidBlob, FileNotFoundError):
            return preserve_raw()
    if share:
        # These files become later compilation and guest inputs. Node-cache
        # eviction must not remove them; replace any old symlink atomically.
        CACHE.atomic(path, lambda temporary: temporary.write_bytes(body))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)


def packed_rows(path, rows):
    """Publish large per-function rows without retaining the encoded table."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, 'wb', compresslevel=6) as stream:
        for row in rows:
            stream.write((json.dumps(row, sort_keys=True)+'\n').encode())


def invoke(argv, log, env=None, timeout=180, input_bytes=None):
    argv = list(map(str, argv))
    try:
        p = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env=env, timeout=timeout, input=input_bytes)
        output, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as e:
        output, rc = (e.stdout or b'') + b'\nBATCH_TIMEOUT\n', 124
    packed(log, (json.dumps({'argv': argv, 'rc': rc}) + '\n').encode() + output)
    return rc, output.decode(errors='replace')


def cached_command(kind, argv, log, inputs, outputs, env=None, timeout=180, input_bytes=None, dependencies=(), defer_outputs=False):
    from runtime.link.pipeline import BackendFailure, command_result, stage
    with stage(Path(log).parent, Path(log).stem):
        rc, text = _cached_command(kind, argv, log, inputs, outputs, env, timeout,
                                   input_bytes, dependencies, defer_outputs)
        if kind.startswith(('lower/', 'link/')):
            try:
                command_result(rc, argv, backend=kind.endswith('/codegen'))
            except BackendFailure:
                return rc, text
        return rc, text



def _cached_command(kind, argv, log, inputs, outputs, env=None, timeout=180, input_bytes=None, dependencies=(), defer_outputs=False):
    """Hash actual pass inputs/binaries, not a whole compiler-source revision."""
    if CACHE is None: return invoke(argv, log, env, timeout, input_bytes)
    from cache import content, key
    argv = list(map(str, argv))
    names = {str(path):'$INPUT:'+label for label,path in inputs.items()}
    names.update({str(path):'$OUTPUT:'+label for label,path in outputs.items()})
    def normalized(arg):
        if arg in names: return names[arg]
        if arg.startswith('-load-pass-plugin='): return '-load-pass-plugin='+Path(arg.split('=',1)[1]).name
        return arg
    binaries = [Path(shutil.which(argv[0]) or argv[0]), *map(Path, dependencies)]
    binaries += [Path(arg.split('=',1)[1]) for arg in argv if arg.startswith('-load-pass-plugin=')]
    settings = {}
    for name,value in (env or {}).items():
        if name.startswith(('EBPFOS_', 'P_X86_')):
            settings[name] = normalized(value)
            if value not in names and Path(value).is_file(): settings[name] = CACHE.file(value)
    recipe = dict(kind=kind, argv=[normalized(arg) for arg in argv],
                  inputs={label:CACHE.file(path) for label,path in inputs.items()},
                  binaries={str(p) if p not in dependencies else p.name:CACHE.file(p) for p in binaries},
                  context=({name:value for name, value in CACHE.context.items()
                            if name not in ('image', 'libbpf')}
                           if kind.startswith('lower/') or kind in {'link/source', 'link/driver', 'link/codegen'}
                           else CACHE.context), environment=settings,
                  stdin=content(input_bytes) if input_bytes is not None else None)
    recipe['argv'][0] = Path(argv[0]).name
    # Build paths differ between runs; binaries are identified by content.
    recipe['binaries'] = [(p.name,CACHE.file(p)) for p in binaries]
    expected = {str(p):CACHE.file(p) for p in [*inputs.values(), *binaries]}
    def unchanged():
        return all(CACHE.file(path)==identity for path,identity in expected.items())
    def materialized_invoke(*args):
        for path in inputs.values(): CACHE.materialize(path)
        return invoke(*args)
    legacy = dict(recipe, context=CACHE.context)
    if (legacy != recipe and CACHE.read(key(recipe)) is None
            and CACHE.read(key(legacy)) is not None):
        result = CACHE.command(legacy, argv, log, outputs, materialized_invoke, env, timeout,
                               input_bytes, unchanged, defer_outputs=defer_outputs)
        # command validated/restored the old receipt (or repaired a bad blob).
        # Publish its alias only for this exact current consumed-input recipe.
        saved = CACHE.read(key(legacy))
        if saved is not None and unchanged(): CACHE.put(key(recipe), *saved)
        return result
    return CACHE.command(recipe, argv, log, outputs, materialized_invoke, env, timeout,
                         input_bytes, unchanged, defer_outputs=defer_outputs)


def undefined_symbols(object_bytes, object_path, log):
    """Reuse the real ELF symbol query before materializing a warm leaf."""
    from cache import content, key
    tool = Path(shutil.which('llvm-nm-18'))
    recipe = dict(kind='leaf-undefined-symbols', object=content(object_bytes),
                  tool=CACHE.file(tool) if CACHE is not None else digest(tool),
                  # llvm-nm consumes the ELF and its shared LLVM library;
                  # guest image/BTF context belongs to the later load key.
                  context={name:CACHE.context[name] for name in ('llvm',)
                           if name in CACHE.context} if CACHE is not None else {},
                  flags=['--undefined-only'])
    identity = key(recipe)
    if CACHE is not None:
        saved = CACHE.read(identity)
        if saved is not None:
            _, payload = saved
            Path(log).parent.mkdir(parents=True, exist_ok=True)
            Path(log).write_bytes(payload['log.gz'])
            CACHE.count('leaf_symbols', True)
            return payload['stdout'].decode()
        CACHE.count('leaf_symbols', False)
    object_path = Path(object_path)
    object_path.parent.mkdir(parents=True, exist_ok=True)
    object_path.write_bytes(object_bytes)
    argv = [str(tool), '--undefined-only', str(object_path)]
    measured = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    packed(log, (json.dumps(dict(argv=argv, rc=measured.returncode))+'\n').encode()
           +measured.stdout+measured.stderr)
    if measured.returncode:
        raise subprocess.CalledProcessError(measured.returncode, argv,
                                            measured.stdout, measured.stderr)
    if CACHE is not None and CACHE.file(tool) == recipe['tool']:
        CACHE.put(identity, dict(kind='leaf-undefined-symbols', recipe=recipe),
                  {'stdout': measured.stdout, 'log.gz': Path(log).read_bytes()})
    # Stderr remains evidence, rather than becoming an apparent undefined
    # symbol and changing the existing stdout-only leaf-routing decision.
    return measured.stdout.decode()


def flags(libs):
    return shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
        '--system-libs', '--libs', *libs.split()], text=True))


def build_all(build, run, jobs):
    library = libbpf_archive()
    includes = ['-I', ROOT/'kernel/tools/lib', '-I', ROOT/'kernel/tools/include']
    def build_one(name, source, libs, plugin=False, static=False):
        argv = ['clang++-18', '-O2', *(flags(libs) if libs else []), '-std=c++17', *includes]
        if name == 'bpf-codegen':
            # Keep the upstream LLVM target and its native ABI in the ordinary
            # compiler build. The installed SDK supplies the remaining LLVM.
            backend = TOOLS/'whole_kernel/llvm_bpf'
            command = [sys.executable, ROOT/'tools/compiler.py', 'whole-kernel',
                'build-native-backend', build/name, 'auto', build/'llvm-bpf', str(min(jobs,4))]
            dep_argv = [*argv, '-MM', '-MT', 'output', source]
            raw = subprocess.check_output(list(map(str,dep_argv)), text=True,stderr=subprocess.DEVNULL)
            dependencies = list(map(Path,shlex.split(raw.replace('\\\n',' ').split(':',1)[1])))
            dependencies += list(backend.glob('*')) + [ROOT/'tools/compiler.py',
                TOOLS/'whole_kernel/build-native-backend.sh']
            dependencies = [path for path in dependencies if path.is_file()]
            rc, text = cached_command('build/'+name, command, run/'build'/f'{name}.gz',
                {str(path):path for path in dependencies}, {'binary':build/name}, timeout=1200)
            if rc: raise RuntimeError(f'build {name}: {text[-2000:]}')
            return
        extra = []
        if name == 'loader':
            for unit in ('field_authority', 'field_authority_load'):
                csource = TOOLS/'idioms'/f'{unit}.c'
                cobject = build/f'{unit}.o'
                cc = ['clang-18', '-O2', '-std=c11', *includes,
                      '-I', ROOT/'kernel/tools/include/uapi', '-c', csource, '-o', cobject]
                raw = subprocess.check_output(list(map(str,[*cc[:-2], '-MM', '-MT', 'output'])),
                    text=True, stderr=subprocess.DEVNULL)
                cdeps = list(map(Path,shlex.split(raw.replace('\\\n',' ').split(':',1)[1])))
                inputs = {str(path):path for path in cdeps}
                rc, text = cached_command('build/'+unit, cc, run/'build'/f'{unit}.gz',
                    inputs, {'object':cobject}, timeout=600, dependencies=[library])
                if rc: raise RuntimeError(f'build {unit}: {text[-2000:]}')
                extra.append(cobject)
            argv += ['-I', ROOT/'kernel/tools/include/uapi']
        if plugin: argv += ['-shared', '-fPIC', '-Wl,-z,defs']
        if name == 'asm-files.so': argv += ['-DEBPFOS_ASM_BATCH_PLUGIN']
        if static: argv += ['-static']
        argv += [source]
        argv += ['-l:libbpf.so.1'] if plugin else [library]
        argv += ['-lzstd', '-lz'] if name == 'result-codec' else ['-lelf', '-lz', '-lzstd']
        argv += [*extra, '-o', build/name]
        dependencies = []
        if CACHE is not None:
            dep_argv = [*argv[:-2], '-MM', '-MT', 'output']
            raw = subprocess.check_output(list(map(str,dep_argv)), text=True,stderr=subprocess.DEVNULL)
            dependencies = list(map(Path,shlex.split(raw.replace('\\\n',' ').split(':',1)[1])))
        rc, text = cached_command('build/'+name, argv, run/'build'/f'{name}.gz',
            {str(p):p for p in dependencies}, {'binary':build/name}, timeout=600,
            dependencies=[library, *extra])
        if rc: raise RuntimeError(f'build {name}: {text[-2000:]}')
    tasks = [(n+'.so', TOOLS/s, libs, True, False) for n, s, libs in PLUGINS]
    tasks += [
        ('bpf-codegen', TOOLS/'whole_kernel/bpf_codegen.cpp', 'all', False, False),
        ('units', TOOLS/'whole_kernel/batch_units.cpp', 'core irreader bitwriter transformutils ipo mc mcparser x86', False, False),
        ('driver', TOOLS/'whole_kernel/batch_driver.cpp', 'core irreader bitwriter', False, False),
        ('source-reader', TOOLS/'whole_kernel/source_ownership.cpp', 'core irreader bitreader support', False, False),
        ('loader', TOOLS/'whole_kernel/batch_load.cpp', '', False, True),
        ('field-tool', TOOLS/'idioms/field_write_table.cpp', 'core irreader analysis', False, False),
        ('scope-callx', TOOLS/'scope/callx.cpp', 'core irreader bitwriter', False, False),
        ('scope-arguments', TOOLS/'scope/arguments.cpp', 'core irreader bitwriter analysis', False, False),
        ('result-codec', TOOLS/'whole_kernel/result_codec.cpp', '', False, True),
        ('compiled-calls', TOOLS/'whole_kernel/compiled_calls.cpp', '', False, False),
        ('linker', TOOLS/'component_link/link.cpp', 'core irreader bitwriter transformutils ipo linker passes', False, False),
    ]
    # The existing linker includes the ownership BTF implementation separately.
    tasks = [t for t in tasks if t[0] != 'linker']
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(build_one, *t) for t in tasks]
        for f in as_completed(futures): f.result()
    argv = ['clang++-18', '-O2', *flags('core irreader bitwriter transformutils ipo linker passes'),
        '-std=c++17', *includes, TOOLS/'component_link/link.cpp', ROOT/'tools/componentizer/btf/btf_model.cpp',
        library, '-lelf', '-lz', '-lzstd', '-o', build/'linker']
    dependencies = []
    if CACHE is not None:
        sources = [TOOLS/'component_link/link.cpp',ROOT/'tools/componentizer/btf/btf_model.cpp']
        for source in sources:
            dep_argv = [arg for arg in argv[:-2] if arg not in sources] + [source,'-MM','-MT','output']
            raw = subprocess.check_output(list(map(str,dep_argv)),text=True,stderr=subprocess.DEVNULL)
            dependencies += list(map(Path,shlex.split(raw.replace('\\\n',' ').split(':',1)[1])))
    rc, text = cached_command('build/linker', argv, run/'build/linker.gz',
        {str(p):p for p in dependencies}, {'binary':build/'linker'}, timeout=600,dependencies=[library])
    if rc: raise RuntimeError(text[-2000:])


def prepare_scope_source(args, build, run, source):
    """Apply C at the measured image stage, before per-function lowering."""
    if 'C' not in getattr(args, 'verifier_scope', []):
        return source
    from componentizer.scope.prepare import prepare_c
    def command(label, argv):
        rc, output = invoke(argv, run/'scope'/(label+'.gz'), timeout=1800)
        if rc:
            raise RuntimeError('verifier scope C: '+output[-2000:])
    if not (build/'scope-callx').is_file():
        command('build-scope-callx', ['python3', str(ROOT / 'tools/compiler.py'), 'scope',
                                    'build-callx', build/'scope-callx'])
    packed(run/'compiler/scope-callx.gz', (build/'scope-callx').read_bytes())
    packed(run/'scope/compiler.json.gz', json.dumps(dict(
        tool='scope-callx', sha256=digest(build/'scope-callx'))).encode())
    result = prepare_c(source, build/'scope-callx', build/'scope', command)
    report = result['report']
    packed(run/'scope'/(report.name+'.gz'), report.read_bytes())
    return result['source']


def prepare_scope_arguments(args, build, run, source):
    """Apply requested argument rules in their measured gain order."""
    from componentizer.scope.argument_preparation import prepare_arguments
    def command(label, argv):
        rc, output = invoke(argv, run/'scope'/(label+'.gz'), timeout=1800)
        if rc: raise RuntimeError('verifier scope arguments: '+output[-2000:])
        return output
    for option in ('A', 'B'):
        if option not in getattr(args, 'verifier_scope', []): continue
        if not (build/'scope-arguments').is_file():
            command('build-scope-arguments', ['python3', str(ROOT / 'tools/compiler.py'), 'scope', 'build', build/'scope-arguments'])
        packed(run/'compiler/scope-arguments.gz', (build/'scope-arguments').read_bytes())
        packed(run/'scope/arguments-compiler.json.gz', json.dumps(dict(
            tool='scope-arguments', sha256=digest(build/'scope-arguments'))).encode())
        result = prepare_arguments(option, source, image_btf(), build/'scope-arguments',
                                   build/'scope', command)
        packed(run/'scope'/(result['report'].name+'.gz'), result['report'].read_bytes())
        source = result['source']
    return source


def environment():
    # Native imports are explicitly selected for one registered L1 image.
    # An inherited variable must not alter a stock or historical preparation.
    env = {name:value for name,value in os.environ.items()
           if name not in ('EBPFOS_NATIVE_SET', 'EBPFOS_NATIVE_INLINE_IR', 'EBPFOS_NATIVE_REGISTRY')}
    env = dict(env, EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
                EBPFOS_TYPE_BTF=str(image_btf()),
                EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),
                P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
    if NATIVE_SET:
        env['EBPFOS_NATIVE_SET'] = str(NATIVE_SET)
        if NATIVE_REGISTRY:
            env['EBPFOS_NATIVE_REGISTRY'] = str(NATIVE_REGISTRY)
    return NATIVE_UNITS.environment(env) if NATIVE_UNITS else env


def preparation_linker_map(snapshot):
    # Frozen compilers retain their original preparation interface. Earlier
    # unit readers have no linker-map option; current snapshots record this
    # actual input and can repeat the same preparation for an image comparison.
    if PREPARATION_LINKER_MAP is not None:return PREPARATION_LINKER_MAP
    if snapshot:
        with gzip.open(snapshot/'identity.json.gz', 'rt') as stream:
            if 'linker.map' not in json.load(stream)['input']:
                return None
    return CANONICAL/'linker.map'


def inventory_table(build, source, directory, log, kind):
    """Reuse the reader's exact table; output directories do not affect its IR."""
    reader = build/'units'
    argv = [reader, '--input', source, '--out', directory, '--inventory']
    if CACHE is None:
        result = invoke(argv, log)
    else:
        recipe = dict(kind=kind, input=CACHE.file(source), reader=CACHE.file(reader),
                      options=['--inventory'], context=CACHE.context)
        result = CACHE.command(recipe, argv, log,
            {'inventory':directory/'functions-0.tsv'}, invoke,
            validate=lambda: CACHE.file(source)==recipe['input'] and
                             CACHE.file(reader)==recipe['reader'])
    return result


def assembly_passes():
    return 'ebpfos-image-nonnull-source,ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify'


def prepare_native_set(build, run, source, *, catalog=False):
    if not NATIVE_SET:
        return source
    declaration = build/'inputs/native-preparation.def' if NATIVE_PREPARATION_SET else build/'inputs/native-set.def'
    output = build/'native.bc'
    env = dict(environment(), EBPFOS_NATIVE_SET=str(declaration))
    inputs = {'unit':source, 'btf':image_btf(), 'native-set':declaration}
    inline = native_inline_ir(build)
    if inline:
        env['EBPFOS_NATIVE_INLINE_IR'] = str(inline)
        inputs['native-inline'] = inline
    rc, text = cached_command('image/native-set',
        ['opt-18', '-load-pass-plugin='+str(build/'types.so'),
         '-passes=ebpfos-closed-image-nonnull,'+
         ('ebpfos-native-preparation' if catalog else 'ebpfos-native-set')+',verify', source, '-o', output],
        run/'native-set.gz', inputs,
        {'unit':output}, env, timeout=1800)
    if rc: raise RuntimeError('whole-image native imports: '+text[-2000:])
    return output


def reuse_prepared_snapshot(snapshot, compare_stock=None):
    # Native imports need the ordinary fresh assembly/binding preparation.
    # A retained compiler can still compile them; only its prepared source
    # snapshot is unsuitable. Use the existing fresh path instead of refusing.
    return bool(snapshot and not compare_stock and not NATIVE_SET)


def prepare_native_boundaries(build, run, *, source=None, catalog=False, preserve_source_bodies=False):
    source = source if source is not None else build/'assembly.bc'
    prepared = build/'native-boundary.bc'
    env = dict(environment(), EBPFOS_SOURCE_ELF=str(CANONICAL/'vmlinux'))
    inputs = {'unit': source, 'source_elf': CANONICAL/'vmlinux'}
    plugins = ['-load-pass-plugin='+str(build/'loop-counts.so')]
    passes = 'ebpfos-finite-loop-calls,verify'
    if preserve_source_bodies:
        # Keep the source callee boundary intact until each independent root
        # selects its checked imports. Native checking remains unchanged.
        env['EBPFOS_PRESERVE_SOURCE_CALLS'] = '1'
        passes = 'verify'
    if NATIVE_SET:
        # Lifting can expose another source alias. Retain the same checked
        # native boundary before the static pass considers its trampoline.
        declaration = build/'inputs/native-preparation.def' if NATIVE_PREPARATION_SET else build/'inputs/native-set.def'
        env['EBPFOS_NATIVE_SET'] = str(declaration)
        inputs.update(btf=image_btf(), native_set=declaration)
        inline = native_inline_ir(build)
        if inline:
            env['EBPFOS_NATIVE_INLINE_IR'] = str(inline)
            inputs['native-inline'] = inline
        plugins.insert(0, '-load-pass-plugin='+str(build/'types.so'))
        # A complete module catalog deliberately retains source signatures
        # that still need an ABI adapter. Do not turn those unrelated bodies
        # into a global refusal after assembly; strict imports run per unit.
        native_pass = 'ebpfos-native-preparation-reconcile' if catalog else 'ebpfos-native-set'
        passes = native_pass+','+passes.removesuffix(',verify')+','+native_pass+',verify'
    rc, text = cached_command('image/bindings',
        ['opt-18', *plugins, '-passes='+passes,
         source, '-o', prepared],
        run/'bindings.gz', inputs, {'unit': prepared},
        env, timeout=1800)
    if rc: raise RuntimeError('whole-image bindings: '+text[-2000:])
    return prepared


def stages(build, source, work):
    if FROZEN_STAGES is not None: return FROZEN_STAGES
    from runtime.link.pipeline import optimizer_stages
    early = ['loop-counts', 'sections', 'clamp', 'fences']
    object_types = 'ebpfos-btf-object-types' if KERNEL_BUILD else 'ebpfos-btf-types'
    # Diagnose retained undefined control before any transformation can erase
    # it. As a real pipeline stage its binary/pass also invalidates cached
    # lowering prefixes and verdicts made without this source check.
    return [('source-control', ['source-control'], 'ebpfos-source-control,verify')] + ([('native-boundary', ['types'], 'ebpfos-native-set,verify')] if NATIVE_SET or NATIVE_UNITS else []) + [
        ('idioms', early, 'ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify'),
        ('assembly', ['kop-bindings', 'assembly'], 'ebpfos-koperation-bindings,p-x86-lower,verify'),
        *optimizer_stages(),
        ('types', ['types', 'abi', 'subprograms', 'fences', 'wide-integers'], 'ebpfos-bpf-fences,ebpfos-wide-integers,'+object_types+',ebpfos-abi-debug,ebpfos-component-subprograms,'+'verify'),
        ('assembly-requirements', ['assembly'], 'p-x86-require-lowered,verify'),
    ] + ([
        # Source function addresses can initially occur in live Linux object
        # initializers. Kernel-storage lowering later redirects those users
        # to the original allocation and retires the source witness. Retry
        # the ordinary image/ABI/contract checks after that obligation clears;
        # a still-live initializer remains refused by the same importer.
        # Source inline-frame reconstruction belongs to the earlier x86 pass.
        ('native-reconcile', ['types'], 'ebpfos-native-reconcile,verify'),
    ] if NATIVE_SET or NATIVE_UNITS else [])


def lower(build, source, work, logdir, planned=None, stage_complete=None):
    if planned is None: planned = stages(build, source, work)
    intermediates = [work/(name+'.bc') for name, _, _ in planned]
    try:
        scope = NATIVE_UNITS.unit(sys.modules[__name__], build, work, int(logdir.name)) if NATIVE_UNITS else nullcontext()
        with scope:
            native_graph = NATIVE_UNITS.capture_graph(sys.modules[__name__], build, work, logdir) if NATIVE_UNITS else None
            def completed(stage, output):
                if native_graph: native_graph(stage, output)
                if stage_complete: stage_complete(stage, output)
            result = lower_stages(build, source, work, logdir, planned, completed)
        if CACHE is not None and result[2] is not None:
            # These are consumed by the existing compilation/preparation
            # callers. Earlier cache hits need only their validated hashes.
            CACHE.materialize(work/'types.bc')
            CACHE.materialize(final_lowered_unit(work, planned))
            CACHE.materialize(result[2])
        return result
    finally:
        if CACHE is not None:
            CACHE.discard_deferred([source, *intermediates, work/'program.o'])


def final_lowered_unit(work, planned):
    """Retain the IR actually passed to codegen, including late checked edges."""
    return work/(planned[-1][0]+'.bc')


def emit_unit(kind, build, source, output, log, *, defer_outputs=False):
    from runtime.link.pipeline import BackendFailure, emit
    def execute(command):
        return cached_command(kind, command, log, {'unit':source}, {'object':output},
                              defer_outputs=defer_outputs)
    try:
        return emit(Path(log).parent, source, output, codegen=codegen_binary(build),
                    flags=codegen_flags(), execute=execute)
    except BackendFailure as error:
        return error.returncode, error.output



def lower_stages(build, source, work, logdir, planned, stage_complete=None):
    current = source
    for stage, plugins, passes in planned:
        output = work/(stage+'.bc')
        rc, text = cached_command('lower/'+stage,
            ['opt-18', *['-load-pass-plugin='+str(build/(p+'.so')) for p in plugins],
            '-passes='+passes, current, '-o', output], logdir/(stage+'.gz'),
            {'unit':current}, {'unit':output}, lowering_environment(build, passes), defer_outputs=True)
        if rc: return stage, text, None
        if stage_complete is not None: stage_complete(stage, output)
        current = output
    output = work/'program.o'
    rc, text = emit_unit('lower/codegen', build, current, output,
                         logdir/'codegen.gz', defer_outputs=True)
    return ('codegen', text, None) if rc else ('compiled', '', output)


def lowering_environment(build, passes):
    """Give source-frame import passes their real retained inline bodies."""
    env = environment()
    if 'ebpfos-native-set' in passes.split(',') and 'EBPFOS_NATIVE_INLINE_IR' not in env:
        inline = native_inline_ir(build)
        if inline is not None:
            env['EBPFOS_NATIVE_INLINE_IR'] = str(inline)
    return env


def instruction_count(obj, function):
    symbols = subprocess.check_output(['llvm-readelf-18', '--symbols', '--wide', obj], text=True)
    for line in symbols.splitlines():
        fields = line.split()
        if len(fields) >= 8 and fields[3] == 'FUNC' and fields[-1] == function:
            return int(fields[2]) // 8
    return None


def compile_all(build, run, prepared, inventory, jobs, limit, completed=None):
    rows = dict(completed or {}); lock = threading.Lock()
    from native_dependencies import native_rows
    for index, row in native_rows(inventory).items():
        rows.setdefault(index, row)
        packed(run/'rows'/f'{index}.json.gz', json.dumps(rows[index]).encode())
    cached = frozenset(rows)
    from scratch import unit_directory
    work = unit_directory(build, CACHE.root if CACHE is not None else None)
    names = {int(r['id']): r['function'] for r in inventory}
    if NATIVE_UNITS:
        NATIVE_UNITS.names = names
    extraction_key = None; source_units = {}
    outcomes = None
    if CACHE is not None:
        from cache import key
        import importlib
        import compile_results
        outcomes = importlib.reload(compile_results).CompileResults(sys.modules[__name__], build)
        extraction_key = key(dict(kind='extraction', input=CACHE.file(prepared),
            reader=CACHE.file(build/'units'), inventory=inventory, limit=limit, context=CACHE.context))
        prior = CACHE.read(extraction_key)
        if prior: source_units = prior[0]['units']
    def compile_one(index, extracted_bytes=None):
        folder = work/str(index)
        source = work/f'{index}.bc'
        created_folder = False
        created_source = extracted_bytes is None
        logdir = run/'compile'/str(index)
        try:
            input_hash = None
            if CACHE is not None:
                input_hash = CACHE.blob(source.read_bytes() if extracted_bytes is None else extracted_bytes)
                with lock: source_units[str(index)] = input_hash
            row = outcomes.restore(input_hash,index,names[index],run) if outcomes is not None else None
            if row is None:
                folder.mkdir(exist_ok=True); created_folder = True
                resumed = outcomes.resume(input_hash, folder, logdir) if outcomes is not None else None
                if resumed is None and extracted_bytes is not None:
                    source.write_bytes(extracted_bytes); created_source = True
                if outcomes is not None and outcomes.checkpoint is not None:
                    actual_source, planned = resumed if resumed is not None else (source, outcomes.stages)
                    stage, text, obj = lower(build, actual_source, folder, logdir, planned,
                                            outcomes.capture_prefix(input_hash, logdir))
                else:
                    stage, text, obj = lower(build, source, folder, logdir)
                row = dict(id=index, function=names[index], compiled=bool(obj), compiler_stage=stage,
                           compiler_message=message(text), instructions=None, admitted=False, verification='pending',
                           shared_state_external=True)
                native_graph = logdir/'native-source-graph.json.gz'
                if NATIVE_UNITS and native_graph.exists():
                    row['native_source_graph'] = json.loads(gzip.decompress(native_graph.read_bytes()))
                if input_hash: row['input_ir_hash'] = input_hash
                object_bytes = unit_bytes = None
                if obj:
                    row['instructions'] = instruction_count(obj, names[index])
                    object_bytes = obj.read_bytes()
                    unit_bytes = final_lowered_unit(folder, stages(build, None, None)).read_bytes()
                    packed_compiler_output(run/'objects'/f'{index}.o.gz', object_bytes, share=True)
                    packed_compiler_output(run/'units'/f'{index}.bc.gz', unit_bytes, share=True)
                if outcomes is not None:
                    logs = {path.name:path.read_bytes() for path in logdir.glob('*.gz')}
                    outcomes.save(row,object_bytes,unit_bytes,logs)
            with lock:
                rows[index] = row
                if len(rows) % 100 == 0: print(f'compiled attempts {len(rows)}/{len(inventory)}; emitted {sum(r["compiled"] for r in rows.values())}', flush=True)
            packed(run/'rows'/f'{index}.json.gz', json.dumps(row).encode())
        finally:
            if created_source: source.unlink(missing_ok=True)
            if created_folder: shutil.rmtree(folder)
    # Readers write disjoint unit IDs. The pipe provides extraction back
    # pressure; no shared output requires serialization between readers.
    shards = jobs
    # --count bounds the global inventory range, before shard filtering.
    # Allow up to 128 roots per reader with >=4 shards, capped at 2048
    # inventory entries; retain the existing range for fewer workers.
    reader_window = min(2048, max(512, 128 * shards))
    semaphore = threading.Semaphore(jobs * 2)
    failed = []
    readers = set()

    def stop_readers():
        # These are this compilation's extractors, never another run's jobs.
        for reader in readers:
            if reader.poll() is None:
                reader.terminate()

    def completed(future):
        try:
            with lock:
                if not future.cancelled() and future.exception() is not None and not failed:
                    failed.append(future)
                    stop_readers()
        finally:
            semaphore.release()

    def submit(index, source_hash=None):
        semaphore.acquire()
        with lock:
            if failed:
                semaphore.release()
                failed[0].result()
        try:
            data = CACHE.read_blob(source_hash) if source_hash is not None else None
            future = compilers.submit(compile_one, index, data)
        except BaseException:
            semaphore.release()
            raise
        future.add_done_callback(completed)
        with lock:
            futures.append(future)

    with ThreadPoolExecutor(max_workers=jobs) as compilers:
        futures = []
        if extraction_key and prior:
            CACHE.count('extraction',True)
            for index in names:
                if index in cached: continue
                # Validate the saved extracted input in memory. A terminal
                # hit needs neither an IR file nor a working directory; only
                # a miss materializes the actual input for compiler tools.
                submit(index, source_units[str(index)])
            for f in as_completed(futures): f.result()
            CACHE.snapshot()
            if NATIVE_UNITS: NATIVE_UNITS.update_graph(sys.modules[__name__], run, inventory, rows)
            return rows
        def shard(index):
            # LLVMContext keeps uniqued cloned debug metadata until destroyed.
            # Fresh readers bound that growth; reparsing costs seconds rather
            # than letting one full-image reader consume all shared memory.
            from tools.eval.whole_image.function_selection import extraction_ranges
            for start,count,selected in extraction_ranges(inventory,reader_window):
                if not selected and all(unit_id in cached for unit_id in range(start,start+count)
                                        if unit_id in names):
                    continue
                argv = [build/'units', '--input', prepared, '--out', work, '--shard', str(index),
                    '--shards', str(shards)]
                if selected:argv += ['--select',selected]
                else:
                    argv += ['--start',str(start),'--count',str(count)]
                    if limit: argv += ['--limit', str(limit)]
                logpath = work/f'extract-{index}-{start}.log'
                with logpath.open('wb') as log:
                    p = subprocess.Popen(list(map(str, argv)), stdout=subprocess.PIPE, stderr=log, text=True)
                    with lock:
                        readers.add(p)
                        if failed:
                            stop_readers()
                    try:
                        for line in p.stdout:
                            unit_id = int(line.strip())
                            if unit_id in cached:
                                (work/f'{unit_id}.bc').unlink(missing_ok=True)
                                continue
                            submit(unit_id)
                        rc = p.wait()
                    finally:
                        with lock:
                            readers.discard(p)
                        if p.poll() is None:
                            p.terminate()
                        p.stdout.close()
                        p.wait()
                        log.flush()
                        packed(run/'extraction'/f'{index}-{start}.gz', logpath.read_bytes())
                        logpath.unlink()
                with lock:
                    if failed:
                        failed[0].result()
                if rc: raise RuntimeError(f'extractor shard {index} range {start} exited {rc}')
        with ThreadPoolExecutor(max_workers=shards) as extractors:
            for f in as_completed([extractors.submit(shard, i) for i in range(shards)]): f.result()
        for f in as_completed(futures): f.result()
    if extraction_key:
        CACHE.count('extraction',False)
        CACHE.put(extraction_key,dict(kind='extraction',units=source_units))
        CACHE.snapshot()
    if NATIVE_UNITS: NATIVE_UNITS.update_graph(sys.modules[__name__], run, inventory, rows)
    return rows


def reachable(root, graph):
    from native_dependencies import ebpf_callees
    pending = [root]; seen = set(); external = set(); indirect = False
    while pending:
        name = pending.pop()
        if name in seen: continue
        if name not in graph: external.add(name); continue
        seen.add(name); row = graph[name]; indirect |= bool(int(row['indirect']))
        pending.extend(ebpf_callees(row))
    return seen, external, indirect


def assemble_all(build, run, prepared, inventory, rows, jobs, indices=None, retry_resources=True,
                 standalone_units=False):
    graph = {r['function']: r for r in inventory}; ids = {r['function']: int(r['id']) for r in inventory}
    from reachability import Reachability
    # The watcher keeps imported modules across compiler/image boundaries.
    import importlib
    Reachability = importlib.reload(importlib.import_module('reachability')).Reachability
    reach = Reachability(graph)
    out = build/'loads'; out.mkdir(exist_ok=True)
    outcomes = None
    if CACHE is not None:
        # The sole watcher reloads run at its completed replay boundary.
        # Refresh these stateless helpers too: an already imported class
        # otherwise retains its earlier API and cache exception type.
        import importlib
        import preparation_results
        importlib.reload(importlib.import_module('compile_results'))
        outcomes = importlib.reload(preparation_results).PreparationResults(sys.modules[__name__], build)
    def assemble(index):
        row = rows[index]
        if not row['compiled']:
            row['verification'] = 'native_entry' if row.get('native_entry') else 'not_compiled'; return
        members, externals, indirect = reach(row['function'])
        missing = sorted(n for n in members if not rows[ids[n]]['compiled'])
        row['blocking_callees'] = missing + sorted(externals)
        if missing or externals or indirect:
            row['closure_blocker'] = 'uncompiled_callee' if missing else 'unavailable_body' if externals else 'unresolved_indirect_call'
        if row['verification'] != 'pending': return
        folder = out/str(index)
        created_folder = False
        logs = run/'link'/str(index)
        standalone = standalone_units or bool(row.get('closure_blocker'))
        source_bytes = None
        if standalone:
            from native_dependencies import available_compiled_members
            available = available_compiled_members(row['function'], graph, rows)
            if available:
                object_bytes = gzip.decompress((run/'objects'/f'{index}.o.gz').read_bytes())
                unresolved = undefined_symbols(object_bytes, folder/'unit.o', logs/'symbols.gz')
                created_folder = folder.exists()
                symbols = {line.split()[-1] for line in unresolved.splitlines() if line.split()}
                if symbols & (available - {row['function']}):
                    required = {row['function']: symbols}
                    def actual_imports(name):
                        if name not in required:
                            data = gzip.decompress((run/'objects'/f'{ids[name]}.o.gz').read_bytes())
                            text = undefined_symbols(data, folder/f'compiled-{ids[name]}.o',
                                                     logs/f'compiled-symbols-{ids[name]}.gz')
                            required[name] = {line.split()[-1] for line in text.splitlines() if line.split()}
                        return required[name]
                    available = available_compiled_members(row['function'], graph, rows, actual_imports)
                else:
                    # Source edges erased from this compiler product need no
                    # provider import; retain its own emitted helpers only.
                    available = {row['function']}
                # Apply compiled-unit lowering to leaves as well as callers.
                # Preserve this caller's actual native imports and already
                # checked physical ABI. Rebuilding it from the whole image
                # would lose its per-root native boundary. The normal typed
                # linker joins the retained compiled providers instead.
                # A warm symbol query returns without materializing unit.o
                # or its directory; the linker still needs real scratch.
                folder.mkdir(exist_ok=True)
                created_folder = True
                memberfile = folder/'compiled-members'
                memberfile.write_text('\n'.join(sorted(available))+'\n')
                table = folder/'compiled-units.tsv'
                inputs = {'members':memberfile}
                lines = ['function\tunit']
                for name in sorted(available):
                    unit = folder/f'compiled-{ids[name]}.bc'
                    unit.write_bytes(gzip.decompress((run/'units'/f'{ids[name]}.bc.gz').read_bytes()))
                    inputs[name] = unit
                    lines.append(name+'\t'+unit.name)
                table.write_text('\n'.join(lines)+'\n')
                inputs['units'] = table
                linked = folder/'compiled-source.bc'
                rc, text = cached_command('link/compiled-dependencies',[
                    build/'linker','--compiled-units','--units',table,'--members',memberfile,
                    '--entry',row['function'],'--out',linked,'--graph',folder/'graph.tsv'],
                    logs/'compiled-dependencies.gz',inputs,
                    {'unit':linked,'graph':folder/'graph.tsv'})
                if rc:
                    row.update(verification='link_failure',verifier_class='component_link',
                               verifier_message=message(text))
                    shutil.rmtree(folder)
                    return
                source_bytes = linked.read_bytes()
                row['partial_compiled_members'] = sorted(available)
        if not standalone and len(members) == 1:
            # A closed leaf with no undefined ELF symbols already contains
            # every source dependency. Reuse this run's independently compiled
            # unit; no whole-image parse or repeat lowering is necessary.
            unit_object = folder/'unit.o'
            object_bytes = gzip.decompress((run/'objects'/f'{index}.o.gz').read_bytes())
            standalone = not undefined_symbols(object_bytes, unit_object, logs/'symbols.gz').strip()
            created_folder = folder.exists()
        preparation_key = None
        failure_keys = None
        if outcomes is not None:
            from cache import content
            if standalone:
                if source_bytes is None:
                    source_bytes = gzip.decompress((run/'units'/f'{index}.bc.gz').read_bytes())
                input_hash = content(source_bytes)
            else:
                input_hash = CACHE.file(prepared)
            preparation_key = outcomes.identity(input_hash, row['function'], members, standalone)
            if outcomes.restore(preparation_key, index, run):
                row.update(verification='ready', preparation_cached=True,
                           preparation_cache_key=preparation_key)
                if created_folder: shutil.rmtree(folder)
                return
            failure_keys = outcomes.failure_identities(input_hash, row['function'], members, standalone)
            if outcomes.restore_failure(failure_keys, index, run, row):
                if created_folder: shutil.rmtree(folder)
                return
        if not created_folder: folder.mkdir(exist_ok=True)
        if standalone:
            # Use the real compiled leaf, or retain ordinary unresolved symbols
            # for open graphs. Libbpf's actual link rejection is measured in
            # KVM, never relabeled as a stock-verifier rejection or replaced by
            # a generated callee.
            (folder/'source.bc').write_bytes(source_bytes if source_bytes is not None else
                gzip.decompress((run/'units'/f'{index}.bc.gz').read_bytes()))
            rc, text = 0, ''
        else:
            # Only a missed image link consumes the selected source members.
            # Direct units and terminal restores need no membership file.
            memberfile = folder/'members'
            memberfile.write_text('\n'.join(sorted(members))+'\n')
            rc, text = cached_command('link/source',
                [build/'linker', '--input', prepared, '--members', memberfile,
                '--entry', row['function'], '--out', folder/'source.bc', '--graph', folder/'graph.tsv'], logs/'source.gz',
                {'image-unit':prepared,'members':memberfile}, {'unit':folder/'source.bc','graph':folder/'graph.tsv'})
        failure_stage = 'source'
        if not rc:
            # All source members are global except helpers the existing compiler
            # keeps static. The driver only supplies test storage; never runs.
            rc, text = cached_command('link/driver',
                [build/'driver', '--input', folder/'source.bc', '--entry', row['function'],
                '--btf', CANONICAL/'vmlinux.btf', '--out', folder/'driver.bc',
                *(['--published-contracts'] if standalone else [])], logs/'driver.gz',
                {'unit':folder/'source.bc'}, {'unit':folder/'driver.bc'}, env=environment())
            failure_stage = 'driver'
        if rc:
            row.update(verification='link_failure', verifier_class='component_link', verifier_message=message(text))
        else:
            if standalone:
                obj = folder/'program.o'
                rc, text = emit_unit('link/codegen', build, folder/'driver.bc', obj,
                                     logs/'codegen.gz')
                stage = 'codegen'
                if rc: obj = None
            else: stage, text, obj = lower(build, folder/'driver.bc', folder, logs)
            if obj:
                if KERNEL_BUILD:
                    from linked_authority import emit as emit_linked_authority
                    authority_source = (folder/'driver.bc' if standalone else
                                        final_lowered_unit(folder, stages(build, None, None)))
                    emit_linked_authority(sys.modules[__name__], build, authority_source, folder, logs)
                object_bytes = obj.read_bytes()
                packed_compiler_output(run/'load-objects'/f'{index}.o.gz', object_bytes, share=True)
                row['verification'] = 'ready'
                if outcomes is not None:
                    outcomes.save(preparation_key, object_bytes,
                                  {path.name:path.read_bytes() for path in logs.glob('*.gz')})
            else:
                row.update(verification='link_failure', verifier_class='linked_'+stage, verifier_message=message(text))
                failure_stage = stage
        if outcomes is not None and row['verification'] == 'link_failure':
            outcomes.save_failure(failure_keys, failure_stage, row,
                                  {path.name:path.read_bytes() for path in logs.glob('*.gz')})
        shutil.rmtree(folder)
    selected_indices = tuple(rows if indices is None else indices)
    from tools.eval.whole_image.work_pool import results as work_results
    cleanup = lambda index: shutil.rmtree(out/str(index), ignore_errors=True)
    for count, _ in enumerate(work_results(selected_indices, assemble, cleanup, jobs), 1):
        if count % 100 == 0: print(f'load preparation {count}/{len(selected_indices)}', flush=True)
    if retry_resources:
        failed = preparation_resource_failures(run, rows)
        if failed: retry_preparations(build, run, prepared, inventory, rows, failed)
    return [i for i, r in rows.items() if r['verification'] == 'ready']


def preparation_resource_failures(run, rows):
    """Find killed or timed-out preparations; compiler diagnostics stay final."""
    failed = {}
    for index, row in rows.items():
        if row['verification'] != 'link_failure': continue
        for path in (run/'link'/str(index)).glob('*.gz'):
            # Native source graphs are dependency metadata, not command exits.
            if path.name.endswith(('.json.gz', '.tsv.gz')): continue
            with gzip.open(path, 'rt') as stream: command = json.loads(stream.readline())
            if command['rc'] in {-9, 124}:
                failed[index] = dict(stage=path.stem, rc=command['rc'])
                break
    return failed


def retry_preparations(build, run, prepared, inventory, rows, failed):
    """Retry host execution failures once, preserving the original gzip logs."""
    archive = run/'preparation-retries'/datetime.now(timezone.utc).strftime('%H%M%S%f')
    archive.mkdir(parents=True)
    for index in failed:
        shutil.move(str(run/'link'/str(index)), str(archive/str(index)))
        rows[index].update(verification='pending', verifier_class=None, verifier_message='')
    packed(archive/'failures.json.gz', json.dumps(failed).encode())
    print(f'retry {len(failed)} killed/timed-out preparations with the saved compiler', flush=True)
    assemble_all(build, run, prepared, inventory, rows, 1, indices=list(failed), retry_resources=False)


def guest(build, run, indices, number, cpus):
    folder = build/f'guest-{number}'; fs = folder/'fs'; fs.mkdir(parents=True, exist_ok=True)
    for name in ['bin', 'proc', 'dev', 'sys', 'objects', 'output']: (fs/name).mkdir(exist_ok=True)
    shutil.copyfile('/bin/busybox', fs/'bin/busybox'); (fs/'bin/busybox').chmod(0o755)
    shutil.copyfile(build/'loader', fs/'loader'); (fs/'loader').chmod(0o755)
    codec = build/'result-codec'
    # Older frozen compiler snapshots retain their gzip transport. This helper
    # runs only after the loaders, so their objects/protocol remain unchanged.
    compress = '/bin/busybox gzip -c'
    if codec.is_file():
        shutil.copyfile(codec, fs/'result-codec'); (fs/'result-codec').chmod(0o755)
        compress = '/result-codec encode'
    for index in indices:
        (fs/'objects'/f'{index}.o').write_bytes(gzip.decompress((run/'load-objects'/f'{index}.o.gz').read_bytes()))
    (fs/'ids').write_text('\n'.join(map(str, indices))+'\n')
    fields = run/'field-authority.tsv.gz'
    field_arg = ''
    if fields.is_file():
        shutil.copyfile(fields, fs/'field-authority.tsv.gz')
        field_arg = '/field-authority.tsv.gz'
    from linked_authority import table as linked_authority_table
    for index in indices:
        if (run/'link'/str(index)/'field-authority.tsv.gz').is_file():
            (fs/'objects'/f'{index}.fields.gz').write_bytes(
                gzip.compress(linked_authority_table(run, index), compresslevel=1, mtime=0))
    (fs/'one').write_text('#!/bin/busybox sh\n'
        'source="'+field_arg+'"\n'
        'if [ -f /objects/$1.fields.gz ]; then source=/objects/$1.fields.gz; fi\n'
        'fields=""\n'
        'if [ -n "$source" ]; then\n'
        '  fields=/output/$1.fields\n'
        '  if ! /bin/busybox gzip -dc "$source" > "$fields"; then\n'
        '    /bin/busybox rm -f "$fields"\n'
        '    exit 1\n'
        '  fi\n'
        'fi\n'
        '/loader /objects/$1.o /output/$1 $fields > /output/$1.libbpf 2>&1\n'
        'rc=$?\n'
        'if [ -n "$fields" ]; then /bin/busybox rm -f "$fields"; fi\n'
        'exit "$rc"\n')
    (fs/'one').chmod(0o755)
    (fs/'init').write_text(f'''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo WK_CPUS=$(/bin/busybox nproc)
/bin/busybox xargs -P {cpus} -n 1 /one < /ids
echo WK_RESULTS_BEGIN
/bin/busybox tar -cf - -C /output . | {compress} | /bin/busybox base64
echo WK_RESULTS_END
echo WK_COMPLETE
# Flush the completed transport before requesting power-off. The host reclaims
# images that only halt, and owns the guest even if the controller is killed.
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
'''); (fs/'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    cpio = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'], cwd=fs,
        input=listing, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout
    with (folder/'initramfs.gz').open('wb') as stream: stream.write(gzip.compress(cpio, compresslevel=1))
    argv = ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', str(cpus), '-m', str(GUEST_MEMORY_MB),
        '-kernel', image_binary(), '-initrd', folder/'initramfs.gz', '-append',
        'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init', '-nographic', '-no-reboot']
    serial = folder/'serial.log'
    with serial.open('wb') as stream:
        process = GuestProcess(list(map(str,argv)), timeout=1800, stdout=stream, stderr=subprocess.STDOUT)
        started=time.monotonic();deadline=started+1800
        booted=False
        try:
            while process.poll() is None and time.monotonic() < deadline:
                with serial.open('rb') as reader:
                    reader.seek(max(0, serial.stat().st_size-8192)); tail = reader.read()
                    if not booted:
                        reader.seek(0);booted=b'WK_CPUS=' in reader.read(65536)
                booted |= b'WK_CPUS=' in tail
                if b'WK_COMPLETE' in tail:
                    process.shutdown()
                    break
                # Bound transport startup, retaining raw serial for retry.
                if not booted and time.monotonic()-started>120: break
                time.sleep(.5)
        finally:
            process.shutdown(grace=0)
    rc = process.returncode; text = serial.read_text(errors='replace')
    packed(run/'kvm'/f'{number}.serial.gz', (json.dumps({'argv':list(map(str,argv)), 'rc':rc})+'\n').encode()+text.encode())
    if 'WK_COMPLETE' not in text:
        shutil.rmtree(folder); raise GuestIncomplete(f'KVM batch {number} incomplete, rc={rc}; booted={booted}')
    data = decode_results(text, codec)
    (run/'kvm'/f'{number}.tar.gz').write_bytes(data)
    results = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        contents = {m.name.removeprefix('./'): archive.extractfile(m).read() for m in archive if m.isfile()}
        results = completed_load_records(contents, indices)
        if CACHE is not None:
            from cache import verdict_key
            from verdict_protocol import VerdictProtocols
            context = (CACHE.context['image'], CACHE.context['btf'], CACHE.file(build/'loader'),
                       load_protocol(run, cpus=cpus, memory_mb=GUEST_MEMORY_MB))
            protocols = VerdictProtocols(run, context[3])
            context = (*context[:3], protocols.full)
            for index in results:
                obj = gzip.decompress((run/'load-objects'/f'{index}.o.gz').read_bytes())
                identity = verdict_key(obj,*context[:3],protocols.for_object(obj, index))
                CACHE.save_verdict(identity,{kind:contents[f'{index}.{kind}'] for kind in ('json','verifier','libbpf')},
                                   dict(run=str(run),archive=f'{number}.tar.gz',load_id=index))
    missing = sorted(set(indices)-results.keys())
    if missing:
        packed(run/'kvm'/f'{number}.missing.json.gz', json.dumps(dict(
            missing_ids=missing, reason='loader produced no complete measurement record')).encode())
    shutil.rmtree(folder)
    return results


def completed_load_records(contents, indices):
    """A killed loader can leave only its libbpf output; keep other records."""
    results = {}
    for index in indices:
        if not all(f'{index}.{kind}' in contents for kind in ['json','verifier','libbpf']): continue
        try: row = json.loads(contents[f'{index}.json'])
        except json.JSONDecodeError: continue
        row.update(verifier_log=contents[f'{index}.verifier'].decode(errors='replace'),
                   libbpf_log=contents[f'{index}.libbpf'].decode(errors='replace'))
        results[index] = row
    return results


def write_recovered_records(destination, contents, identifiers):
    """Retain only the new complete triplets; original serials stay untouched."""
    with tarfile.open(destination, 'w:gz', compresslevel=1) as archive:
        for index in sorted(identifiers):
            for kind in ('json', 'verifier', 'libbpf'):
                name = f'{index}.{kind}'
                member = tarfile.TarInfo(name)
                member.size = len(contents[name])
                archive.addfile(member, io.BytesIO(contents[name]))


def decode_results(text, codec=None):
    encoded = text.split('WK_RESULTS_BEGIN', 1)[1].split('WK_RESULTS_END', 1)[0]
    # Recover the complete streams from the observed old-init poweroff race.
    # Preserve the original serial output separately; never edit load logs.
    encoded = encoded.replace('reboot: Power off not available: System halted instead', '')
    data = base64.b64decode(''.join(encoded.split()), validate=True)
    if data.startswith(b'\x28\xb5\x2f\xfd'):
        if codec is None:
            raise ValueError('zstd result stream requires its frozen result-codec')
        # Stream decompression/gzip encoding in the helper, rather than holding
        # a large uncompressed verifier archive in Python memory. Raw readers
        # keep their existing gzip-tar format and every original member byte.
        data = subprocess.run([str(codec), 'decode'], input=data,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              check=True).stdout
    # Tar iteration can stop at a corrupt apparent end marker without reaching
    # gzip's checksum. The old console race produced such truncated archives.
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
        while stream.read(1 << 20): pass
    return data


def load_protocol(run, cpus=4, memory_mb=GUEST_MEMORY_MB):
    # Sysfs exposes kernel BTF to libbpf. Old unmounted-guest metadata stops
    # must not be reused after that prerequisite is repaired.
    protocol = dict(verifier_log_level=2,section_layout='ordinary BPF sections',
                    guest_sysfs='mounted before loading',guest_cpus=cpus,
                    guest_memory_mb=memory_mb)
    fields = run/'field-authority.tsv.gz'
    if fields.is_file():
        protocol['field_authority_sha256'] = hashlib.sha256(gzip.decompress(fields.read_bytes())).hexdigest()
    return protocol


def verify_all(build, run, indices, rows, jobs, batch_size, guest_jobs=None):
    pending = list(indices)
    keys = {}; reused = {}; objects = {}
    if CACHE is not None:
        from cache import read_verdict, write_packed_records
        from verdict_protocol import VerdictProtocols
        context = (CACHE.context['image'], CACHE.context['btf'], CACHE.file(build/'loader'),
                   load_protocol(run, memory_mb=GUEST_MEMORY_MB))
        protocols = VerdictProtocols(run, context[3])
        context = (*context[:3], protocols.full)
        object_protocols = {}
        for index in pending:
            obj = gzip.decompress((run/'load-objects'/f'{index}.o.gz').read_bytes())
            protocol = protocols.for_object(obj, index)
            object_protocols[str(index)] = protocol
            previous = None if 'linked_field_authority_sha256' in protocol else context[3]
            identity, saved = read_verdict(CACHE,obj,*context[:3],protocol,previous); keys[index] = identity
            from cache import content
            objects[str(index)] = content(obj)
            if saved:
                record, payload, packed_record = saved
                reused[index] = packed_record
                measured = json.loads(payload['json'])
                apply_verdict(rows[index],measured,payload['verifier'].decode(errors='replace'),
                              payload['libbpf'].decode(errors='replace'))
                rows[index].update(verdict_cached=True,verdict_cache_key=identity,
                                   verdict_cache_origin=record['origin'])
                if record.get('measurement_limit'):
                    rows[index]['verdict_cache_measurement_limit'] = record['measurement_limit']
                    CACHE.count('stock_load_limited', True)
            CACHE.count('stock_load',saved is not None)
        if reused: write_packed_records(run/'kvm/cached.tar.gz',reused)
        packed(run/'verdict-cache-inputs.json.gz',json.dumps(dict(objects=objects,
            image=context[0],btf=context[1],loader=context[2],protocol=context[3],
            object_protocols=object_protocols)).encode())
        pending = [index for index in pending if index not in reused]
        print(f'stock verdict cache: {len(reused)} reused; {len(pending)} need KVM',flush=True)
        CACHE.snapshot()
    for attempt in range(2):
        size = batch_size if not attempt else 1
        batches = [pending[i:i+size] for i in range(0, len(pending), size)]
        guests = guest_jobs or min(jobs, max(1, (os.cpu_count() or 1) // 4)); cpus = 4
        completed = set()
        with ThreadPoolExecutor(max_workers=guests) as pool:
            futures = [pool.submit(guest, build, run, b,
                n if not attempt else f'retry-{attempt}-{n}', cpus) for n, b in enumerate(batches)]
            for f in as_completed(futures):
                try: results=f.result()
                except GuestIncomplete as error:
                    print(f'guest boot/transport incomplete; raw serial retained; retry only missing loads: {error}',flush=True)
                    continue
                for index, measured in results.items():
                    raw = measured.pop('verifier_log'); libbpf = measured.pop('libbpf_log')
                    if CACHE is not None: rows[index]['verdict_cache_key'] = keys[index]
                    apply_verdict(rows[index], measured, raw, libbpf)
                    completed.add(index)
                print(f'KVM batch complete; admitted {sum(r["admitted"] for r in rows.values())}', flush=True)
        pending = [index for index in pending if index not in completed]
        if not pending:
            if CACHE is not None: CACHE.snapshot()
            return
        if not attempt: print(f'retry {len(pending)} loaders missing records in individual guests', flush=True)
    raise RuntimeError(f'loaders still missing records after individual guest retry: {pending}')


def global_root_verified(raw, name):
    # The canonical stock verifier prints this only for a global subprogram
    # checked with its BTF prototype. ELF-hidden roots instead become static
    # and can load using the measurement caller's specialized arguments.
    from subprograms import SUCCESS, source_name
    return any(source_name(match[2]) == name for match in SUCCESS.finditer(raw))


def apply_verdict(row, measured, raw, libbpf):
    row.pop('retained_global_successes', None)
    row.update(measured)
    evidence = raw + '\n' + '\n'.join(row.get('retained_global_successes', ()))
    row['global_root_verified'] = global_root_verified(evidence, row['function'])
    row['admitted'] = row['rc'] == 0 and row['global_root_verified']
    program_rejected = bool(re.search(r"prog.*(?:BPF program load failed|failed to load|BPF_PROG_LOAD)", libbpf, re.I))
    row['stock_verifier_attempted'] = program_rejected or row['rc'] == 0
    if row['rc'] == 0 and not row['admitted']:
        row.update(verification='not_global', verifier_class='global_linkage',
                   verifier_message='load succeeded without independent global-root prototype verification',
                   verifier_instruction=None)
    elif row['admitted']:
        row.update(verification='admitted', verifier_class=None, verifier_message='', verifier_instruction=None)
    else:
        failure, instruction = verifier_failure(raw or libbpf)
        row.update(verification='verifier_failure' if program_rejected else 'btf_failure' if raw else 'libbpf_failure',
                   verifier_message=failure, verifier_instruction=instruction, verifier_class=classify(failure))
    from subprograms import own_verdict
    own_verdict(row, raw, verifier_failure, classify)
    from runtime_scopes import record_runtime_scopes
    record_runtime_scopes(row, raw)


def publish_status(run):
    """Publish only WK's completed report; leave concurrent staging intact."""
    path = 'experiments/wk-whole-kernel/STATUS.md'
    with gzip.open(run/'STATUS.md.gz', 'rt') as stream:
        (HERE/'STATUS.md').write_text(stream.read())
    paths = [path]
    if (run/'STATUS.csv.gz').is_file():
        (HERE/'STATUS.csv').write_bytes(gzip.decompress((run/'STATUS.csv.gz').read_bytes()))
        paths.append('experiments/wk-whole-kernel/STATUS.csv')
    from evidence import publish
    return publish(ROOT/'results', [run], extra_paths=paths)



class PreparationInputsMissing(FileNotFoundError):
    def __init__(self, paths):
        self.paths = paths
        super().__init__('required preparation inputs absent: '+', '.join(map(str,paths)))


def require_preparation_inputs():
    paths = [CANONICAL/'assembly-source-objects.tar.gz']
    if not (ROOT/'results/p-asm-files-20261007.tar.gz').is_file():
        paths.append(CANONICAL/'image.bzImage')
    if not (ROOT/'results/p-asm-attribution-20261007.tar.gz').is_file():
        paths.append(ROOT/'experiments/p-asm-files/canonical-catalog.csv')
    missing = [path for path in paths if not path.is_file()]
    if missing: raise PreparationInputsMissing(missing)


def run_once(args):
    global FROZEN_STAGES, CACHE
    if not getattr(args, 'limit', 0) and not getattr(args, 'functions_file', None) and not getattr(args, 'compiler_snapshot', None):
        from tools.eval.whole_image.component_census import run_from_args
        run_from_args(args)
        args.component_census_mode = True
        return source_key()
    FROZEN_STAGES = None
    configure_image(args)
    snapshot = getattr(args,'compiler_snapshot',None)
    reuse_snapshot = reuse_prepared_snapshot(snapshot, getattr(args,'compare_stock',None) or getattr(args,'fresh_preparation',False))
    # Aged historical raw is still consumed by assembly preparation. Check
    # before allocating another run/build or spending a compiler build phase.
    if not reuse_snapshot: require_preparation_inputs()
    from componentizer.scope.prepare import validate_options
    validate_options(args)
    key = source_key(); stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    run = ROOT/'results'/('wk-'+stamp); run.mkdir(parents=True)
    build = ROOT/'.build/wk-whole-kernel'/stamp
    from tools.eval.whole_image.scratch_space import configured_build
    configured_build(build)
    native_input = None
    inline_input = None
    if NATIVE_SET:
        native_input = build/'inputs/native-set.def'
        native_input.parent.mkdir(parents=True, exist_ok=True)
        native_input.write_bytes(NATIVE_SET.read_bytes())
        packed(run/'native-set.def.gz', native_input.read_bytes())
        if NATIVE_PREPARATION_SET:
            preparation_input = build/'inputs/native-preparation.def'
            preparation_input.write_bytes(NATIVE_PREPARATION_SET.read_bytes())
            packed(run/'native-preparation.def.gz', preparation_input.read_bytes())
        inline = native_inline_ir()
        if inline:
            inline_input = native_inline_ir(build)
            capture_native_inline(run, inline_input)
    from cache import Cache
    CACHE = Cache(ROOT/'results/wk-cache',run)
    CACHE.context = dict(image=digest(image_binary()),btf=digest(image_btf()),
        ir=digest(CANONICAL/'linked-ir.bc'),source_btf=digest(CANONICAL/'vmlinux.btf'),
        source_table=digest(CANONICAL/'p-source-table.tsv'),features=digest(CANONICAL/'feature-bits.tsv'),
        libbpf=digest(libbpf_archive()),
        llvm=digest(Path(subprocess.check_output(['llvm-config-18','--libdir'],text=True).strip())/'libLLVM.so'))
    if PRESERVE_SOURCE_BODIES:CACHE.context['preserve_source_bodies']=True
    if PREPARATION_LINKER_MAP is not None:CACHE.context['preparation_linker_map']=digest(PREPARATION_LINKER_MAP)
    if native_input:
        CACHE.context['native_set'] = digest(native_input)
        if NATIVE_PREPARATION_SET:
            CACHE.context['native_preparation_set'] = digest(preparation_input)
        if NATIVE_UNITS:
            CACHE.context['native_boundary_data'] = digest(NATIVE_UNITS.data_path)
            CACHE.context['native_support'] = hashlib.sha256(json.dumps(sorted(NATIVE_UNITS.support)).encode()).hexdigest()
            CACHE.context['native_unit_policy'] = NATIVE_UNITS.policy_sha256
    if inline_input:
        CACHE.context['native_inline'] = digest(inline_input)
    print(f'run {run}; compiler '+('snapshot '+str(snapshot) if snapshot else 'source '+key[:12]),flush=True)
    # A long build/preparation phase already owns a results directory. Give
    # it an explicitly incomplete analysis/extract before producing raw logs.
    from evidence import publish as publish_evidence
    if not getattr(args,'functions_file',None):publish_evidence(ROOT/'results', [run])
    if snapshot:
        from single_pass_benchmark import restore
        FROZEN_STAGES = restore(build,snapshot,getattr(args,'plugin_replacements',{}))
        from cache import key as cache_key
        key = cache_key(dict(compiler={p.name:digest(p) for p in build.iterdir() if p.is_file()},
                             context=CACHE.context,stages=FROZEN_STAGES))
        print(f'frozen compiler artifacts {key[:12]}',flush=True)
    else: build_all(build, run, args.jobs)
    if getattr(args, 'verifier_scope', []):
        from componentizer.scope.prepare import direct_stages
        FROZEN_STAGES = direct_stages(stages(build, None, None))
    field_table = getattr(args, 'field_authority', None)
    if field_table:
        if not KERNEL_BUILD:
            raise RuntimeError('field authority requires the typed-store L1 kernel build')
        packed(run/'field-authority.tsv.gz', field_table.read_bytes())
    rc, names = cached_command('image/source-names',
        [build/'driver', '--input', CANONICAL/'linked-ir.bc', '--out', '/dev/null', '--source-names'],
        run/'source-names.gz', {'unit':CANONICAL/'linked-ir.bc'}, {})
    if rc: raise RuntimeError('source debug names: '+names[-2000:])
    packed(run/'function-debug-names.tsv.gz', names.encode())
    linker_map = preparation_linker_map(snapshot)
    identities = {name: digest(CANONICAL/name) for name in ['linked-ir.bc', 'vmlinux.btf', 'image.bzImage', 'p-source-table.tsv']}
    if linker_map is not None: identities['linker.map'] = digest(linker_map)
    identities['source_btf'] = identities['vmlinux.btf']
    identities.update({'vmlinux.btf': digest(image_btf()), 'image.bzImage': digest(image_binary())})
    if not KERNEL_BUILD:
        packed(run/'verifier-limitation.json.gz', json.dumps(dict(
            image=identities['image.bzImage'],
            text='Canonical custom Linux 2d3e88d9f: its pinned source has BPF_MAX_SUBPROGS=2048, '
                 'versus upstream v7.1.8=256. The batch changes no limit; '
                 'canonical-image verdicts do not establish upstream-stock admission.'
        )).encode())
    if native_input:
        identities['native-set.def'] = digest(native_input)
        if NATIVE_REGISTRY:
            identities['native-registry.def'] = digest(NATIVE_REGISTRY)
            packed(run/'native-registry.def.gz', NATIVE_REGISTRY.read_bytes())
        if NATIVE_PREPARATION_SET:
            identities['native-preparation.def'] = digest(preparation_input)
        if NATIVE_UNITS:
            identities['native-boundary-data'] = digest(NATIVE_UNITS.data_path)
            identities['native-support'] = CACHE.context['native_support']
    if inline_input:
        identities['native-inline.bc'] = digest(inline_input)
    compiler = {p.name: digest(p) for p in build.iterdir() if p.is_file()}
    for p in build.iterdir():
        if p.is_file(): packed(run/'compiler'/(p.name+'.gz'), p.read_bytes())
    configuration_delta = {}
    if getattr(args,'compare_stock',None):
        from kernel_comparison import configuration_delta as compare_configuration
        configuration_delta = compare_configuration(CANONICAL/'kernel.config',KERNEL_BUILD/'.config')
    packed(run/'identity.json.gz', json.dumps(dict(source_key=key, input=identities, compiler=compiler,
        kernel_build=str(KERNEL_BUILD) if KERNEL_BUILD else None,
        native_set=str(NATIVE_SET) if NATIVE_SET else None,
        native_registry=str(NATIVE_REGISTRY) if NATIVE_REGISTRY else None,
        native_preparation_set=str(NATIVE_PREPARATION_SET) if NATIVE_PREPARATION_SET else None,
        preserve_source_bodies=PRESERVE_SOURCE_BODIES,
        preparation_linker_map=str(PREPARATION_LINKER_MAP)if PREPARATION_LINKER_MAP else None,
        native_boundary_data=str(NATIVE_UNITS.data_path) if NATIVE_UNITS else None,
        native_support=str(NATIVE_UNITS.support_path) if NATIVE_UNITS and NATIVE_UNITS.support_path else None,
        llvm=subprocess.check_output(['llc-18', '--version'], text=True), git=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        measurement_protocol=dict(verifier_log_level=2,section_layout='ordinary BPF sections'),
        verifier_scope=getattr(args, 'verifier_scope', []),
        compiler_snapshot=str(snapshot) if snapshot else None,
        stock_baseline=str(args.compare_stock) if getattr(args,'compare_stock',None) else None,
        kernel_configuration_delta=configuration_delta,
        bpf_cpu=codegen_flags()[1].split("=",1)[1],
        lowering_stages=stages(build,None,None))).encode())
    # Inventory before compiler-generated binding/dispatch helpers: denominator.
    rc, text = inventory_table(build, CANONICAL/'linked-ir.bc', build/'original',
                              run/'inventory.gz', 'image/original-inventory')
    if rc: raise RuntimeError(text)
    original = list(csv.DictReader((build/'original/functions-0.tsv').open(), delimiter='\t'))
    if getattr(args,'prepared_snapshot',None):
        from tools.eval.whole_image.function_selection import restore_prepared
        prepared=restore_prepared(sys.modules[__name__],build,run,args.prepared_snapshot.resolve())
    elif reuse_snapshot:
        from single_pass_benchmark import restore_prepared
        prepared = restore_prepared(build, run, snapshot, CACHE)
    else:
        rc, text = invoke(['python3', ROOT/'experiments/p-asm-files/prepare-batch.py',
            '--out', build/'assembly-catalog.json'], run/'assembly-catalog.gz')
        if rc: raise RuntimeError(text)
        assembly_source = prepare_native_set(build, run, CANONICAL/'linked-ir.bc',catalog=PRESERVE_SOURCE_BODIES)
        # The persistent vmlinux differs from the canonical build. Read the
        # original ELF from its archive or the byte-identical canonical boot
        # payload, and stream it to LLVM without writing another image.
        sys.path.insert(0, str(ROOT/'experiments/p-asm-files'))
        from image_input import read_original_elf
        original_image = read_original_elf(ROOT/'results/p-asm-files-20261007.tar.gz',
                                           'p-asm-files-20261007/image.elf', CANONICAL/'image.bzImage')
        assembly_env = dict(environment(), EBPFOS_ASM_FILES_CATALOG=str(build/'assembly-catalog.json'),
            EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'), EBPFOS_ASM_FILES_IMAGE='-',
            EBPFOS_ASM_FILES_REPORT=str(build/'assembly-report.json'))
        rc, text = cached_command('image/assembly',['opt-18', '-load-pass-plugin='+str(build/'kop-bindings.so'),
            '-load-pass-plugin='+str(build/'asm-files.so'),
            '-passes='+assembly_passes(), assembly_source, '-o', build/'assembly.bc'],
            run/'assembly-files.gz', {'image':assembly_source,'catalog':build/'assembly-catalog.json'},
            {'unit':build/'assembly.bc','report':build/'assembly-report.json'},
            assembly_env, timeout=1800, input_bytes=original_image)
        packed(run/'assembly-inputs.json.gz', json.dumps(dict(
            original_elf_input=('results/p-asm-files-20261007.tar.gz' if
                (ROOT/'results/p-asm-files-20261007.tar.gz').is_file() else str(CANONICAL/'image.bzImage')),
            elf_sha256=hashlib.sha256(original_image).hexdigest(), catalog_sha256=digest(build/'assembly-catalog.json'))).encode())
        del original_image
        if rc: raise RuntimeError('whole-image file assembly: '+text[-2000:])
        if assembly_source != CANONICAL/'linked-ir.bc': assembly_source.unlink()
        packed(run/'assembly-report.json.gz', (build/'assembly-report.json').read_bytes())
        # Preserve source indirect calls after assembly lifting.
        call_source = prepare_scope_source(args, build, run, build/'assembly.bc')
        prepared = prepare_native_boundaries(build, run, source=call_source, catalog=PRESERVE_SOURCE_BODIES,
                                         preserve_source_bodies=PRESERVE_SOURCE_BODIES)
        (build/'assembly.bc').unlink()
        argv = [build/'units','--input',prepared,'--out',build/'prepared','--prepare']
        if PRESERVE_SOURCE_BODIES:argv+=['--preserve-source-bodies']
        if linker_map is not None: argv += ['--linker-map',linker_map]
        if CACHE is None: rc,text = invoke(argv,run/'prepare.gz')
        if CACHE is not None:
            # --out names a directory, but only the derived linked unit is a result.
            recipe = dict(kind='image/prepare',input=CACHE.file(prepared),reader=CACHE.file(build/'units'),
                          linker_map=CACHE.file(linker_map) if linker_map is not None else None,
                          context=CACHE.context)
            rc,text = CACHE.command(recipe,argv,run/'prepare.gz',{'unit':build/'prepared/linked.bc'},invoke)
        if rc: raise RuntimeError(text)
        prepared.unlink(); prepared = build/'prepared/linked.bc'
    if reuse_snapshot or getattr(args, 'prepared_snapshot', None):
        prepared = prepare_scope_source(args, build, run, prepared)
    prepared = prepare_scope_arguments(args, build, run, prepared)
    rc, text = inventory_table(build, prepared, build/'inventory',
                              run/'prepared-inventory.gz', 'image/prepared-inventory')
    if rc: raise RuntimeError(text)
    inventory = list(csv.DictReader((build/'inventory/functions-0.tsv').open(), delimiter='\t'))
    if getattr(args,'functions_file',None):
        from tools.eval.whole_image.function_selection import select
        requested=args.functions_file.read_text().split()
        original,inventory=select(original,inventory,requested)
        args.limit=len(inventory) # Diagnostic reporting; never a full-image headline.
        packed(run/'selection.json.gz',json.dumps(dict(requested=requested,
            roots=[r['function']for r in original],compiled_closure=[r['function']for r in inventory])).encode())
    elif args.limit: inventory = inventory[:args.limit]
    packed(run/'functions.tsv.gz', (build/'inventory/functions-0.tsv').read_bytes())
    packed(run/'prepared-image.json.gz', json.dumps(dict(
        sha256=CACHE.file(prepared), context=CACHE.context,
        bytes=prepared.stat().st_size)).encode())
    if getattr(args,'functions_file',None)and NATIVE_UNITS:
        from tools.eval.whole_image.function_selection import compile_native_selection
        rows,inventory=compile_native_selection(sys.modules[__name__],build,run,prepared,original,inventory,args.jobs)
        args.limit=len(inventory)
    else:rows = compile_all(build, run, prepared, inventory, args.jobs, args.limit)
    return finish_run(args, run, build, prepared, original, inventory, rows, key)


def record_scope_inputs(build, run, rows):
    from componentizer.scope.prepare import record_context
    def scope_command(label, argv):
        rc, output = invoke(argv, run/'scope'/(label+'.gz'), timeout=1800)
        if rc: raise RuntimeError('verifier scope D: '+output[-2000:])
        return output
    if not (build/'scope-arguments').is_file():
        scope_command('build-scope-arguments', ['python3', str(ROOT / 'tools/compiler.py'), 'scope', 'build', build/'scope-arguments'])
    packed(run/'compiler/scope-arguments.gz', (build/'scope-arguments').read_bytes())
    packed(run/'scope/arguments-compiler.json.gz', json.dumps(dict(
        tool='scope-arguments', sha256=digest(build/'scope-arguments'))).encode())
    records = record_context(build, run, image_btf(), rows, scope_command)
    packed_rows(run/'scope/context-records.jsonl.gz', records)
    for index, row in rows.items():
        packed(run/'rows'/f'{index}.json.gz', json.dumps(row).encode())


def finish_run(args, run, build, prepared, original, inventory, rows, key):
    record_scope_inputs(build, run, rows)
    if NATIVE_UNITS:
        NATIVE_UNITS.names = {int(row['id']):row['function'] for row in inventory}
    from compiled_calls import retain
    inventory = retain(sys.modules[__name__], build, run, inventory, rows)
    if CACHE is not None: CACHE.release_completed_phase()
    # Compilation has joined every worker. Publish its own feedback before
    # source-authority generation and load preparation/KVM can delay it.
    from retention import bundle_raw
    bundle_raw(run/'compile')
    if not args.limit and CACHE is not None:
        from compiler_checkpoint import publish_checkpoint
        publish_checkpoint(run, {row['function'] for row in original}, inventory, rows,
                           CACHE.snapshot())
    # Only WK analyzes the prepared image for its own L1 load. The compiler
    # emits destination authority, not nonnull/value/lifetime assumptions.
    # Frozen older snapshots have no field-tool and retain their measured
    # interface; a new source build supplies both tool and loading adapter.
    if KERNEL_BUILD and (build/'field-tool').is_file() and not (run/'field-authority.tsv.gz').is_file():
        from field_metadata import generate as generate_field_metadata
        generate_field_metadata(sys.modules[__name__],build,run,prepared,discard=True)
    if KERNEL_BUILD and (build/'field-tool').is_file():
        from terminal_authority import supplement as supplement_terminal_authority
        supplement_terminal_authority(sys.modules[__name__],build,run,rows.values(),jobs=args.jobs)
    load_jobs = args.load_jobs or args.jobs
    print(f'load preparation workers {load_jobs}; compiler/KVM workers {args.jobs}', flush=True)
    targets=None
    if getattr(args,'functions_file',None):
        names={row['function']for row in original}
        targets={index for index,row in rows.items()if row['function']in names}
        packed(run/'diagnostic-load-scope.json.gz',json.dumps(dict(root_entries=len(targets),
            real_compiled_bodies=len(rows),scope='load selected root programs with their real retained callees; auxiliary standalone entries unmeasured')).encode())
    assemble_all(build, run, prepared, inventory, rows, load_jobs,indices=targets)
    indices = [i for i,r in rows.items() if r['verification'] == 'ready'and(targets is None or i in targets)]
    print(f'compiled {sum(r["compiled"] for r in rows.values())}; stock-load candidates {len(indices)}', flush=True)
    if CACHE is not None: CACHE.release_completed_phase()
    verify_all(build, run, indices, rows, args.jobs, args.batch_size,
               guest_jobs=getattr(args, 'guest_jobs', None))
    bundle_raw(run/'link')
    original_names = {r['function'] for r in original}
    final = [r for r in rows.values() if r['function'] in original_names]
    packed_rows(run/'per-function.jsonl.gz', sorted(final, key=lambda r:r['id']))
    # The sequential frozen replay reloads run while retaining imported
    # report helpers. Refresh reporting after every worker has joined.
    import importlib
    publish = importlib.reload(importlib.import_module('report')).publish
    auxiliary = [r for r in rows.values() if r['function'] not in original_names]
    publish(run, final, inventory, args.limit, auxiliary)
    if getattr(args,'compare_stock',None):
        from kernel_comparison import publish as publish_comparison
        publish_comparison(args.compare_stock.resolve(), run, sys.modules[__name__])
    if not args.limit and (args.watch or args.publish): publish_status(run)
    if not args.limit and not getattr(args, 'retain_build', False):
        from retention import prune
        for path in prune(ROOT/'results'): print(f'removed completed batch artifact {path}', flush=True)
    if CACHE is not None:
        metrics = CACHE.snapshot(True)
        print(f'incremental batch seconds {metrics["elapsed_seconds"]:.1f}; {metrics["operations"]}',flush=True)
        CACHE.close(True); CACHE.prune()
    print(f'complete {run}', flush=True)
    if not getattr(args, 'retain_build', False): shutil.rmtree(build)
    return key


def recover_preparation(run, row, raw=None):
    """Reuse a completed object or a saved preparation failure, never a stub."""
    if raw is None:
        from retention import RawDirectory
        with RawDirectory(run/'link') as saved:
            return recover_preparation(run, row, saved)
    index = row['id']; obj = run/'load-objects'/f'{index}.o.gz'
    if obj.exists():
        try:
            with gzip.open(obj,'rb') as stream:
                while stream.read(1 << 20): pass
        except (OSError, EOFError):
            # A process stopped while packing can leave an incomplete object.
            obj.unlink()
        else:
            row['verification'] = 'ready'
            return True
    for stage in ['compiled-dependencies','source','driver',*[s[0] for s in stages(None,None,None)],'codegen']:
        data = raw.read(f'{index}/{stage}.gz')
        if data is None: continue
        try:
            with gzip.open(io.BytesIO(data),'rt') as stream:
                command = json.loads(stream.readline()); text = stream.read()
        except (OSError, EOFError, ValueError): continue
        if command['rc']:
            row.update(verification='link_failure',
                verifier_class='component_link' if stage in {'compiled-dependencies','source','driver'} else 'linked_'+stage,
                verifier_message=message(text))
            return True
    return False


def recover_preparations(run, rows):
    from retention import RawDirectory
    with RawDirectory(run/'link') as raw:
        return sum(recover_preparation(run,row,raw) for row in rows if row['compiled'])


def resume_loads(args):
    """Recover a completed compilation phase after a batch-driver repair."""
    global FROZEN_STAGES, CACHE
    run = args.resume.resolve()
    build = ROOT/'.build/wk-whole-kernel'/run.name.removeprefix('wk-')
    with gzip.open(run/'identity.json.gz', 'rt') as stream: identity = json.load(stream)
    configure_image(args, identity)
    from runtime.link.pipeline import recorded_stages, discard_changed_preparations
    FROZEN_STAGES = recorded_stages(run,identity)
    changed = discard_changed_preparations(run,FROZEN_STAGES)
    identity['lowering_stages'] = FROZEN_STAGES
    if changed:
        identity.setdefault('batch_repairs',[]).append(dict(stage='load preparation',
            reason='retry preparations whose pass list differed from the saved compiler units',retry_ids=changed))
    packed(run/'identity.json.gz',json.dumps(identity).encode())
    with gzip.open(run/'functions.tsv.gz', 'rt') as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    original = list(csv.DictReader((build/'original/functions-0.tsv').open(), delimiter='\t'))
    if getattr(args,'functions_file',None):
        selection=json.loads(gzip.decompress((run/'selection.json.gz').read_bytes()))
        names=set(args.functions_file.read_text().split())
        if names!=set(selection['requested']):raise ValueError('resumed diagnostic changed its selected roots')
        original=[row for row in original if row['function']in names]
        members=set(selection['compiled_closure'])
        inventory=[row for row in inventory if row['function']in members]
        args.limit=len(inventory)
    rows = {}
    for record in inventory[:args.limit or None]:
        index = int(record['id'])
        with gzip.open(run/'rows'/f'{index}.json.gz', 'rt') as stream: rows[index] = json.load(stream)
        rows[index].update(admitted=False, verification='pending')
    shutil.rmtree(build/'loads', ignore_errors=True)
    old_driver = (build/'driver').read_bytes()
    if (run/'compiled-calls.tsv.gz').is_file() and digest(build/'driver') == identity['compiler']['driver']:
        # A reporting failure after the complete compile join needs no fresh
        # driver or compiler. Restore the offline cache lease and clock too.
        from cache import Cache
        with gzip.open(run/'cache-metrics.json.gz', 'rt') as stream: metrics = json.load(stream)
        with gzip.open(run/'prepared-image.json.gz', 'rt') as stream: prepared_context = json.load(stream)
        CACHE = Cache(ROOT/'results/wk-cache', run)
        CACHE.context = prepared_context['context']
        CACHE.restore_accounting(metrics)
        reused = recover_preparations(run,rows.values())
        print(f'resume {run}; frozen compiler/driver retained; reuse {reused} completed preparations', flush=True)
        return finish_run(args, run, build, build/'prepared/linked.bc', original, inventory, rows, identity['source_key'])
    with gzip.open(run/'build/driver.gz', 'rt') as stream: argv = json.loads(stream.readline())['argv']
    rc, text = invoke(argv, run/'build/driver-resume.gz', timeout=600)
    if rc: raise RuntimeError('measurement driver rebuild: '+text)
    if digest(build/'driver') == identity['compiler']['driver']:
        reused = recover_preparations(run,rows.values())
        print(f'resume {run}; unchanged measurement driver; reuse {reused} completed preparations',flush=True)
        return finish_run(args, run, build, build/'prepared/linked.bc', original, inventory, rows, identity['source_key'])
    # Changed measurement drivers require new objects. Keep the old evidence;
    # Linux compiler plugins and compiled units remain this run's inputs.
    partial = run/('interrupted-load-preparation-'+datetime.now(timezone.utc).strftime('%H%M%S'))
    partial.mkdir()
    for name in ['link', 'link.zip', 'load-objects']:
        if (run/name).exists(): (run/name).rename(partial/name)
    packed(partial/'driver.gz', old_driver)
    packed(run/'compiler/driver.gz', (build/'driver').read_bytes())
    repair_reason = 'rebuild measurement driver from current sources'
    repair = run/'measurement-driver-repair.json.gz'
    if repair.exists():
        with gzip.open(repair, 'rt') as stream: repair_reason = json.load(stream)['reason']
    identity.setdefault('batch_repairs', []).append(dict(
        stage='load preparation', reason=repair_reason,
        old_driver=identity['compiler']['driver'], new_driver=digest(build/'driver'),
        git=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(), raw=str(partial.relative_to(ROOT))))
    identity['compiler']['driver'] = digest(build/'driver')
    identity.setdefault('measurement_protocol',dict(verifier_log_level=1))['section_layout'] = 'ordinary BPF sections'
    packed(run/'identity.json.gz', json.dumps(identity).encode())
    print(f'resume {run}; completed compiler rows {len(rows)}', flush=True)
    return finish_run(args, run, build, build/'prepared/linked.bc', original, inventory, rows, identity['source_key'])


def restore_cached_verdict_metadata(row, inputs):
    """Restore cache accounting and the existing object/image audit key."""
    from cache import key
    index = str(row['id'])
    row.update(verdict_cached=True,verdict_cache_key=key(dict(
        object=inputs['objects'][index],image=inputs['image'],btf=inputs['btf'],
        loader=inputs['loader'],protocol=inputs.get('object_protocols',{}).get(index,inputs['protocol']))))
    if row.get('errno') == 28 and row.get('stage') == 'load':
        row['verdict_cache_measurement_limit'] = 'verifier log capacity (ENOSPC)'


def recover_saved_load_archives(run, rows, recovered):
    """Keep complete saved cache/guest triplets without issuing new loads."""
    from retention import load_records
    eligible = {index for index,row in rows.items() if row['verification'] == 'ready'}
    cache_inputs = None
    if (run/'verdict-cache-inputs.json.gz').exists():
        with gzip.open(run/'verdict-cache-inputs.json.gz','rt') as stream: cache_inputs=json.load(stream)
    for number, archive in enumerate(sorted(run.glob('interrupted-kvm-*/*.tar.gz'))):
        complete = set(); incomplete = False
        try:
            for index, contents in load_records(archive):
                if not {'json','verifier','libbpf'} <= contents.keys():
                    incomplete = True; continue
                try: json.loads(contents['json'])
                except ValueError: incomplete = True; continue
                if index in eligible: complete.add(index)
                else: incomplete = True
        except (OSError, EOFError, tarfile.TarError):
            continue
        selected = complete - recovered
        if not selected: continue
        destination = run/'kvm'/f'saved-{number}.tar.gz'
        if not incomplete and not (complete & recovered):
            # Immutable compressed bytes already live on this filesystem.
            # Preserve the raw archive without another large disk allocation.
            os.link(archive, destination)
        else:
            with tarfile.open(destination,'w:gz',compresslevel=1) as output:
                for index, contents in load_records(archive):
                    if index not in selected: continue
                    for kind in ['json','verifier','libbpf']:
                        data=contents[kind];member=tarfile.TarInfo(f'{index}.{kind}');member.size=len(data)
                        output.addfile(member,io.BytesIO(data))
        for index, contents in load_records(destination):
            if index not in selected: continue
            apply_verdict(rows[index],json.loads(contents['json']),
                          contents['verifier'].decode(errors='replace'),
                          contents['libbpf'].decode(errors='replace'))
            if archive.name == 'cached.tar.gz':
                if cache_inputs is None: raise RuntimeError('cached verdict recovery requires saved object/image inputs')
                restore_cached_verdict_metadata(rows[index],cache_inputs)
            recovered.add(index)


def resume_verification(args):
    """Recover complete KVM records and retry only loads missing records."""
    global FROZEN_STAGES
    run = args.resume_verification.resolve()
    build = ROOT/'.build/wk-whole-kernel'/run.name.removeprefix('wk-')
    with gzip.open(run/'identity.json.gz', 'rt') as stream: identity = json.load(stream)
    configure_image(args, identity)
    from runtime.link.pipeline import recorded_stages
    FROZEN_STAGES = recorded_stages(run, identity)
    with gzip.open(run/'functions.tsv.gz', 'rt') as stream: inventory = list(csv.DictReader(stream, delimiter='\t'))
    original = list(csv.DictReader((build/'original/functions-0.tsv').open(), delimiter='\t'))
    from retention import RawDirectory, bundle_raw
    rows = {}
    with RawDirectory(run/'link') as saved_preparations:
        for record in inventory[:args.limit or None]:
            index = int(record['id'])
            with gzip.open(run/'rows'/f'{index}.json.gz', 'rt') as stream: row = json.load(stream)
            row['verification'] = 'not_compiled' if not row['compiled'] else 'ready'
            if row['compiled'] and not (run/'load-objects'/f'{index}.o.gz').exists():
                # The interrupted run completed preparation. Retain its real first
                # source/driver/lowering failure rather than inventing a load.
                row['verification'] = 'pending'
                if not recover_preparation(run,row,saved_preparations): raise RuntimeError(f'no load object or recorded preparation failure for {index}')
            rows[index] = row
    partial = run/('interrupted-kvm-'+datetime.now(timezone.utc).strftime('%H%M%S'))
    (run/'kvm').rename(partial); (run/'kvm').mkdir()
    # A terminated guest can leave a partial stream in its temporary folder.
    for folder in build.glob('guest-*'):
        if (folder/'serial.log').exists(): packed(partial/(folder.name+'.serial.gz'),(folder/'serial.log').read_bytes())
        shutil.rmtree(folder)
    recovered = set()
    recover_saved_load_archives(run, rows, recovered)
    serials = sorted(p for folder in run.glob('interrupted-kvm-*') for p in folder.glob('*.serial.gz'))
    for number, serial in enumerate(serials):
        with gzip.open(serial,'rt') as stream: text = stream.read()
        if 'WK_COMPLETE' not in text or 'WK_RESULTS_END' not in text: continue
        try:
            data = decode_results(text, build/'result-codec')
            with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as saved:
                contents = {m.name.removeprefix('./'):saved.extractfile(m).read() for m in saved if m.isfile()}
        except (ValueError,tarfile.TarError,EOFError,OSError): continue
        identifiers = {int(name.removesuffix('.json')) for name in contents
                       if name.endswith('.json') and name.removesuffix('.json').isdigit()}
        measured_records = completed_load_records(contents, identifiers-recovered)
        if not measured_records: continue
        destination = run/'kvm'/f'recovered-{number}.tar.gz'
        write_recovered_records(destination, contents, measured_records)
        for index, measured in measured_records.items():
            apply_verdict(rows[index],measured,measured.pop('verifier_log'),measured.pop('libbpf_log'))
            recovered.add(index)
    remaining = [i for i,r in rows.items() if r['verification']=='ready' and i not in recovered]
    print(f'recovered {len(recovered)} real KVM records; retry {len(remaining)} loads missing records',flush=True)
    verify_all(build,run,remaining,rows,args.jobs,args.batch_size,
               guest_jobs=getattr(args, 'guest_jobs', None))
    bundle_raw(run/'link')
    original_names = {o['function'] for o in original}
    final = [r for r in rows.values() if r['function'] in original_names]
    auxiliary = [r for r in rows.values() if r['function'] not in original_names]
    from report import publish
    publish(run,final,inventory,args.limit,auxiliary)
    if not args.limit and (args.watch or args.publish): publish_status(run)
    if not args.limit:
        from retention import prune
        for path in prune(ROOT/'results'): print(f'removed completed batch artifact {path}',flush=True)
    print(f'complete {run}',flush=True); shutil.rmtree(build)
    return identity['source_key']


def resume_report(args):
    """Finish saved KVM work without rebuilding inputs or issuing new loads."""
    run = args.resume_report.resolve()
    with gzip.open(run/'identity.json.gz', 'rt') as stream: identity = json.load(stream)
    with gzip.open(run/'functions.tsv.gz', 'rt') as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    with gzip.open(run/'per-function.jsonl.gz', 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    if getattr(args,'functions_file',None):
        selection=json.loads(gzip.decompress((run/'selection.json.gz').read_bytes()))
        names=set(args.functions_file.read_text().split())
        if names!=set(selection['requested']) or names!={r['function']for r in rows}:
            raise ValueError('saved diagnostic report changed its selected roots')
        members=set(selection['compiled_closure'])
        inventory=[r for r in inventory if r['function']in members]
        args.limit=len(inventory)
    from report import publish
    publish(run, rows, inventory, args.limit)
    if not args.limit and (args.watch or args.publish): publish_status(run)
    print(f'completed saved-log report {run}; no new compiler or KVM calls', flush=True)
    return identity['source_key']


def resume_compilation(args):
    """Finish an interrupted compile with its retained compiler and real rows."""
    global CACHE, FROZEN_STAGES
    run = args.resume_compilation.resolve()
    previous_failure = run/'batch-failure.json.gz'
    if previous_failure.exists():
        previous_failure.rename(run/f'compilation-recovery-failure-{time.time_ns()}.json.gz')
    build = ROOT/'.build/wk-whole-kernel'/run.name.removeprefix('wk-')
    with gzip.open(run/'identity.json.gz', 'rt') as stream:
        identity = json.load(stream)
    with gzip.open(run/'prepared-image.json.gz', 'rt') as stream:
        prepared_record = json.load(stream)
    configure_image(args, identity)
    args.verifier_scope = identity.get('verifier_scope', [])
    from componentizer.scope.prepare import validate_options
    validate_options(args)
    from single_pass_benchmark import restore
    FROZEN_STAGES = restore(build, run, {})
    from cache import Cache
    CACHE = Cache(ROOT/'results/wk-cache', run)
    CACHE.context = prepared_record['context']
    prepared = build/'resumed-prepared.bc'
    try:
        prepared.write_bytes(CACHE.read_blob(prepared_record['sha256']))
    except FileNotFoundError:
        # The bounded cache can omit this derived input while the active
        # build still retains its original producer output.
        prepared = next((path for path in build.rglob('*.bc')
                         if path.stat().st_size == prepared_record['bytes'] and
                         CACHE.file(path) == prepared_record['sha256']), None)
        if prepared is None:
            raise FileNotFoundError('retained prepared compilation input is missing')
    with gzip.open(run/'functions.tsv.gz', 'rt') as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    original = list(csv.DictReader((build/'original/functions-0.tsv').open(), delimiter='\t'))
    from tools.eval.whole_image.durable_inputs import completed_rows
    completed, lost = completed_rows(run)
    packed(run/'compilation-recovery.json.gz', json.dumps(dict(
        completed_rows=len(completed), lost_output_rows=lost, compiler_source_key=identity['source_key'],
        protocol='retain the compiler, prepared input and completed rows; compile missing rows')).encode())
    print(f'resume compilation {run}; retain {len(completed)} completed rows', flush=True)
    rows = compile_all(build, run, prepared, inventory, args.jobs, args.limit, completed)
    return finish_run(args, run, build, prepared, original, inventory, rows, identity['source_key'])


def main():
    global CACHE
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kernel-build', type=Path, help='explicit alternate L1 build for descriptor BTF and stock KVM; fresh runs default to the canonical image, resumes retain their recorded image')
    p.add_argument("--bpf-cpu",choices=("v3","v4"),help="BPF ISA; new L1 builds default to v4, canonical and legacy resumes to v3")
    p.add_argument('--native-set', type=Path, nargs='?', const=ROOT/'kernel/include/linux/ebpfos_native_set.def', help='explicit declared native imports using this list (default shared kernel list); resolve against the selected execution image')
    p.add_argument('--native-registry', type=Path, help='full matching-image registrations for source-aware original ABI choices')
    p.add_argument('--native-preparation-set', type=Path, help='measured baseline imports for global preparation; open imports are marked per function')
    p.add_argument('--preserve-source-bodies',action='store_true',default=None,help='replay independent-body preparation; retain source bodies until their per-root native boundary')
    p.add_argument('--preparation-linker-map',type=Path,help='replay an explicitly recorded linker-map preparation input')
    p.add_argument('--verifier-scope', action='append', choices=['C', 'D', 'A', 'B', 'E', 'F'], default=[],
                   help='C: field-prototype callx; D: source context records; A: typed reads; B: mandatory source pointer invariants')
    p.add_argument('--native-boundary-data', type=Path, help='scoped boundary JSON; retain each root while marking its native calls')
    p.add_argument('--native-support', type=Path, help='retain named admitted bodies from this audited scoped run as real eBPF callees')
    p.add_argument('--field-authority', type=Path, help='compiler --load-table output for the selected L1 descriptor BTF; bound to each final function before load')
    p.add_argument('--compare-stock', type=Path, help='freeze this audited stock run compiler and publish both-arm verdicts after fresh matching-L1 compilation; requires --kernel-build')
    p.add_argument('--component-config', type=Path, help='matching source-image compiler recipe for a fresh component census')
    p.add_argument('--component-catalog', type=Path, help='componentizer catalog override for a fresh census')
    p.add_argument('--component-output', type=Path, help='raw component census directory')
    p.add_argument('--resume-components', type=Path, help='continue the saved component census and its frozen catalog')
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--load-jobs', type=int, help='concurrent whole-image linkers (default --jobs)')
    p.add_argument('--guest-jobs', type=int, help='concurrent four-vCPU KVM guests (default: one per four host CPUs, capped by --jobs)')
    p.add_argument('--batch-size', type=int, default=32)
    p.add_argument('--limit', type=int, default=0, help='diagnostic prefix, never a whole-image result')
    p.add_argument('--functions-file',type=Path,help='diagnostic named roots plus real callee closure; never update the whole-image headline')
    p.add_argument('--compiler-snapshot',type=Path,help='restore retained compiler artifacts and their saved pass recipe')
    p.add_argument('--fresh-preparation',action='store_true',help='rebuild image/recipe-specific inputs with the retained compiler artifacts')
    p.add_argument('--prepared-snapshot',type=Path,help='resume exact generated diagnostic IR after matching compiler, recipe and image/source context')
    p.add_argument('--retain-build', action='store_true', help='retain this owned compiler build for the following whole-image link phase')
    p.add_argument('--watch', action='store_true', help='rerun after tools/componentizer compiler changes')
    p.add_argument('--publish', action='store_true', help='commit and push the completed one-page report; --watch does this automatically')
    p.add_argument('--resume', type=Path, help='recover load preparation from a completed compilation checkpoint after a batch-driver repair')
    p.add_argument('--resume-compilation', type=Path, help='restore the retained compiler and finish only missing compilation rows')
    p.add_argument('--resume-verification', type=Path, help='recover completed KVM loads and retry results lost by interrupted serial transport')
    p.add_argument('--resume-report', type=Path, help='report and audit saved completed KVM work; no compilation or new loads')
    args = p.parse_args()
    if args.jobs < 1 or args.batch_size < 1 or (args.load_jobs is not None and args.load_jobs < 1) or (args.guest_jobs is not None and args.guest_jobs < 1):
        p.error('positive jobs, load jobs and batch size required')
    if args.compare_stock:
        if not args.kernel_build or args.limit or args.resume or args.resume_verification or args.resume_report:
            p.error('--compare-stock requires a fresh complete --kernel-build run')
        args.compare_stock = args.compare_stock.resolve()
        args.compiler_snapshot = args.compare_stock
    os.chdir(ROOT)
    fresh_components = not (args.limit or args.functions_file or args.compiler_snapshot or
                            args.resume or args.resume_compilation or args.resume_verification or args.resume_report)
    if args.resume_components or (not args.watch and
                                  (args.component_config or args.component_catalog or fresh_components)):
        from tools.eval.whole_image.component_census import run_from_args
        run_from_args(args)
        return
    if args.resume_report and args.limit:
        p.error('--resume-report requires a whole-image run')
    # A failed alternate-image attempt must wait on that image's source key,
    # rather than treating configure_image inside run_once as a new change.
    configure_image(args)
    while True:
        # A whole-image preparation crash must not kill the compiler-change
        # watcher. Keep its diagnostics and retry when the owner changes code.
        key = None
        missing_inputs = []
        resume_after_failure = None
        verification_after_failure = None
        try:
            key = source_key()
            key = resume_compilation(args) if args.resume_compilation else resume_report(args) if args.resume_report else resume_verification(args) if args.resume_verification else resume_loads(args) if args.resume else run_once(args)
            args.resume_compilation = None
            args.resume_report = None
            if args.compare_stock:
                # The paired arm freezes one compiler. Subsequent L1 watch
                # rounds must adopt compiler fixes rather than freeze forever.
                args.compare_stock = None
                args.compiler_snapshot = None
            if args.watch and not getattr(args, 'component_census_mode', False):
                from single_pass_benchmark import pending
                pending(args, sys.modules[__name__])
        except Exception as error:
            if isinstance(error,PreparationInputsMissing): missing_inputs = error.paths
            elif isinstance(error,FileNotFoundError) and error.filename:
                selected = [image_btf(), image_binary(), libbpf_archive()]
                if NATIVE_SET: selected.append(NATIVE_SET)
                if Path(error.filename) in selected:
                    missing_inputs = [path for path in selected if not path.is_file()]
            if CACHE is None:
                # Missing or mismatching restored inputs before setup must
                # not discard a requested recovery and start a fresh cohort.
                resume_after_failure = args.resume
                verification_after_failure = args.resume_verification
            if CACHE is not None:
                failed_run = CACHE.run
                packed(failed_run/'batch-failure.json.gz',json.dumps(dict(
                    failure=dict(type=type(error).__name__,message=str(error)),complete=False)).encode())
                CACHE.close(False); CACHE = None
                # per-function is written only after all planned KVM batches
                # join. A report/audit failure must preserve that work rather
                # than starting another expensive full image on a source edit.
                if (failed_run/'per-function.jsonl.gz').is_file():
                    args.resume_report = failed_run
                elif (failed_run/'compiled-calls.tsv.gz').is_file():
                    # The emitted-call join requires every terminal compile
                    # row. Retain that completed phase across report repairs.
                    resume_after_failure = failed_run
                from evidence import publish
                if not getattr(args,'functions_file',None):
                    try: publish(ROOT/'results',[failed_run])
                    except RuntimeError as publication:
                        print(f'analysis/CSV publication failed; raw retained: {publication}',flush=True)
            if not args.watch: raise
            print((f'waiting for required inputs; no new run created: {error}' if missing_inputs
                   else f'batch failed; diagnostics retained: {error}'), flush=True)
        args.resume = resume_after_failure
        args.resume_verification = verification_after_failure
        if not args.watch: break
        print('watching for required input restoration' if missing_inputs else 'watching for compiler changes', flush=True)
        while True:
            try:
                if missing_inputs:
                    if all(path.is_file() for path in missing_inputs): break
                elif source_key() != key: break
            except PreparationInputsMissing as error:
                missing_inputs = error.paths
                print(f'waiting for required input restoration: {error}', flush=True)
            time.sleep(30)
        # Reload pass wiring and orchestration changes as well as C++ sources.
        argv = [*evaluation_command(str(Path(__file__).resolve())), '--jobs', str(args.jobs), '--batch-size', str(args.batch_size), '--watch']
        if args.component_config: argv.extend(['--component-config', str(args.component_config)])
        if args.component_catalog: argv.extend(['--component-catalog', str(args.component_catalog)])
        if args.limit: argv.extend(['--limit', str(args.limit)])
        if args.publish: argv.append('--publish')
        if args.resume_report: argv.extend(['--resume-report', str(args.resume_report)])
        elif args.resume_verification: argv.extend(['--resume-verification', str(args.resume_verification)])
        elif args.resume: argv.extend(['--resume', str(args.resume)])
        if args.load_jobs is not None: argv.extend(['--load-jobs',str(args.load_jobs)])
        if args.guest_jobs is not None: argv.extend(['--guest-jobs',str(args.guest_jobs)])
        if KERNEL_BUILD: argv.extend(['--kernel-build', str(KERNEL_BUILD)])
        if NATIVE_SET: argv.extend(['--native-set', str(NATIVE_SET)])
        if NATIVE_PREPARATION_SET: argv.extend(['--native-preparation-set', str(NATIVE_PREPARATION_SET)])
        if PRESERVE_SOURCE_BODIES:argv.append('--preserve-source-bodies')
        if PREPARATION_LINKER_MAP is not None:argv.extend(['--preparation-linker-map',str(PREPARATION_LINKER_MAP)])
        if NATIVE_UNITS:
            argv.extend(['--native-boundary-data', str(NATIVE_UNITS.data_path)])
            if NATIVE_UNITS.support_path: argv.extend(['--native-support', str(NATIVE_UNITS.support_path)])
        os.execv(sys.executable, argv)
