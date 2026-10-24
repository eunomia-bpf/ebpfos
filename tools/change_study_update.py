#!/usr/bin/env python3
"""Replay the pinned stable-fix benchmark with a committed compiler revision.

The existing study does source intake, compilation, stock KVM admission and
U's effects comparison. This freezes its tools and merges into the one CSV.
"""
import argparse
import csv
import gzip
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.change_study import Study, packed, read
from tools.whole_image.scratch_space import allocated, CAP_BYTES, RESERVE_BYTES


def merge(previous, fresh, revision, raw):
    old = {row['commit']: row for row in previous}
    if len(old) != len(previous) or {row['commit'] for row in fresh} != old.keys() or len(fresh) != len(old):
        raise ValueError('replay changed the pinned commit cohort')
    result = []
    for row in fresh:
        before = old[row['commit']]
        for field in ['parent', 'upstream', 'functions', 'patch_application']:
            if row[field] != before[field]:raise ValueError('replay changed the source cut: '+row['commit']+' '+field)
        combined = dict(before, **row, compiler_revision=revision, effects_revision=revision,
                        latest_replay_raw=str(raw), previous_replay_raw=before.get('latest_replay_raw', before.get('raw', '')))
        for field in ['compiled', 'direct_admitted', 'checks_admitted', 'direct_verifier_attempted',
                      'direct_extern_binding_failures', 'effects_complete', 'effects_allowed']:
            reference = 'effects_replay_'+field.removeprefix('effects_') if field.startswith('effects_') else field
            combined['delta_'+field] = int(row[field])-int(before.get(reference, before[field]))
        result.append(combined)
    return result


