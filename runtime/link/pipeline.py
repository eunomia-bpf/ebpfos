"""Shared compiler command and outcome boundary for images and live versions.

Recipes select LLVM passes and component entries. This module runs their
commands; packaging failures cannot turn into a native fallback. Loading and
JIT use image_link.c for both live transactions and AOT exports.
"""
from contextlib import contextmanager
import json
import gzip
import io
import shutil
from datetime import datetime, timezone
from zipfile import ZipFile, ZIP_STORED
import os
from pathlib import Path
import subprocess
from tools.common import profiled_run
from tools.aot.elf import rename_repeated_sections


class BackendFailure(subprocess.CalledProcessError):
    """The BPF backend ran and could not emit the function."""


class PipelineBug(RuntimeError):
    """Preparation failed; this is not a decision to keep Linux code native."""


@contextmanager
def stage(directory, name):
    """Retain the original exception and a machine-readable failure record."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    try:
        yield
    except (BackendFailure, PipelineBug):
        raise
    except Exception as error:
        record = dict(stage=name, outcome='pipeline_bug', error=type(error).__name__,
                      diagnostic=str(error))
        if isinstance(error, subprocess.CalledProcessError):
            record.update(command=list(map(str, error.cmd)), returncode=error.returncode)
        receipt = directory/(name+'.pipeline-bug.json')
        if receipt.exists():
            with (directory/(name+'.failure-history.jsonl')).open('a') as history:
                history.write(json.dumps(dict(previous_raw=receipt.read_text(errors='surrogateescape')))+'\n')
        receipt.write_text(json.dumps(record, indent=2)+'\n')
        raise PipelineBug(f'{name}: pipeline bug; see {receipt}') from error


def codegen_flags(cpu='v4'):
    return ['-mtriple=bpf', '-mcpu='+cpu, '-filetype=obj']


def command_result(returncode, command, *, backend=False, success_codes=(0,), output=None):
    """Apply the same boundary to fresh commands and cached command results."""
    if returncode in success_codes:
        return returncode
    # bpf_codegen.cpp reserves 8 for a body-emission diagnostic. Invocation,
    # input, target and output failures have separate producer exit codes.
    # Stock llc's ambiguous status 1 cannot establish a native exception.
    if backend and returncode == 8:
        raise BackendFailure(returncode, list(map(str, command)), output=output)
    raise subprocess.CalledProcessError(returncode, list(map(str, command)), output=output)


def emit(directory, source, output, *, codegen, environment=None, name='codegen',
         flags=None, execute=None, strip_debug=False, source_invariants=False, options=()):
    """Emit one packaged LLVM unit using the production BPF backend.

    strip_debug drops DWARF from the object; code, symbols, BTF and stack
    records stay, and DWARF remains in the retained LLVM input.
    source_invariants marks a unit compiled from the unmodified image: only
    such a unit carries option B's unchecked dereferences. A changed
    version is emitted without them, or with the original's set through
    options (--source-invariants-from).
    """
    output = Path(output)
    pending = output.with_name(output.name+'.new')
    command = [codegen, *(flags if flags is not None else
                          [*codegen_flags(), '-stack-size-section']),
               *(['--source-invariants'] if source_invariants else []), *options, source, '-o', pending]
    if execute is None:
        result = run(directory, name, command, environment=environment, backend=True)
    else:
        with stage(directory, name):
            rc, diagnostic = execute(command)
            command_result(rc, command, backend=True, output=diagnostic)
            result = rc, diagnostic
    if strip_debug:
        subprocess.run(['llvm-objcopy-18', '--strip-debug', str(pending)], check=True)
        # llvm-objcopy keeps every section a module emitted under one name, and
        # libbpf derives one map per .rodata/.data/.bss name: it rejects the
        # object when a name repeats (-EINVAL on object_0.rodata). Only libbpf
        # reads these by name, so the first keeps it and the rest are told
        # apart by index. `pack_object` does the same for the retained copy.
        rename_repeated_sections(pending)
    pending.replace(output)
    return result


def run(directory, name, command, *, environment=None, backend=False, success_codes=(0,), cwd=None,input=None):
    directory = Path(directory)
    with stage(directory, name):
        command = list(map(str, command))
        record=directory/(name+'.json')
        previous=record.read_text(errors='surrogateescape') if record.exists() else None
        record.write_text(json.dumps(command)+'\n')
        with (directory/(name+'.log')).open('ab') as log:
            if previous is not None:
                log.write((json.dumps(dict(event='previous-command',command=previous))+'\n').encode())
            log.write((json.dumps(dict(event='start',command=command))+'\n').encode());log.flush()
            result = profiled_run(command,input=input,env={**os.environ, **(environment or {})},
                                    stdout=log, stderr=subprocess.STDOUT, cwd=cwd)
            log.write((json.dumps(dict(event='end',returncode=result.returncode))+'\n').encode())
        return command_result(result.returncode, command, backend=backend,
                              success_codes=success_codes)


def cached_failure(directory, terminal, diagnostic):
    """Replay an actual backend refusal; raise all other saved stage failures."""
    with stage(directory, terminal):
        receipt = json.loads(gzip.decompress(diagnostic).split(b'\n', 1)[0])
        try:
            command_result(receipt['rc'], receipt.get('argv', [terminal]),
                           backend=terminal == 'codegen')
        except BackendFailure:
            return


def stage_group(name, parts, *, granular=False, function=False):
    """One declaration of a pass group, optionally retaining each owner edge."""
    if granular:
        return [(label, plugins, 'function('+passes+')' if function else passes)
                for label, plugins, passes in parts]
    plugins = list(dict.fromkeys(plugin for _, owners, _ in parts for plugin in owners))
    passes = ','.join(passes for _, _, passes in parts)
    return [(name, plugins, 'function('+passes+')' if function else passes)]


def optimizer_stages(*, granular=False):
    # O2 extension plugins stay together: they all run in default<O2>, with
    # the existing pipeline-start/optimizer-last registration order.
    pointers = stage_group('pointer-refine', [
        ('pointer-identities', ['identities'], 'ebpfos-pointer-identities'),
        ('pointer-induction', ['induction'], 'ebpfos-pointer-induction'),
        ('integer-roundtrips', ['roundtrips'], 'ebpfos-guarded-integer-roundtrips'),
        ('scaled-nonzero', ['scaled'], 'ebpfos-scaled-nonzero-guards'),
        ('loop-refine', ['loop-counts'], 'ebpfos-exact-loop-counts,ebpfos-finite-effect-loops'),
    ], granular=granular, function=True)
    return [
        # Fold immutable source data before binding discards its initializer.
        ('constant-data', ['tables'], 'ebpfos-constant-table-loads,verify'),
        ('kernel-globals', ['kernel-globals'], 'ebpfos-native-kernel-globals,verify'),
        ('optimize', ['memory', 'bounds', 'cttz', 'returns', 'offsets', 'loop-counts'],
         'function(ebpfos-scalar-pair-progress),ebpfos-source-return-types,ebpfos-memory-loops,function(ebpfos-coupled-bounds,ebpfos-constant-pointer-offsets),ebpfos-lower-cttz,default<O2>'),
        ('stack-records', ['stack-records'], 'function(ebpfos-stack-record-choices),verify'),
        ('memory-lowering', ['assembly'], 'p-x86-memory-lower'),
        ('object-arguments', ['types'], 'ebpfos-btf-native-object-arguments,verify'),
        *stage_group('refine', [
            *pointers,
            ('rounded-indices', ['rounded'], 'ebpfos-rounded-indices'),
            ('refine-tables', ['tables'], 'ebpfos-constant-table-loads'),
            ('scalar-switches', ['scalar-switches'], 'function(ebpfos-constant-scalar-switches)'),
            ('scalar-computations', ['loop-counts'],
             'ebpfos-finite-loop-call-bounds,ebpfos-scalar-shift-counts,ebpfos-scalar-computations,verify'),
        ], granular=granular),
    ]


def command_recipe(argv):
    plugins = [Path(arg.split('=',1)[1]).stem for arg in argv
               if arg.startswith('-load-pass-plugin=')]
    passes = [arg.split('=',1)[1] for arg in argv if arg.startswith('-passes=')]
    return plugins, passes[0] if len(passes) == 1 else None


def recorded_stages(run, identity):
    if 'lowering_stages' in identity:
        return identity['lowering_stages']
    # Older runs kept every real compiler command with its stage diagnostic.
    for path in sorted((run/'rows').glob('*.json.gz')):
        with gzip.open(path,'rt') as stream: row = json.load(stream)
        if not row['compiled']: continue
        result = []
        for stage in ['idioms','assembly','optimize','types']:
            with gzip.open(run/'compile'/str(row['id'])/(stage+'.gz'),'rt') as stream:
                command = json.loads(stream.readline())
            plugins, passes = command_recipe(command['argv'])
            result.append([stage,plugins,passes])
        return result
    raise ValueError(f'{run}: no completed unit from which to recover compiler stages')


def discard_changed_preparations(run, stages):
    """Keep raw evidence and retry loads prepared with a different pass list."""
    expected = {stage:(plugins,passes) for stage,plugins,passes in stages}
    affected = set()
    from tools.eval.whole_image.retention import RawDirectory
    with RawDirectory(run/'link') as raw:
        names = {str(path.relative_to(run/'link')) for stage in expected
                 for path in (run/'link').glob('*/'+stage+'.gz')}
        if raw.archive is not None: names.update(raw.archive.namelist())
        for name in names:
            index, separator, leaf = name.partition('/')
            stage = leaf.removesuffix('.gz')
            if not separator or stage not in expected: continue
            try:
                with gzip.open(io.BytesIO(raw.read(name)),'rt') as stream: command = json.loads(stream.readline())
            except (OSError,EOFError,ValueError): continue
            if command_recipe(command['argv']) != expected[stage]: affected.add(index)
    if not affected: return []
    partial = run/('interrupted-load-preparation-'+datetime.now(timezone.utc).strftime('%H%M%S%f'))
    (partial/'link').mkdir(parents=True)
    (partial/'load-objects').mkdir()
    packed = run/'link.zip'
    if packed.exists():
        temporary = run/'link.zip.tmp'
        try:
            with ZipFile(packed) as source, ZipFile(temporary,'w',compression=ZIP_STORED) as kept:
                for member in source.infolist():
                    if member.filename.partition('/')[0] not in affected:
                        kept.writestr(member,source.read(member))
            packed.rename(partial/'link.zip'); temporary.rename(packed)
        finally:
            temporary.unlink(missing_ok=True)
    for index in sorted(affected):
        if (run/'link'/index).exists():
            shutil.move(str(run/'link'/index),str(partial/'link'/index))
        obj = run/'load-objects'/(index+'.o.gz')
        if obj.exists(): shutil.move(str(obj),str(partial/'load-objects'/obj.name))
    with gzip.open(partial/'recipe-recovery.json.gz','wt') as stream:
        json.dump(dict(reason='preparation used a different pass list from the saved compiler units',
                       retry_ids=sorted(affected),lowering_stages=stages),stream,indent=2)
    return sorted(affected)


# The command runner of the lowering stages and the whole-image runner
# (tools/eval/whole_image/run.py imports these names). It imports only the
# standard library, so a stage process starts without the runner's modules.
def packed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, 'wb', compresslevel=6) as stream: stream.write(data)


def invoke(argv, log, env=None, timeout=None, input_bytes=None):
    argv = list(map(str, argv))
    try:
        p = profiled_run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env=env, timeout=timeout, input=input_bytes)
        output, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as e:
        output, rc = (e.stdout or b'') + b'\nBATCH_TIMEOUT\n', 124
    packed(log, (json.dumps({'argv': argv, 'rc': rc}) + '\n').encode() + output)
    return rc, output.decode(errors='replace')


def cached_command(kind, argv, log, inputs, outputs, env=None, timeout=None, input_bytes=None, dependencies=(), defer_outputs=False):
    with stage(Path(log).parent, Path(log).stem):
        rc, text = invoke(argv, log, env, timeout, input_bytes)
        if kind.startswith(('lower/', 'link/')):
            try:
                command_result(rc, argv, backend=kind.endswith('/codegen'))
            except BackendFailure:
                return rc, text
        return rc, text
