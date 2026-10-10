"""Sequential full-image single-pass replay after the first cache bootstrap."""
import copy
import gzip
import json
from pathlib import Path
import sys
import time


def timing_line(data):
    operations=data['operations']
    delta=data['delta']
    return (f'Single-pass whole-image replay of the prior `{data["plugin"]}`: {data["elapsed_seconds"]/60:.2f} minutes including reporting/audit; '
        f'compiled/admitted/closure deltas {delta["compiled"]:+d}/{delta["admitted"]:+d}/{delta["closure_complete"]:+d}; '
        f'{operations.get("stock_load_reused",0)} reused stock loads, '
        f'{operations.get("stock_load_executed",0)} new KVM loads. '
        'Raw timing: `results/wk-cache/single-pass-timing.json.gz`.')


def timed_status(status, data):
    text=status.replace(' Single-pass loop-rule timing queued after initial cache population.','')
    lines=text.splitlines()
    for n,line in enumerate(lines):
        if line.startswith(('Content-addressed rerun:', 'Initial compile-cache population:')):
            lines[n]=line+' '+timing_line(data)
            return '\n'.join(lines)+'\n'
    return text+'\n'+timing_line(data)+'\n'


def restore(build, snapshot, replacements):
    """Restore generated compiler artifacts; never copy canonical assets."""
    with gzip.open(snapshot/'identity.json.gz','rt') as f: identity=json.load(f)
    for name in identity['compiler']:
        if name in replacements: data=Path(replacements[name]).read_bytes()
        else:
            with gzip.open(snapshot/'compiler'/(name+'.gz'),'rb') as f:data=f.read()
        target=build/name;target.write_bytes(data);target.chmod(0o755)
    return identity['lowering_stages']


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
    marker=run.ROOT/'.build/wk-whole-kernel/single-pass-benchmark.json'
    if args.limit or run.CACHE is None or not marker.exists():return
    baseline=run.CACHE.run
    running=marker.with_suffix('.running.json');marker.rename(running)
    request=json.loads(running.read_text())
    plugin=request['plugin'];replacement=Path(request['replacement'])
    with gzip.open(baseline/'identity.json.gz','rt') as f: identity=json.load(f)
    with gzip.open(baseline/'STATUS.md.gz','rt') as f: baseline_status=f.read()
    if run.digest(replacement)==identity['compiler'][plugin]:
        raise RuntimeError('benchmark replacement equals baseline; no single-pass change to measure')
    replay=copy.copy(args)
    replay.watch=False;replay.publish=False;replay.resume=None;replay.resume_verification=None
    replay.compiler_snapshot=baseline;replay.plugin_replacements={plugin:replacement}
    started=time.monotonic()
    print(f'sequential single-pass benchmark: {plugin}; baseline {baseline}',flush=True)
    run.run_once(replay)
    elapsed=time.monotonic()-started;measured=run.CACHE.run
    with gzip.open(measured/'cache-metrics.json.gz','rt') as f: metrics=json.load(f)
    with gzip.open(measured/'summary.json.gz','rt') as f: summary=json.load(f)
    data=dict(scope='all 20965 original functions plus auxiliaries; one compiler plugin changed',
        baseline=str(baseline.relative_to(run.ROOT)),run=str(measured.relative_to(run.ROOT)),plugin=plugin,
        input=identity['input'],
        change=request.get('purpose'),delta=summary['delta'],
        baseline_plugin=identity['compiler'][plugin],replacement_plugin=run.digest(replacement),
        elapsed_seconds=elapsed,operations=metrics['operations'])
    run.packed(measured/'single-pass-timing.json.gz',json.dumps(data).encode())
    if baseline.exists():run.packed(baseline/'single-pass-timing.json.gz',json.dumps(data).encode())
    run.packed(run.ROOT/'results/wk-cache/single-pass-timing.json.gz',json.dumps(data).encode())
    text=timed_status(baseline_status,data)
    if len(text.split())>800 or len(text.splitlines())>40:
        raise RuntimeError('benchmark completed; one-page timing publication needs report compaction')
    if baseline.exists():run.packed(baseline/'STATUS.md.gz',text.encode())
    # Keep the replay's own measured counts in STATUS.md.gz. Publish the
    # captured canonical report even if concurrent raw retention moved it.
    publication=measured/'canonical-publication'
    run.packed(publication/'STATUS.md.gz',text.encode())
    run.publish_status(publication)
    running.rename(running.with_suffix('.done.json'))
    print(f'single-pass whole-image benchmark seconds {elapsed:.1f}',flush=True)
