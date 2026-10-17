"""Sequential full-image single-pass replay after the first cache bootstrap."""
import copy
from contextlib import contextmanager
from functools import wraps
import gzip
import importlib
import json
from pathlib import Path
import re
import sys
import time


@contextmanager
def measured_phases(runner):
    """Time the sequential replay without changing compiler or guest inputs."""
    phases = {}
    originals = {}
    def timed(name, operation):
        @wraps(operation)
        def measured(*args, **kwargs):
            started = time.monotonic()
            try:
                return operation(*args, **kwargs)
            finally:
                phases[name] = phases.get(name, 0) + time.monotonic() - started
        return measured
    for operation, name in [('compile_all', 'compilation'),
                            ('assemble_all', 'load_preparation'),
                            ('verify_all', 'stock_verdicts'),
                            ('audit_results', 'audit')]:
        if hasattr(runner, operation):
            originals[operation] = getattr(runner, operation)
            setattr(runner, operation, timed(name, originals[operation]))
    try:
        yield phases
    finally:
        for operation, original in originals.items():
            setattr(runner, operation, original)


def timing_line(data):
    operations=data['operations']
    delta=data['delta']
    return (f'Single-pass whole-image replay of the prior `{data["plugin"]}`: {data["elapsed_seconds"]/60:.2f} minutes including reporting/audit; '
        f'compiled/admitted/closure deltas {delta["compiled"]:+d}/{delta["admitted"]:+d}/{delta["closure_complete"]:+d}; '
        f'{operations.get("stock_load_reused",0)} reused stock loads, '
        f'{operations.get("stock_load_executed",0)} new KVM loads. '
        'Raw timing: `results/wk-cache/single-pass-timing.json.gz`.')


def compact_paragraphs(text):
    """Join soft-wrapped report prose, preserving table and heading lines."""
    lines=[]
    structural=('#','|','- ','* ','>','```')
    for line in text.splitlines():
        if (line and lines and lines[-1] and
                not line.startswith(structural) and not lines[-1].startswith(structural)):
            lines[-1]+=' '+line.strip()
        else:lines.append(line)
    return '\n'.join(lines)+'\n'


def timed_status(status, data):
    text=status.replace(' Single-pass loop-rule timing queued after initial cache population.','')
    text=text.replace(' Single-plugin replay is queued.','')
    lines=compact_paragraphs(text).splitlines()
    for n,line in enumerate(lines):
        if line.startswith(('Content-addressed rerun:', 'Initial compile-cache population:', 'Initial cache population:')):
            # report.publish can inherit the previous measurement for the
            # same canonical inputs. Replace that generated annotation when
            # publishing another replay; retain all other canonical evidence.
            line=re.sub(r' Single-pass whole-image replay of the prior `[^`]+`: '
                        r'[^\n]*? Raw timing: `results/wk-cache/single-pass-timing\.json\.gz`\.',
                        '',line)
            lines[n]=line+' '+timing_line(data)
            return '\n'.join(lines)+'\n'
    return '\n'.join(lines)+'\n\n'+timing_line(data)+'\n'


def restore(build, snapshot, replacements):
    """Restore generated compiler artifacts; never copy canonical assets."""
    with gzip.open(snapshot/'identity.json.gz','rt') as f: identity=json.load(f)
    # An explicitly requested compiler tool can postdate the frozen bundle
    # (for example bpf-codegen replacing the historical llc fallback). Keep
    # the saved pass recipe, but actually restore every requested artifact.
    for name in dict.fromkeys([*identity['compiler'], *replacements]):
        if name in replacements: data=Path(replacements[name]).read_bytes()
        else:
            with gzip.open(snapshot/'compiler'/(name+'.gz'),'rb') as f:data=f.read()
        target=build/name;target.write_bytes(data);target.chmod(0o755)
    return identity['lowering_stages']


def restore_prepared(build, run, snapshot, cache):
    """Freeze the baseline's derived IR, including its generated assembly inputs."""
    with gzip.open(snapshot/'prepared-image.json.gz', 'rt') as stream:
        metadata = json.load(stream)
    if metadata['context'] != cache.context:
        raise RuntimeError('snapshot canonical inputs changed; use a fresh canonical run')
    prepared = build/'prepared/linked.bc'
    prepared.parent.mkdir(parents=True, exist_ok=True)
    prepared.write_bytes(cache.read_blob(metadata['sha256']))
    cache.count('image/prepared_snapshot', True)
    # These are derived reports, not canonical IR/BTF/image assets. They
    # describe the restored producer, rather than a fresh live catalog run.
    for name in ('prepared-image.json.gz', 'assembly-inputs.json.gz',
                 'assembly-report.json.gz', 'static-bindings.json.gz',
                 'field-bindings.json.gz'):
        path = snapshot/name
        if path.exists(): (run/name).write_bytes(path.read_bytes())
    with gzip.open(run/'prepared-snapshot.json.gz', 'wt') as stream:
        json.dump(dict(snapshot=str(snapshot), sha256=metadata['sha256'],
                       bytes=prepared.stat().st_size, restored=True), stream)
    return prepared


