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


def restore_prepared(build, run, snapshot):
    """Freeze the baseline's derived IR, including its generated assembly inputs."""
    with gzip.open(snapshot/'prepared-image.json.gz', 'rt') as stream:
        metadata = json.load(stream)
    prepared = build/'prepared/linked.bc'
    prepared.parent.mkdir(parents=True, exist_ok=True)
    prepared.symlink_to(Path(metadata['path']).resolve())
    # These are derived reports, not canonical IR/BTF/image assets. They
    # describe the restored producer, rather than a fresh live catalog run.
    for name in ('prepared-image.json.gz', 'assembly-inputs.json.gz',
                 'assembly-report.json.gz', 'static-bindings.json.gz',
                 'field-bindings.json.gz'):
        path = snapshot/name
        if path.exists(): (run/name).write_bytes(path.read_bytes())
    with gzip.open(run/'prepared-snapshot.json.gz', 'wt') as stream:
        json.dump(dict(snapshot=str(snapshot), path=metadata['path'],
                       bytes=prepared.stat().st_size, restored=True), stream)
    return prepared
