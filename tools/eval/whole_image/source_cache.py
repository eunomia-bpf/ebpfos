"""Durable per-unit/stage compilation reuse, enabled explicitly during qualification."""
import hashlib
import json
import sys
import time
from contextlib import contextmanager
from pathlib import Path

from tools.common import file_lock
sys.path.insert(0, str(Path(__file__).parent))
from cache import Cache, key
from tools.toolchain.source_keys import SourceKeys

ROOT = Path('/workspaces/store/source-units')


class SourceCache(Cache):
    def __init__(self, run, source_root, *, root=ROOT, work=None, compiler=None):
        super().__init__(root, run)
        self.sources = SourceKeys(source_root, self, work)
        manifest = Path(compiler)/'source-keys.json' if compiler is not None else None
        self.tool_sources = (json.loads(manifest.read_text())
                             if manifest is not None and manifest.is_file() else {})
        self.context = dict(llvm_version=self.sources.version)
        self.command_outputs = True

    def file_content(self, path):
        with Path(path).open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()

    def store_output(self, path):
        return self.blob_file(path)

    def tool(self, name):
        return self.tool_sources[name] if name in self.tool_sources else self.sources.tool(name)

    def identify(self, path):
        name = Path(path).name
        if name in ('opt-18', 'llc-18', 'bpf-codegen', 'units') or name.endswith('.so'):
            return key(self.tool(name))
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

    def command(self, recipe, argv, *args, **kwargs):
        if recipe['kind'].startswith('lower/'):
            tools = [Path(str(argv[0])).name]
            tools += [Path(str(arg).split('=', 1)[1]).name for arg in argv
                      if str(arg).startswith('-load-pass-plugin=')]
            descriptors = {name:self.tool(name) for name in tools}
            used = {name for tool in descriptors.values() for name in tool['environment']}
            recipe = dict(recipe, binaries={name:key(value) for name,value in descriptors.items()}, context=self.context,
                          environment={name:value for name,value in recipe['environment'].items()
                                       if name in used})
        with self.keyed_lock(key(recipe)):
            return super().command(recipe, argv, *args, **kwargs)


def import_completed(compiled, compiler, source_root, report, limit=None):
    """Stream completed Source records; do not invoke opt or code generation."""
    import resource
    import json
    import time
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    import run as runner
    from tools.eval.whole_image.compile_results import CompileResults
    compiled, compiler, report = map(Path, (compiled, compiler, report))
    cache = SourceCache(report, source_root)
    runner.CACHE, runner.BPF_CPU = cache, 'v4'
    runner.KERNEL_BUILD, runner.FROZEN_STAGES = compiled/'native-image', None
    outcomes = CompileResults(runner, compiler, identify=cache.identify)
    started, imported, missing = time.monotonic(), 0, 0
    complete = False
    try:
        with (compiled/'compilation.partial.jsonl').open() as stream:
            for index, line in enumerate(stream):
                if limit is not None and index >= limit:
                    break
                row = json.loads(line)
                folder = compiled/row['id']
                source = folder/'source.bc'
                unit, obj = folder/'lowered.bc', folder/'program.o'
                if not source.exists() or (row['stage'] == 'compiled' and not obj.exists()):
                    missing += 1
                    continue
                input_hash = cache.file(source)
                with cache.unit_lock(input_hash, outcomes.prefixes[-1]):
                    terminal = 'codegen' if row['stage'] == 'compiled' else row['stage']
                    names = [stage for stage, _, _ in outcomes.stages]+['codegen']
                    if terminal not in names:
                        missing += 1
                        continue
                    logs = {name+'.gz': (folder/'logs'/(name+'.gz')).read_bytes()
                            for name in names[:names.index(terminal)+1]}
                    saved = dict(id=row['id'], function=row['function'],
                        compiled=row['stage']=='compiled', compiler_stage=row['stage'],
                        compiler_message=row['error'], instructions=None, admitted=False,
                        verification='pending', shared_state_external=True,
                        input_ir_hash=input_hash)
                    if outcomes.save(saved, obj if saved['compiled'] else None,
                            unit if unit.exists() else None, logs, from_files=True):
                        imported += 1
                if (imported+missing)%256 == 0:
                    print(json.dumps(dict(imported=imported, missing=missing)), flush=True)
        complete = True
    finally:
        report.mkdir(parents=True, exist_ok=True)
        (report/'import.json').write_text(json.dumps(dict(
            imported=imported, missing=missing, complete=complete,
            wall_seconds=time.monotonic()-started, source=str(compiled),
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024), indent=2)+'\n')
        cache.close(complete=complete)
        runner.CACHE = None
    return imported


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--import-completed', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--limit', type=int, help='small migration qualification sample')
    args = parser.parse_args()
    import_completed(args.import_completed, args.compiler, args.source_root, args.report, args.limit)


if __name__ == '__main__':
    main()
