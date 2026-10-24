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
import shutil
from pathlib import Path
import subprocess
import sys
import tarfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.change_study import Study, packed, read, footprint_note
from tools.whole_image.scratch_space import allocated, CAP_BYTES, RESERVE_BYTES


def restore_verification(snapshot,work):
    """Restore one archived registered-import guest; borrow canonical inputs."""
    work.mkdir(parents=True,exist_ok=True)
    for key,name in [('btf','vmlinux'),('image','bzImage')]:
        source=Path(snapshot[key]).resolve()
        with gzip.open(source,'rb')as inp,(work/name).open('wb')as out:shutil.copyfileobj(inp,out)
    native_set=str(Path(snapshot['native_set']).resolve())
    return dict(verification_btf=str(work/'vmlinux'),verification_image=str(work/'bzImage'),
        native_set=native_set,native_registry=native_set,source_btf=str(Path(snapshot['source_btf']).resolve()))


def merge(previous, fresh, revision, raw, refresh_footprints=False):
    old = {row['commit']: row for row in previous}
    if len(old) != len(previous) or {row['commit'] for row in fresh} != old.keys() or len(fresh) != len(old):
        raise ValueError('replay changed the pinned commit cohort')
    result = []
    for row in fresh:
        before = old[row['commit']]
        for field in ['parent', 'upstream', 'patch_application']:
            if row[field] != before[field]:raise ValueError('replay changed the source cut: '+row['commit']+' '+field)
        old_names=set(filter(None,before['functions'].split(';')));new_names=set(filter(None,row['functions'].split(';')))
        if old_names != new_names and (not refresh_footprints or old_names-new_names):
            raise ValueError('replay changed the source cut: '+row['commit']+' functions')
        combined = dict(before, **row, compiler_revision=revision, effects_revision=revision,
                        latest_replay_raw=str(raw), previous_replay_raw=before.get('binding_replay_raw') or before.get('latest_replay_raw', before.get('raw', '')))
        combined.update(source_functions_added=';'.join(sorted(new_names-old_names)),
                        footprint_refresh=int(refresh_footprints))
        for field in ['compiled', 'direct_admitted', 'checks_admitted', 'direct_verifier_attempted',
                      'direct_extern_binding_failures', 'effects_complete', 'effects_allowed']:
            reference = 'effects_replay_'+field.removeprefix('effects_') if field.startswith('effects_') else field
            combined['delta_'+field] = int(row[field])-int(before.get(reference, before[field]))
        result.append(combined)
    return result


def collect(out, report):
    inputs=read(out/'inputs.json.gz');revision=inputs['revision'];replay=Path(inputs.get('source_run',out/'study'))
    with gzip.open(out/'before.csv.gz','rt') as stream:previous=list(csv.DictReader(stream))
    with gzip.open(out/'fresh.csv.gz','rt') as stream:fresh=list(csv.DictReader(stream))
    combined=merge(previous,fresh,revision,str(out.relative_to(ROOT)),inputs.get('refresh_footprints',False))
    if (replay/'frontends.json.gz').exists():
        frontends={row['commit']:row for row in read(replay/'frontends.json.gz')}
        for row in combined:row['source_footprint_note']=footprint_note(frontends[row['commit']])
    with gzip.open(replay/'per-function.jsonl.gz','rt') as stream:instances=[json.loads(line) for line in stream]
    classified=replay
    if inputs.get('binding_results'):
        from tools.change_study_bindings import join_benchmark
        binding=Path(inputs['binding_results']);results=read(binding/'verified.json.gz')
        combined=join_benchmark(combined,results,binding)
        direct_path=binding/'direct-verified.json.gz'
        direct=read(direct_path)if direct_path.exists()else results
        checked_path=binding/'checked-retry/verified.json.gz'
        checked=read(checked_path)if checked_path.exists()else[]
        direct={str(row['id']):row for row in direct};checked={str(row['id']):row for row in checked}
        classified=out/'classified';classified.mkdir(exist_ok=True)
        with gzip.open(classified/'per-function.jsonl.gz','wt')as stream:
            for item in instances:
                key=str(item['function']['id']);item=dict(item,direct=direct[key],checked=checked.get(key,{}))
                if item['function']['function']!=item['direct']['function']:raise ValueError('binding replay changed a function identity')
                stream.write(json.dumps(item)+'\n')
        before={row['commit']:row for row in previous}
        for row in combined:
            old=before[row['commit']]
            for field in ['compiled','direct_admitted','checks_admitted','direct_verifier_attempted','direct_extern_binding_failures']:
                row['delta_'+field]=int(row[field])-int(old[field])
            if inputs.get('compiler_identity'):row['compiler_revision']=inputs['compiler_identity']
            row['effects_revision']=inputs.get('effects_revision',revision)
            if inputs.get('footprint_reader_sha256'):row['footprint_reader_sha256']=inputs['footprint_reader_sha256']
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
    study=Study.__new__(Study);study.args=argparse.Namespace(retained_run=classified,report=report);study.out=out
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
    p.add_argument('--refresh-footprints',action='store_true',help='allow newly discovered image functions; never remove old targets')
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
        config=config, retained_run=str(prior),canonical_inputs_copied=0,refresh_footprints=a.refresh_footprints))
    library = Path(config['kernel_build']).resolve().parent/'source/tools/lib/bpf/libbpf.a'
    os.environ['EBPFOS_LIBBPF_ARCHIVE']=str(library)
    sys.path.insert(0, str(snapshot/'experiments/wk-whole-kernel'))
    spec = importlib.util.spec_from_file_location('wk_change_compiler', snapshot/'experiments/wk-whole-kernel/run.py')
    compiler = importlib.util.module_from_spec(spec);spec.loader.exec_module(compiler)
    tools = work/'compiler';tools.mkdir()
    compiler.build_all(tools, out/'compiler', a.jobs)
    source_units=config.get('source_units')
    if source_units and not Path(source_units).exists():
        reader=work/'link-units'
        subprocess.run(['sh',str(snapshot/'tools/componentizer/component_link/build-link-units.sh'),str(reader)],check=True)
        units=out/'source-units.json.gz'
        argv=[str(reader),config['source_units_ir'],str(Path(config['kernel_build']).resolve()/'vmlinux')]
        process=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        with gzip.open(units,'wb')as stream:
            shutil.copyfileobj(process.stdout,stream)
        error=process.stderr.read();process.wait()
        (out/'source-units.log.gz').write_bytes(gzip.compress(error))
        if process.returncode:raise subprocess.CalledProcessError(process.returncode,argv)
        source_units=str(units)
    # Original Linux inputs remain borrowed, including unchanged inline bodies.
    original_tools = Path(config['compiler_tools']).resolve()
    if (original_tools/'inputs').exists():(tools/'inputs').symlink_to(original_tools/'inputs', target_is_directory=True)
    replay_config = dict(config, compiler_tools=str(tools), tool_source_root=str(snapshot), source_revision=revision,
                         callee_replay=False, native_versions=False)
    if source_units:replay_config['source_units']=source_units
    if config.get('verification_snapshot'):
        replay_config.update(restore_verification(config['verification_snapshot'],work/'verification'))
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
