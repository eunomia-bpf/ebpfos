"""Durable per-unit/stage compilation reuse, enabled explicitly during qualification."""
import ast
import gzip
import inspect
import os
import shutil
import json
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZipFile

from tools.common import file_lock
sys.path.insert(0, str(Path(__file__).parent))
from cache import Cache, key
from tools.toolchain.source_keys import SourceKeys

ROOT = Path('/workspaces/store/source-units')


class SourceCache(Cache):
    def __init__(self, run, source_root, *, root=ROOT, work=None, compiler=None, native=None):
        self.native = Path(native).resolve() if native is not None else None
        self.native_keys = {}
        self.native_projection = None
        self.native_content = None
        self.btf_reader = None
        super().__init__(root, run)
        self.sources = SourceKeys(source_root, self, work)
        manifest = Path(compiler)/'source-keys.json' if compiler is not None else None
        self.tool_sources = (json.loads(manifest.read_text())
                             if manifest is not None and manifest.is_file() else {})
        self.context = dict(llvm_version=self.sources.version)
        self.command_outputs = True
        self.tool_keys = {}
        from runtime.link.image import pack_object
        body = ast.parse(inspect.getsource(pack_object))
        if isinstance(body.body[0].body[0], ast.Expr):
            body.body[0].body.pop(0)  # Documentation does not package objects.
        self.packaging = ast.dump(body, include_attributes=False)

    def store_output(self, path):
        return self.blob_file(path)

    def native_identity(self, unit=None):
        from tools import toolchain
        import subprocess
        if self.btf_reader is None:
            self.btf_reader = toolchain.path('btf-versions')
        content = self.file(self.native)
        if self.native_projection is None or getattr(self, 'native_content', None) != content:
            with self.keyed_lock(key(dict(source_native=content))):
                if self.native_projection is None or getattr(self, 'native_content', None) != content:
                    self.native_projection = json.loads(subprocess.check_output([
                        self.btf_reader, '--btf', self.native, '--elf', self.native,
                        '--source-cache', '--out', '-'], text=True))
                    self.native_content = content
                    self.native_keys.clear()
        projection = self.native_projection
        if unit is None:
            # Only the exact same Native may migrate a pre-closure receipt.
            return key(dict(source_native_types=dict(source_types=projection['source_types'])))
        if unit not in self.native_keys:
            identity = key(dict(kind='source-type-roots', input=unit,
                                reader=self.file(self.btf_reader)))
            saved = self.read(identity)
            if saved is None:
                roots = json.loads(subprocess.check_output([
                    self.btf_reader, '--source-unit', '-', '--out', '-'],
                    input=self.read_blob(unit)))['source_roots']
                self.put(identity, dict(kind='source-type-roots', roots=roots))
            else:
                roots = saved[0]['roots']
            pending = [node for name in roots for node in projection['roots'].get(name, [])]
            reached = set()
            while pending:
                node = str(pending.pop())
                if node in reached:
                    continue
                reached.add(node)
                pending.extend(projection['graph'][node]['references'])
            self.native_keys[unit] = key(dict(source_native_types=sorted({
                projection['graph'][node]['shape'] for node in reached})))
        return self.native_keys[unit]

    def tool(self, name):
        descriptor = self.tool_sources[name] if name in self.tool_sources else self.sources.tool(name)
        if name in ('bpf-codegen', 'llc-18'):
            descriptor = dict(descriptor, packaging=self.packaging,
                              objcopy=self.sources.tool('llvm-objcopy-18'))
        return descriptor

    def identify(self, path):
        if self.native is not None and Path(path).resolve() == self.native:
            return self.native_identity()
        name = Path(path).name
        if name in ('opt-18', 'llc-18', 'bpf-codegen', 'units') or name.endswith('.so'):
            if name not in self.tool_keys:
                self.tool_keys[name] = key(self.tool(name))
            return self.tool_keys[name]
        return self.file(path)

    def keyed_lock(self, identity):
        path = self.path('locks', identity, '.lock')
        path.parent.mkdir(parents=True, exist_ok=True)
        return file_lock(path)

    @contextmanager
    def unit_lock(self, input_hash, pipeline):
        started = time.monotonic()
        with self.keyed_lock(key(dict(unit=input_hash, pipeline=pipeline))):
            with self.lock:
                self.counts['unit_lock_wait_seconds'] += time.monotonic()-started
            yield

    def stage_environment(self, environment, binaries):
        used = {name for path in binaries for name in self.tool(Path(path).name)['environment']}
        return {name:value for name,value in environment.items() if name in used and
                name not in ('EBPFOS_NATIVE_SOURCE_TREE', 'EBPFOS_NATIVE_BUILD_TREE')}

    def command(self, recipe, argv, *args, **kwargs):
        if recipe['kind'].startswith('lower/'):
            tools = [Path(str(argv[0])).name]
            tools += [Path(str(arg).split('=', 1)[1]).name for arg in argv
                      if str(arg).startswith('-load-pass-plugin=')]
            descriptors = {name:self.tool(name) for name in tools}
            used = {name for tool in descriptors.values() for name in tool['environment']}
            recipe = dict(recipe, binaries={name:self.identify(name) for name in descriptors}, context=self.context,
                          environment={name:value for name,value in recipe['environment'].items()
                                       if name in used and name not in (
                                           'EBPFOS_NATIVE_SOURCE_TREE', 'EBPFOS_NATIVE_BUILD_TREE')})
            if self.native is not None and 'EBPFOS_TYPE_BTF' in recipe['environment']:
                legacy = dict(recipe, environment=dict(recipe['environment'],
                              EBPFOS_TYPE_BTF=self.native_identity()))
                recipe['environment']['EBPFOS_TYPE_BTF'] = self.native_identity(recipe['inputs']['unit'])
                if self.read(key(recipe)) is None:
                    saved = self.read(key(legacy))
                    if saved is not None:
                        self.put(key(recipe), *saved)
        with self.keyed_lock(key(recipe)):
            return super().command(recipe, argv, *args, **kwargs)