def pending(args, runner=None):
    # The CLI lives in __main__. Importing run again creates a different CACHE
    # and silently skips the queued replay. The default also repairs already
    # running watchers whose original caller passes only args.
    if runner is None:
        entry=sys.modules.get('__main__')
        if getattr(entry,'__file__',None) and Path(entry.__file__).resolve()==Path(__file__).with_name('run.py').resolve():
            runner=entry
        else:
            import run as runner
    run=runner
    if getattr(run, '__name__', None) == '__main__':
        # This boundary follows the completed baseline, with no live workers.
        # Adopt orchestration repairs without restarting that expensive run.
        # Explicitly transfer CACHE; a bare second import loses its snapshot.
        # Reloading run does not refresh its already imported cache module.
        importlib.reload(importlib.import_module('cache'))
        current = importlib.reload(importlib.import_module('run'))
        current.CACHE = run.CACHE
        try:
            return pending(args, current)
        finally:
            run.CACHE = current.CACHE
    from kernel_transition import pending as kernel_pending
    kernel_pending(args, run)
    marker=run.ROOT/'.build/wk-whole-kernel/single-pass-benchmark.json'
    if args.limit or run.CACHE is None:return
    if not marker.exists():
        from kernel_transition import refresh
        refresh(args, run)
        return
    baseline=run.CACHE.run
    running=marker.with_suffix('.running.json');marker.rename(running)
    request=json.loads(running.read_text())
    plugin=request['plugin'];replacement=Path(request['replacement'])
    with gzip.open(baseline/'identity.json.gz','rt') as f: identity=json.load(f)
    with gzip.open(baseline/'STATUS.md.gz','rt') as f: baseline_status=f.read()
    if run.digest(replacement)==identity['compiler'].get(plugin):
        raise RuntimeError('benchmark replacement equals baseline; no single-pass change to measure')
    replay=copy.copy(args)
    replay.watch=False;replay.publish=False;replay.resume=None;replay.resume_verification=None
    replay.compiler_snapshot=baseline;replay.plugin_replacements={plugin:replacement}
    started=time.monotonic()
    print(f'sequential single-pass benchmark: {plugin}; baseline {baseline}',flush=True)
    try:
        with measured_phases(run) as phases:
            run.run_once(replay)
    except Exception as error:
        interrupted = run.CACHE.run if run.CACHE is not None else baseline
        run.packed(interrupted/'single-pass-interrupted.json.gz',json.dumps(dict(
            complete=False,baseline=str(baseline.relative_to(run.ROOT)),plugin=plugin,
            elapsed_seconds=time.monotonic()-started,phase_seconds=phases,
            failure=dict(type=type(error).__name__,message=str(error)),
            scope='interrupted replay; no completed whole-image timing')).encode())
        running.rename(running.with_suffix('.failed.json'))
        from evidence import publish
        publish(run.ROOT/'results',[interrupted])
        raise
    elapsed=time.monotonic()-started;measured=run.CACHE.run
    with gzip.open(measured/'cache-metrics.json.gz','rt') as f: metrics=json.load(f)
    with gzip.open(measured/'summary.json.gz','rt') as f: summary=json.load(f)
    data=dict(scope='all 20965 original functions plus auxiliaries; one compiler plugin changed',
        baseline=str(baseline.relative_to(run.ROOT)),run=str(measured.relative_to(run.ROOT)),plugin=plugin,
        input=identity['input'],
        change=request.get('purpose'),delta=summary['delta'],
        baseline_plugin=identity['compiler'].get(plugin),replacement_plugin=run.digest(replacement),
        elapsed_seconds=elapsed,phase_seconds=phases,operations=metrics['operations'])
    run.packed(measured/'single-pass-timing.json.gz',json.dumps(data).encode())
    if baseline.exists():run.packed(baseline/'single-pass-timing.json.gz',json.dumps(data).encode())
    run.packed(run.ROOT/'results/wk-cache/single-pass-timing.json.gz',json.dumps(data).encode())
    from evidence import publish
    publish(run.ROOT/'results',[measured])
    # The sole whole-image controller keeps production counts on this page
    # while the diagnostic replay runs. Keep annotations published during
    # that interval instead of replacing them with the captured old page.
    current_status=run.ROOT/'experiments/wk-whole-kernel/STATUS.md'
    text=timed_status(current_status.read_text() if current_status.is_file() else baseline_status,data)
    if len(text.split())>800 or len(text.splitlines())>40:
        raise RuntimeError('benchmark completed; one-page timing publication needs report compaction')
    if baseline.exists():run.packed(baseline/'STATUS.md.gz',text.encode())
    # Keep the replay's own measured counts in STATUS.md.gz. Publish the
    # canonical report even if concurrent raw retention moved its raw copy.
    publication=measured/'canonical-publication'
    run.packed(publication/'STATUS.md.gz',text.encode())
    run.publish_status(publication)
    running.rename(running.with_suffix('.done.json'))
    print(f'single-pass whole-image benchmark seconds {elapsed:.1f}',flush=True)
    from kernel_transition import refresh
    refresh(args, run)