def collect(out, report):
    revision = read(out/'inputs.json.gz')['revision'];replay=out/'study'
    with gzip.open(out/'before.csv.gz','rt') as stream:previous=list(csv.DictReader(stream))
    with gzip.open(out/'fresh.csv.gz','rt') as stream:fresh=list(csv.DictReader(stream))
    combined=merge(previous,fresh,revision,str(out.relative_to(ROOT)))
    with gzip.open(replay/'per-function.jsonl.gz','rt') as stream:instances=[json.loads(line) for line in stream]
    for row in combined:
        members=[item for item in instances if item['commit']==row['commit'] and
                 item['function']['versions'].get('new',{}).get('compiled')]
        reasons={}
        for item in members:
            reason=item['function']['effects'].get('reason','');reasons[reason]=reasons.get(reason,0)+1
        row.update(effects_replay_tested=len(members),effects_replay_complete=row['effects_complete'],
            effects_replay_allowed=row['effects_allowed'],effects_replay_unresolved=row['effects_unresolved'],
            effects_replay_both_direct=row['both_direct'],effects_replay_both_checks=row['both_checks'],
            effects_replay_reasons=json.dumps(reasons,separators=(',',':')),effects_replay_raw=str(replay.relative_to(ROOT)))
    fields=list(dict.fromkeys(key for row in combined for key in row))
    with (report/'results.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(combined)
    study=Study.__new__(Study);study.args=argparse.Namespace(retained_run=replay,report=report);study.out=out
    study.classify_stages()
    packed(out/'delta.json.gz',dict(revision=revision,commits=len(combined),
        delta={key:sum(int(row[key]) for row in combined) for key in fields if key.startswith('delta_')}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--retained-run', type=Path, required=True)
    p.add_argument('--revision', default='HEAD')
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--collect-only',action='store_true',help='rebuild the one CSV from completed compressed replay output')
    for name in ['work', 'out', 'report']:p.add_argument('--'+name, type=Path)
    a = p.parse_args()
    if not 1 <= a.jobs <= 64:p.error('jobs must be between 1 and 64')
    if a.collect_only and not a.out:p.error('--collect-only requires --out')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    work = (a.work or Path('/var/tmp/ebpfos-wk')/('change-update-'+stamp)).resolve()
    out = (a.out or ROOT/'results'/('wk-change-update-'+stamp)).resolve()
    report = (a.report or a.config.resolve().parent).resolve()
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    if a.collect_only:return collect(out,report)
    (out/'before.csv.gz').write_bytes(gzip.compress((report/'results.csv').read_bytes()))
    (out/'update-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    if allocated() >= CAP_BYTES-RESERVE_BYTES:raise RuntimeError('WK scratch reserve reached')
    (work/'tmp').mkdir(exist_ok=True);os.environ['TMPDIR']=str(work/'tmp')
    os.environ['EBPFOS_EFFECTS_CACHE']=str(work/'effects-cache')
    config = json.loads(a.config.read_text());prior = a.retained_run.resolve()
    revision = subprocess.check_output(['git', 'rev-parse', a.revision+'^{commit}'], cwd=ROOT, text=True).strip()
    snapshot = work/'source';snapshot.mkdir()
    paths = ['tools/componentizer', 'tools/ownership', 'tools/whole_image', 'runtime',
             'experiments/rt-live', 'experiments/wk-whole-kernel', 'tools/rt.py', 'tools/kvm_guest.py']
    names = subprocess.check_output(['git','ls-tree','-r','--name-only',revision,'--',*paths],cwd=ROOT,text=True).splitlines()
    names = [name for name in names if Path(name).suffix in {'.h','.cpp','.c','.py','.inc','.def','.sh'}]
    data = subprocess.check_output(['git', 'archive', revision, *names], cwd=ROOT)
    (out/'tool-source.tar.gz').write_bytes(gzip.compress(data))
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:archive.extractall(snapshot, filter='data')
    kernel_revision = subprocess.check_output(['git', 'rev-parse', revision+':kernel'], cwd=ROOT, text=True).strip()
    headers = subprocess.check_output(['git', '-C', str(ROOT/'kernel'), 'archive', kernel_revision,
        'tools/include', 'tools/lib', 'tools/arch', 'kernel/ebpfos', 'include', 'arch/x86/include'])
    (out/'kernel-tool-headers.tar.gz').write_bytes(gzip.compress(headers))
    (snapshot/'kernel').mkdir()
    with tarfile.open(fileobj=io.BytesIO(headers)) as archive:archive.extractall(snapshot/'kernel', filter='data')
    packed(out/'inputs.json.gz', dict(revision=revision, kernel_headers=kernel_revision,
        config=config, retained_run=str(prior), canonical_inputs_copied=0))
    library = Path(config['kernel_build']).resolve().parent/'source/tools/lib/bpf/libbpf.a'
    os.environ['EBPFOS_LIBBPF_ARCHIVE']=str(library)
    sys.path.insert(0, str(snapshot/'experiments/wk-whole-kernel'))
    spec = importlib.util.spec_from_file_location('wk_change_compiler', snapshot/'experiments/wk-whole-kernel/run.py')
    compiler = importlib.util.module_from_spec(spec);spec.loader.exec_module(compiler)
    tools = work/'compiler';tools.mkdir()
    compiler.build_all(tools, out/'compiler', a.jobs)
    # Original Linux inputs remain borrowed, including unchanged inline bodies.
    original_tools = Path(config['compiler_tools']).resolve()
    if (original_tools/'inputs').exists():(tools/'inputs').symlink_to(original_tools/'inputs', target_is_directory=True)
    replay_config = dict(config, compiler_tools=str(tools), tool_source_root=str(snapshot), source_revision=revision,
                         callee_replay=False, native_versions=False)
    replay_config.pop('historical_context', None)
    for key in ['kernel_build', 'history', 'source_names']:replay_config[key]=str(Path(config[key]).resolve())
    replay_config_path = work/'config.json';replay_config_path.write_text(json.dumps(replay_config, indent=2)+'\n')
    replay = out/'study';replay.mkdir()
    (replay/'selected.json.gz').write_bytes((prior/'selected.json.gz').read_bytes())
    private_report = work/'report';private_report.mkdir()
    argv = [sys.executable, ROOT/'tools/change_study.py', '--config', replay_config_path, '--work', work/'study',
            '--out', replay, '--report', private_report, '--jobs', str(a.jobs)]
    with gzip.open(out/'study-progress.log.gz', 'wb') as log:
        process = subprocess.Popen(list(map(str,argv)), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in process.stdout:log.write(line);log.flush();sys.stdout.buffer.write(line);sys.stdout.buffer.flush()
        process.wait()
    if process.returncode:raise subprocess.CalledProcessError(process.returncode, argv)
    (out/'fresh.csv.gz').write_bytes(gzip.compress((private_report/'results.csv').read_bytes()))
    collect(out,report)


if __name__ == '__main__':main()