def import_completed(compiled, compiler, source_root, report, limit=None,
                     legacy_cache=None, native=None, reuse_report=None):
    """Stream historical terminal receipts and blobs without invoking LLVM."""
    import resource
    import run as runner
    from tools.eval.whole_image.compile_results import CompileResults
    from runtime.link.image import pack_object
    compiled, compiler, report = map(Path, (compiled, compiler, report))
    cache = SourceCache(report, source_root, compiler=compiler)
    legacy = Cache(legacy_cache or compiled.parent/'cache', report/'legacy-records')
    legacy.writes_disabled = True
    runner.CACHE, runner.BPF_CPU, runner.FROZEN_STAGES = cache, 'v4', None
    runner.KERNEL_BUILD = report/'native-image'
    runner.KERNEL_BUILD.mkdir(parents=True, exist_ok=True)
    image = runner.KERNEL_BUILD/'vmlinux'
    image.unlink(missing_ok=True)
    image.symlink_to(Path(native or compiled.parent/'native.vmlinux').resolve())
    outcomes = CompileResults(runner, compiler, identify=cache.identify,
        checkpoint=runner.stages(compiler, None, None)[-1][0])
    packed = {}
    if reuse_report is not None:
        # An explicit migration of the same frozen compiler can reuse objects
        # already normalized by the first import rather than stripping again.
        with gzip.open(Path(reuse_report)/'cache-metrics.json.gz', 'rt') as stream:
            previous_ids = json.load(stream)['records']
        for identity in previous_ids:
            previous = cache.read(identity)
            if previous is not None and previous[0].get('kind') == 'function-compilation':
                record = previous[0]
                row = record['row']
                packed[row['input_ir_hash'], row['function'], row['compiler_stage']] = record['outputs']
    with (compiled/'compilation.partial.jsonl').open() as stream:
        rows = {row['id']:row for row in map(json.loads, stream)}
    if limit is not None:
        rows = dict(sorted(rows.items(),
                    key=lambda pair: tuple(map(int, pair[0].split('_'))))[:limit])
    with gzip.open(compiled/'cache-metrics.json.gz', 'rt') as stream:
        identities = json.load(stream)['records']
    contexts = []
    for identity in identities:
        try:
            with ZipFile(legacy.path('records', identity, '.zip')) as archive:
                record = json.loads(archive.read('record.json'))
        except FileNotFoundError:
            continue
        context = record.get('recipe', {}).get('context')
        if context is not None:
            contexts.append(context)
            break
    started, imported = time.monotonic(), set()
    extracted, input_rows = import_extractions(
        compiled, compiler, cache, legacy, contexts, retain=None)
    complete = False

    def retain(identity):
        cache.pin([identity])
        target = cache.path('blobs', identity, '.gz')
        if not target.exists():
            def copy(temporary):
                source = legacy.path('blobs', identity, '.gz')
                try:
                    os.link(source, temporary)
                except OSError:
                    shutil.copyfile(source, temporary)
            cache.atomic(target, copy)
        cache.blobs.add(identity)

    try:
        for identity in identities:
            try:
                with ZipFile(legacy.path('records', identity, '.zip')) as archive:
                    record = json.loads(archive.read('record.json'))
            except FileNotFoundError:
                continue
            context = record.get('recipe', {}).get('context')
            if context is not None and context not in contexts:
                contexts.append(context)
            if record.get('kind') != 'function-compilation':
                continue
            saved = record['row']
            index = input_rows.get((saved['input_ir_hash'], saved['function']), str(saved['id']))
            expected = rows.get(index)
            if expected is None or index in imported or saved['function'] != expected['function']:
                continue
            if saved['compiler_stage'] != expected['stage']:
                continue
            terminal = 'codegen' if saved['compiled'] else saved['compiler_stage']
            if terminal not in [stage for stage, _, _ in outcomes.stages]+['codegen']:
                continue
            unit = compiled/index/'lowered.bc'
            if unit.is_file() and record['outputs'].get('unit') != cache.file(unit):
                continue
            previous = legacy.read(identity)
            if previous is None:
                continue
            record, logs = previous
            saved = dict(saved, id=index)
            outputs = dict(record['outputs'])
            normalized = packed.get((saved['input_ir_hash'],saved['function'],saved['compiler_stage']))
            if normalized is not None and normalized.get('unit') == outputs.get('unit'):
                outputs = dict(normalized)
            else:
                normalized = None
            with cache.unit_lock(saved['input_ir_hash'], outcomes.prefixes[-1]):
                if 'unit' in outputs:
                    retain(outputs['unit'])
                if saved['compiled'] and normalized is None:
                    obj = report/'object.o'
                    try:
                        pack_object(legacy.path('blobs', outputs['object'], '.gz'),
                                    obj, compress=False)
                        outputs['object'] = cache.blob_file(obj)
                    finally:
                        obj.unlink(missing_ok=True)
                if outcomes.save(saved, None, None, logs, blob_outputs=outputs):
                    imported.add(index)
            if len(imported)%256 == 0:
                print(json.dumps(dict(imported=len(imported))), flush=True)
            if imported == rows.keys():
                break
        if limit is None:
            extracted, _ = import_extractions(compiled, compiler, cache, legacy, contexts, retain)
        complete = True
    finally:
        (report/'import.json').write_text(json.dumps(dict(
            imported=len(imported), missing=len(rows.keys()-imported), complete=complete,
            wall_seconds=time.monotonic()-started, source=str(compiled),
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024),
            indent=2)+'\n')
        legacy.close()
        cache.close(complete=complete)
        runner.CACHE = None
    print(json.dumps(dict(imported=len(imported), extraction_records=extracted)), flush=True)
    return len(imported)


