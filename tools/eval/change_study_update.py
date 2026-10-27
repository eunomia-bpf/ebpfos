#!/usr/bin/env python3
"""Replay the pinned stable-fix benchmark with a committed compiler revision.

The existing study does source intake, compilation, stock KVM admission and
U's effects comparison. This freezes its tools and merges into the one CSV.
"""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.componentizer.driver import command as driver_command
from tools.eval.change_study import Study, packed, read, footprint_note
from tools.eval.whole_image.scratch_space import allocated, CAP_BYTES, RESERVE_BYTES


def replace_unchanged(path, before, after):
    """Do not replace a concurrent P/U benchmark update with an older replay."""
    if path.read_bytes()not in (before,after):
        raise RuntimeError('shared benchmark changed during replay; completed raw retained for a fresh join')
    path.write_bytes(after)


def merge_effect_replay(current,before,after):
    """Rebase an effects-only join over U metadata, never over new compilation."""
    tables=[list(csv.DictReader(io.StringIO(data.decode())))for data in [current,before,after]]
    current_rows,old,new=[{row['commit']:row for row in table}for table in tables]
    if current_rows.keys()!=old.keys()or new.keys()!=old.keys():raise ValueError('effects replay changed the pinned commit cohort')
    def effect_field(key):return key.startswith(('effects_','delta_effects_','whole_fix_'))or key in ['both_direct','both_checks']
    rows=[]
    for row in tables[0]:
        key=row['commit']
        if any(row.get(field)!=value for field,value in old[key].items()if not effect_field(field)):
            raise RuntimeError('compiler/source benchmark changed during effects replay; recheck the current source pairs')
        row=dict(row,**{field:value for field,value in new[key].items()if effect_field(field)})
        for field in ['complete','allowed']:row['delta_effects_'+field]=int(row['effects_'+field])-int(current_rows[key]['effects_'+field])
        rows.append(row)
    output=io.StringIO();writer=csv.DictWriter(output,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    return output.getvalue().encode()


def effects_pairs(prior):
    """Use the exact current source bodies, including newly found inline copies."""
    pairs=[]
    with gzip.open(prior/'per-function.jsonl.gz','rt')as stream:
        for line in stream:
            item=json.loads(line);function=item['function']
            if not function.get('versions',{}).get('new',{}).get('compiled'):continue
            pair=dict(commit=item['commit'],function=function['function'])
            for version in ['old','new']:
                group=Path(function['versions'][version]['ir']).parent.name
                source=prior/item['commit']/group/(version+'-input.bc.gz')
                if not source.is_file():raise FileNotFoundError(source)
                pair[version]=dict(ir=str(source.resolve()))
            pairs.append(pair)
    return pairs


def collect_effects(out,report):
    inputs=read(out/'inputs.json.gz');before=gzip.decompress((out/'before.csv.gz').read_bytes())
    after=gzip.decompress((out/'after.csv.gz').read_bytes())
    target=report/'results.csv';current=target.read_bytes()
    if current!=after:
        if target.resolve().is_relative_to(ROOT):
            changed=subprocess.check_output(['git','diff','HEAD','--name-only','--',str(target.resolve().relative_to(ROOT))],cwd=ROOT)
            producer=Path(inputs['source_run']).parent/'after.csv.gz'
            owned=producer.exists()and gzip.decompress(producer.read_bytes())==current
            if changed and not owned:raise RuntimeError('shared benchmark has uncommitted edits; completed effects replay retained for --collect-only')
        after=merge_effect_replay(current,before,after)
    # A later U replay can resolve a sibling: do not retain old whole-fix flags.
    from tools.eval.stable_compatibility import refresh_whole_fixes
    rows=list(csv.DictReader(io.StringIO(after.decode())))
    with (out/'replay/pairs.csv').open()as stream:pairs=list(csv.DictReader(stream))
    refresh_whole_fixes(rows,pairs,out/'replay')
    output=io.StringIO();writer=csv.DictWriter(output,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
    writer.writeheader();writer.writerows(rows);after=output.getvalue().encode()
    replace_unchanged(target,current,after)
    (out/'after.csv.gz').write_bytes(gzip.compress(after))
    (report/'analysis.md').write_bytes(gzip.decompress((out/'analysis.md.gz').read_bytes()))
    refresh_status(report)
    packed(out/'collected.json.gz',dict(reader_sha256=inputs['reader_sha256'],kvm_runs=0,
        report=str(report.resolve()),table_sha256=hashlib.sha256(target.read_bytes()).hexdigest()))


def replay_effects(a,work,out,report):
    if allocated()>=CAP_BYTES-RESERVE_BYTES:raise RuntimeError('WK scratch reserve reached')
    (work/'tmp').mkdir();os.environ['TMPDIR']=str(work/'tmp');os.environ['EBPFOS_EFFECTS_CACHE']=str(work/'effects-cache')
    before=(report/'results.csv').read_bytes();(out/'before.csv.gz').write_bytes(gzip.compress(before))
    private=work/'report';private.mkdir()
    (private/'results.csv').write_bytes(before);(private/'analysis.md').write_text('[CSV](results.csv).\n')
    pairs=(read(a.effects_config)['pairs'] if getattr(a,'effects_config',None)
           else effects_pairs(a.retained_run.resolve()));config=work/'pairs.json'
    config.write_text(json.dumps(dict(pairs=pairs)))
    identities={}
    for name,source in [('reader',a.effects_reader),('host',a.effects_host)]:
        data=source.read_bytes();data=gzip.decompress(data)if source.suffix=='.gz'else data
        (out/(name+'.gz')).write_bytes(gzip.compress(data));target=work/name;target.write_bytes(data);target.chmod(0o755)
        identities[name+'_sha256']=hashlib.sha256(data).hexdigest()
    packed(out/'inputs.json.gz',dict(mode='effects_only',source_run=str(a.retained_run.resolve()),pairs=len(pairs),
        reader_source=str(a.effects_reader.resolve()),host_source=str(a.effects_host.resolve()),kvm_runs=0,**identities))
    framework=work/'source'
    with tarfile.open(out/'effects-orchestration.tar.gz','w:gz')as archive:
        from tools.componentizer.effects.contract import compiler_dependencies
        local={Path(name).resolve().relative_to(ROOT)for name in compiler_dependencies()[2]if Path(name).resolve().is_relative_to(ROOT)}
        local.update(Path('tools/componentizer/effects')/name for name in ['replay.py','contract.py','commands.json'])
        local.update(map(Path,['tools/compiler.py','tools/componentizer/driver.py']))
        for relative in sorted(local):
            target=framework/relative;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/relative,target);archive.add(target,arcname=str(relative))
        for relative in ['tools/__init__.py','tools/componentizer/__init__.py','tools/componentizer/effects/__init__.py']:
            target=framework/relative;target.write_bytes(b'');archive.add(target,arcname=relative)
    replay=work/'replay'
    argv=[sys.executable, framework/'tools/compiler.py', 'effects', 'replay','--config',config,'--reader',work/'reader','--host',work/'host','--out',replay,
        *(['--differential']if getattr(a,'differential_effects',False)else ['--memory-diagnostics'])]
    with gzip.open(out/'progress.log.gz','wb')as log:
        process=subprocess.Popen(list(map(str,argv)),cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        shutil.copyfileobj(process.stdout,log);process.wait()
    if process.returncode:raise subprocess.CalledProcessError(process.returncode,argv)
    # The shared reader writes temporary IR/JSON in its output directory.
    # Keep those on node scratch and retain only completed compressed output.
    destination=out/'replay';destination.mkdir()
    for source in replay.rglob('*'):
        if not source.is_file():continue
        target=destination/source.relative_to(replay);target.parent.mkdir(parents=True,exist_ok=True)
        if source.suffix in ['.gz','.csv']:shutil.copyfile(source,target)
        else:target.with_name(target.name+'.gz').write_bytes(gzip.compress(source.read_bytes()))
    study=Study.__new__(Study);study.args=argparse.Namespace(retained_run=a.retained_run, effects_results=destination,report=private);study.out=out
    study.import_effects()
    rows=list(csv.DictReader((private/'results.csv').open()));previous={r['commit']:r for r in csv.DictReader(io.StringIO(before.decode()))}
    for row in rows:
        row['effects_checkable']=row.get('effects_replay_checkable',row['effects_replay_complete'])
        for field in ['complete','allowed','unresolved']:
            row['effects_'+field]=row['effects_replay_'+field]
        for field in ['both_direct','both_checks']:row[field]=row['effects_replay_'+field]
        row['effects_revision']='reader-sha256:'+identities['reader_sha256']+';host-sha256:'+identities['host_sha256']
        row['delta_effects_complete']=int(row['effects_complete'])-int(previous[row['commit']]['effects_complete'])
        row['delta_effects_allowed']=int(row['effects_allowed'])-int(previous[row['commit']]['effects_allowed'])
    output=io.StringIO();writer=csv.DictWriter(output,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    (out/'after.csv.gz').write_bytes(gzip.compress(output.getvalue().encode()))
    totals={key:sum(int(row.get(key)or 0)for row in rows)for key in ['effects_replay_tested','effects_complete','effects_allowed','delta_effects_complete','delta_effects_allowed','compiled','direct_admitted','checks_admitted','verifier_reached','binding_failed','unreached_without_binding']}
    note=(f"U's retained effects reader rechecks all {totals['effects_replay_tested']} exact source pairs in the current 100-fix benchmark: "
        f"{totals['effects_complete']} checkable ({totals['delta_effects_complete']:+d}), {totals['effects_allowed']} accepted ({totals['delta_effects_allowed']:+d}). "
        f"Compiler and verifier results are preserved: {totals['compiled']} BPF emissions, {totals['direct_admitted']} direct and {totals['checks_admitted']} checked function admissions; "
        f"{totals['verifier_reached']} fixes reach the verifier, {totals['binding_failed']} have binding failures and {totals['unreached_without_binding']} have neither flag. "
        "This source-effects replay runs no guest and publishes no changed body; its reader and host binaries and exact IR are retained. "
        f"Raw `{out.relative_to(ROOT)}/`; [CSV](results.csv).\n")
    (out/'analysis.md.gz').write_bytes(gzip.compress(note.encode()));packed(out/'delta.json.gz',dict(totals,kvm_runs=0))
    if not a.prepare_only:collect_effects(out,report)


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
        for field in ['compiled','direct_admitted','checks_admitted','direct_verifier_attempted',
                      'checks_verifier_attempted','direct_extern_binding_failures','checks_extern_binding_failures',
                      'stopping_stage','direct_emitted','final_ready']:
            combined['previous_admission_'+field]=before.get(field,'')
        combined['previous_admission_raw']=combined['previous_replay_raw']
        combined.update(source_functions_added=';'.join(sorted(new_names-old_names)),
                        footprint_refresh=int(refresh_footprints))
        for field in ['compiled', 'direct_admitted', 'checks_admitted', 'direct_verifier_attempted',
                      'direct_extern_binding_failures', 'effects_complete', 'effects_allowed']:
            reference = 'effects_replay_'+field.removeprefix('effects_') if field.startswith('effects_') else field
            combined['delta_'+field] = int(row[field])-int(before.get(reference, before[field]))
        result.append(combined)
    return result


def collect(out, report):
    inputs=read(out/'inputs.json.gz')
    if inputs.get('mode')=='effects_only':return collect_effects(out,report)
    revision=inputs['revision'];replay=Path(inputs.get('source_run',out/'study'))
    baseline_bytes=gzip.decompress((out/'before.csv.gz').read_bytes())
    with gzip.open(out/'before.csv.gz','rt') as stream:previous=list(csv.DictReader(stream))
    # P's older join did not refresh the newly added emission columns. Recover
    # their exact preceding values from its retained direct/final products.
    preceding={row.get('binding_replay_raw')for row in previous}
    if len(preceding)==1 and next(iter(preceding)):
        prior_binding=Path(next(iter(preceding)))
        if (prior_binding/'verified.json.gz').exists():
            from tools.eval.change_study_bindings import join_benchmark
            previous=join_benchmark(previous,read(prior_binding/'verified.json.gz'),prior_binding)
    with gzip.open(out/'fresh.csv.gz','rt') as stream:fresh=list(csv.DictReader(stream))
    combined=merge(previous,fresh,revision,str(out.relative_to(ROOT)),inputs.get('refresh_footprints',False))
    if (replay/'frontends.json.gz').exists():
        frontends={row['commit']:row for row in read(replay/'frontends.json.gz')}
        for row in combined:row['source_footprint_note']=footprint_note(frontends[row['commit']])
    with gzip.open(replay/'per-function.jsonl.gz','rt') as stream:instances=[json.loads(line) for line in stream]
    classified=replay
    binding_path=inputs.get('binding_results')
    if not binding_path and (replay/'direct/verified.json.gz').exists():binding_path=str(replay/'direct')
    if binding_path:
        from tools.eval.change_study_bindings import join_benchmark
        binding=Path(binding_path);results=read(binding/'verified.json.gz')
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
            # The binding join compares with fresh frontend rows. These fix
            # flags must instead compare with the preceding published replay.
            prior_binding=bool(int(old['direct_extern_binding_failures']))
            prior_reached=bool(int(old['direct_verifier_attempted']))
            for field,value in dict(binding_failed=prior_binding,verifier_reached=prior_reached,
                                    unreached_without_binding=not prior_binding and not prior_reached).items():
                previous_value=old.get(field)
                row['delta_'+field]=int(row[field])-int(value if previous_value in (None,'') else previous_value)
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
    from tools.eval.stable_compatibility import refresh_whole_fixes
    known={'source_effects_equal','source_effects_within_contract','source_effects_extended','source_effects_differ'}
    pair_verdicts=[]
    for item in instances:
        function=item['function']
        if not function.get('versions',{}).get('new',{}).get('compiled'):continue
        effects=function['effects'];complete=int(effects.get('reason')in known)
        pair_verdicts.append(dict(commit=item['commit'],function=function['function'],allowed=int(effects.get('allowed',False)),
            reason=effects.get('reason','source_reader_failed'),old_complete=complete,new_complete=complete))
    refresh_whole_fixes(combined,pair_verdicts,replay)
    fields=list(dict.fromkeys(key for row in combined for key in row))
    output=io.StringIO();writer=csv.DictWriter(output,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(combined)
    if inputs.get('guard_shared_benchmark'):
        last=out/'after.csv.gz'
        if last.exists()and(report/'results.csv').read_bytes()==gzip.decompress(last.read_bytes()):baseline_bytes=gzip.decompress(last.read_bytes())
        replace_unchanged(report/'results.csv',baseline_bytes,output.getvalue().encode())
    else:(report/'results.csv').write_text(output.getvalue())
    study=Study.__new__(Study);study.args=argparse.Namespace(retained_run=classified,report=report);study.out=out
    study.classify_stages()
    packed(out/'delta.json.gz',dict(revision=revision,commits=len(combined),
        delta={key:sum(int(row[key]) for row in combined) for key in fields if key.startswith('delta_')}))
    (out/'after.csv.gz').write_bytes(gzip.compress((report/'results.csv').read_bytes()))
    refresh_status(report)


def refresh_status(report):
    if report.resolve()!=ROOT/'experiments/wk-change-study':return
    from tools.eval.whole_image.link_headline import headline
    paragraph=(report/'analysis.md').read_text().strip().replace('[CSV](results.csv)','[CSV](../wk-change-study/results.csv)')
    (ROOT/'experiments/wk-whole-kernel/STATUS.md').write_text(headline()+'\n\n'+paragraph+'\n')


def replay_state(out, work, report, **values):
    """Track this detached worker without replacing another active replay."""
    if report.resolve()!=ROOT/'experiments/wk-change-study':return
    current=ROOT/'.build/wk-change-update-current.json'
    state=json.loads(current.read_text())if current.exists()else{}
    if values.get('started_at') is None and (ROOT/state.get('raw','')).resolve()!=out:return
    if values.get('started_at') is not None:state={}
    state.update(raw=str(out.relative_to(ROOT)),scratch=str(work),**values)
    current.parent.mkdir(parents=True,exist_ok=True)
    current.write_text(json.dumps(state,indent=2)+'\n')


def supervise(a,work,out,report):
    arguments=[value for value in sys.argv[1:]if value not in ['--detach','--supervise-worker']]
    for flag,value in [('--work',work),('--out',out),('--report',report)]:
        if flag not in arguments:arguments += [flag,str(value)]
    argv=[sys.executable,str(Path(__file__).resolve()),*arguments]
    if a.detach:
        child=subprocess.Popen([*argv,'--supervise-worker'],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        packed(out/'launch.json.gz',dict(pid=child.pid,argv=argv));print(json.dumps(dict(pid=child.pid,raw=str(out))));return
    replay_state(out,work,report,pid=os.getpid(),phase='running',started_at=time.time(),
        revision=a.revision,auto_queue_on_success=a.queue_on_success)
    with gzip.open(out/'supervisor.log.gz','wb')as log:
        child=subprocess.Popen(argv,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        replay_state(out,work,report,child_pid=child.pid)
        shutil.copyfileobj(child.stdout,log);child.wait()
    packed(out/'exit.json.gz',dict(argv=argv,returncode=child.returncode))
    replay_state(out,work,report,phase='completed; publication pending'if not child.returncode else'replay stopped; raw retained',
        returncode=child.returncode,completed_at=time.time())
    if not child.returncode and a.queue_on_success and not a.prepare_only:
        refresh_status(report)
        sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
        from publication import submit
        paths=[report/'results.csv',report/'analysis.md',a.config.resolve()]
        if report.resolve()==ROOT/'experiments/wk-change-study':paths.append(ROOT/'experiments/wk-whole-kernel/STATUS.md')
        submit(ROOT,[str(path.resolve().relative_to(ROOT))for path in paths],note='WK: publish the completed stable-fix replay')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--retained-run', type=Path, required=True)
    p.add_argument('--revision', default='HEAD')
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--collect-only',action='store_true',help='rebuild the one CSV from completed compressed replay output')
    p.add_argument('--refresh-footprints',action='store_true',help='allow newly discovered image functions; never remove old targets')
    p.add_argument('--differential-effects',action='store_true',help='slice changed source IR and resolve only affected effects')
    p.add_argument('--effects-only',action='store_true',help='recheck exact retained source IR with U tools; preserve compilation and KVM results')
    p.add_argument('--effects-reader',type=Path)
    p.add_argument('--effects-config',type=Path,help='source pairs with retained declaration metadata and code/data comparison records')
    p.add_argument('--effects-host',type=Path)
    p.add_argument('--prepare-only',action='store_true',help='retain a completed effects replay for --collect-only without changing the shared benchmark')
    p.add_argument('--detach',action='store_true',help='keep the shared replay and compressed logging alive after the caller exits')
    p.add_argument('--queue-on-success',action='store_true',help='queue the completed report and headline under the WK publication interval')
    p.add_argument('--supervise-worker',action='store_true',help=argparse.SUPPRESS)
    for name in ['work', 'out', 'report']:p.add_argument('--'+name, type=Path)
    a = p.parse_args()
    if not 1 <= a.jobs <= 64:p.error('jobs must be between 1 and 64')
    if a.collect_only and not a.out:p.error('--collect-only requires --out')
    if a.effects_only and not a.collect_only and not(a.effects_reader and a.effects_host):p.error('--effects-only requires --effects-reader and --effects-host')
    if a.prepare_only and not a.effects_only:p.error('--prepare-only requires --effects-only')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    work = (a.work or Path('/var/tmp/ebpfos-wk')/('change-update-'+stamp)).resolve()
    out = (a.out or ROOT/'results'/('wk-change-update-'+stamp)).resolve()
    report = (a.report or a.config.resolve().parent).resolve()
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    if a.detach or a.supervise_worker:return supervise(a,work,out,report)
    if a.collect_only:return collect(out,report)
    if a.effects_only:return replay_effects(a,work,out,report)
    (out/'before.csv.gz').write_bytes(gzip.compress((report/'results.csv').read_bytes()))
    (out/'update-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    if allocated() >= CAP_BYTES-RESERVE_BYTES:raise RuntimeError('WK scratch reserve reached')
    (work/'tmp').mkdir(exist_ok=True);os.environ['TMPDIR']=str(work/'tmp')
    os.environ['EBPFOS_EFFECTS_CACHE']=str(work/'effects-cache')
    config = json.loads(a.config.read_text());prior = a.retained_run.resolve()
    revision = subprocess.check_output(['git', 'rev-parse', a.revision+'^{commit}'], cwd=ROOT, text=True).strip()
    snapshot = work/'source';snapshot.mkdir()
    paths = ['tools/componentizer', 'tools/ownership', 'tools/eval', 'runtime',
             'experiments/rt-live', 'experiments/wk-whole-kernel', 'tools/rt.py', 'tools/compiler.py', 'tools/kvm_guest','tools/kvm_guest.py']
    names = subprocess.check_output(['git','ls-tree','-r','--name-only',revision,'--',*paths],cwd=ROOT,text=True).splitlines()
    names = [name for name in names if (Path(name).suffix in {'.h','.cpp','.c','.py','.inc','.def','.sh'} or Path(name).name=='commands.json')]
    data = subprocess.check_output(['git', 'archive', revision, *names], cwd=ROOT)
    (out/'tool-source.tar.gz').write_bytes(gzip.compress(data))
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:archive.extractall(snapshot, filter='data')
    # Freeze the producer too: P may edit the shared intake while this run builds.
    producer=(ROOT/'tools/eval/change_study.py').read_bytes()
    from tools.componentizer.driver import stage_adapter
    with tarfile.open(out/'compiler-command-adapter.tar.gz','w:gz') as adapter:
        stage_adapter(snapshot,adapter)
    (snapshot/'tools/eval/change_study.py').write_bytes(producer)
    (snapshot/'tools/__init__.py').touch()
    (out/'study-orchestration.py.gz').write_bytes(gzip.compress(producer))
    kernel_revision = subprocess.check_output(['git', 'rev-parse', revision+':kernel'], cwd=ROOT, text=True).strip()
    headers = subprocess.check_output(['git', '-C', str(ROOT/'kernel'), 'archive', kernel_revision,
        'tools/include', 'tools/lib', 'tools/arch', 'kernel/ebpfos', 'include', 'arch/x86/include'])
    (out/'kernel-tool-headers.tar.gz').write_bytes(gzip.compress(headers))
    (snapshot/'kernel').mkdir()
    with tarfile.open(fileobj=io.BytesIO(headers)) as archive:archive.extractall(snapshot/'kernel', filter='data')
    packed(out/'inputs.json.gz', dict(revision=revision, kernel_headers=kernel_revision,
        config=config, retained_run=str(prior),canonical_inputs_copied=0,refresh_footprints=a.refresh_footprints,guard_shared_benchmark=True,
        source_orchestration_sha256=hashlib.sha256(producer).hexdigest()))
    library = Path(config['kernel_build']).resolve().parent/'source/tools/lib/bpf/libbpf.a'
    os.environ['EBPFOS_LIBBPF_ARCHIVE']=str(library)
    sys.path.insert(0, str(snapshot/'tools/eval/whole_image'))
    spec = importlib.util.spec_from_file_location('wk_change_compiler', snapshot/'tools/eval/whole_image/run.py')
    compiler = importlib.util.module_from_spec(spec);spec.loader.exec_module(compiler)
    tools = work/'compiler';tools.mkdir()
    compiler.build_all(tools, out/'compiler', a.jobs)
    source_units=config.get('source_units')
    if source_units and not Path(source_units).exists():
        reader=work/'link-units'
        subprocess.run(driver_command('component-link', 'build-link-units', reader, source_root=snapshot),check=True)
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
    argv = [sys.executable, snapshot/'tools/eval/change_study.py', '--config', replay_config_path, '--work', work/'study',
            '--out', replay, '--report', private_report, '--jobs', str(a.jobs)]
    with gzip.open(out/'study-progress.log.gz', 'wb') as log:
        process = subprocess.Popen(list(map(str,argv)), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=dict(os.environ,EBPFOS_STUDY_ROOT=str(ROOT)))
        for line in process.stdout:log.write(line);log.flush();sys.stdout.buffer.write(line);sys.stdout.buffer.flush()
        process.wait()
    if process.returncode:raise subprocess.CalledProcessError(process.returncode, argv)
    (out/'fresh.csv.gz').write_bytes(gzip.compress((private_report/'results.csv').read_bytes()))
    collect(out,report)


if __name__ == '__main__':main()