def import_extractions(compiled, compiler, cache, legacy, contexts, retain):
    """Reuse complete splits identified by their recorded original invocation."""
    extracted, input_rows = 0, {}
    logs = sorted(compiled.glob('extract*.log'))
    for module, log in enumerate(logs):
        argv = json.JSONDecoder().raw_decode(log.read_text())[0]['argv']
        source = Path(argv[argv.index('--input')+1])
        options = argv[argv.index('--out')+2:]
        source_hash = cache.file(source)
        for context in contexts:
            old = key(dict(kind='source-function-units', input=source_hash,
                reader=legacy.file(compiler/'units'), context=context,
                input_name=str(source), options=options))
            previous = legacy.read(old)
            if previous is None:
                continue
            record, payload = previous
            for row in record['rows']:
                index = str(row['id'])
                actual = str(module)+'_'+index if len(logs)>1 else index
                input_rows[record['units'][index], row['function']] = actual
            if retain is None:
                extracted += 1
                break
            for value in record['units'].values():
                retain(value)
            current = key(dict(kind='source-function-units', input=source_hash,
                reader=cache.identify(compiler/'units'), context=cache.context,
                input_name=None, options=options))
            cache.put(current, record, payload)
            extracted += 1
            break
    return extracted, input_rows


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--import-completed', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--legacy-cache', type=Path)
    parser.add_argument('--native', type=Path)
    parser.add_argument('--reuse-report', type=Path,
                        help='reuse normalized blobs from the same frozen compiler import')
    parser.add_argument('--limit', type=int, help='small migration qualification sample')
    args = parser.parse_args()
    import_completed(args.import_completed, args.compiler, args.source_root, args.report, args.limit, args.legacy_cache, args.native, args.reuse_report)


if __name__ == '__main__':
    main()
