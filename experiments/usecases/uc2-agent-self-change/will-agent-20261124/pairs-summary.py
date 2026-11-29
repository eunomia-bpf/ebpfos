"""Summarise one alternating-pairs run: ratios, medians, integrity, host load."""
import argparse,csv,importlib,json,statistics as st,sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path

def main(run, raw_root='/workspaces/store/trees/edit-loop-native/raw/usecase-applications'):
    rows=list(csv.DictReader(open(Path(raw_root)/run/'windows.csv')))
    arm={(r['cycle'],r['variant']):r for r in rows}
    pairs=[]
    for c in sorted({r['cycle'] for r in rows}):
        if (c,'image') not in arm or (c,'upstream') not in arm:
            continue
        i,u=arm[(c,'image')],arm[(c,'upstream')]
        ok=(i['returncode']=='0' and u['returncode']=='0')
        pairs.append(dict(cycle=int(c),ok=ok,
            image_seconds=float(i['build_seconds']) if i['build_seconds'] else None,
            candidate_seconds=float(u['build_seconds']) if u['build_seconds'] else None,
            ratio=(float(u['build_seconds'])/float(i['build_seconds'])) if ok else None,
            delta=(float(u['build_seconds'])-float(i['build_seconds'])) if ok else None,
            host_load1=(i['host_load1_max'],u['host_load1_max']),
            integrity=all(x=='0' for x in (i['before-publication_byte_rc'],i['published_byte_rc'],
                i['before-withdraw_byte_rc'],i['after-withdraw_byte_rc'],i['pg_amcheck_rc'],
                u['before-publication_byte_rc'],u['published_byte_rc'],u['before-withdraw_byte_rc'],
                u['after-withdraw_byte_rc'],u['pg_amcheck_rc']))))
    good=[p for p in pairs if p['ok'] and p['ratio']]
    out=dict(run=run,arms=len(rows),pairs=len(pairs),valid=len(good),
        median_ratio=st.median([p['ratio'] for p in good]) if good else None,
        median_delta_seconds=st.median([p['delta'] for p in good]) if good else None,
        faster=sum(1 for p in good if p['delta']<0),
        all_rc0=all(p['ok'] for p in pairs),
        integrity_zero=all(p['integrity'] for p in pairs),
        detail=pairs)
    print(json.dumps(out,indent=1))
    return out


def collect(run,destination,job,raw_root):
    """Retain newly returned arms; never run or retry a workload."""
    root=Path(__file__).resolve().parents[4]
    sys.path.insert(0,str(root))
    read=importlib.import_module('experiments.usecases.uc1-specialized.application_cases').read
    parse=importlib.import_module('experiments.perf.attribution.applications').parse
    raw=Path(raw_root)/run
    rows=list(csv.DictReader((raw/'windows.csv').open()))
    stamp=datetime.now(timezone.utc)
    suffix=stamp.strftime('%Y%m%dT%H%M%SZ')
    destination=Path(destination)
    destination.mkdir(parents=True,exist_ok=True)
    snapshot=destination/('windows-'+suffix+'.csv')
    with snapshot.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,list(rows[0]));writer.writeheader();writer.writerows(rows)

    def retain(row):
        source=Path(row['raw']);target=destination/source.name
        result=target/'result.json'
        if result.exists():
            retained=json.loads(result.read_text())
            if retained.get('nginx_errors')and 'missing_observations'in retained:return retained
        # Full arm evidence stays in raw. Repository destinations contain
        # only the compact observations and a pointer to that evidence.
        target.mkdir(parents=True,exist_ok=True)
        codes={p.name.removesuffix('.gz'):read(source/'run',p.name.removesuffix('.gz')).strip()
               for p in (source/'run').glob('*.gz')
               if p.name.endswith(('.rc.gz','-rc.gz')) and p.name!='whiteout.rc.gz'}
        required=[source/'build-metrics.json',source/'contention.json']
        missing=[str(p)for p in required if not p.is_file()]
        if missing:
            record=dict(arm=source.name,returncode=int(row['returncode']),build_seconds=None,
                build_rc=None,child_user_seconds=None,child_system_seconds=None,
                maximum_child_rss_kib=None,elf_rc=None,validation_rc=None,return_codes=codes,
                service_p99_ms={},nginx_errors={},publication=None,host_load1_max=None,
                host_vcpu_runqueue_wait_ms=None,raw=str(source),missing_observations=missing)
            result.write_text(json.dumps(record,indent=2)+'\n');return record
        metrics=parse(source/'run',['nginx','redis','database'],'postgres')
        publication=json.loads(read(source,'switch-metrics.json'))['publication']
        context=json.loads((source/'contention.json').read_text())
        build=json.loads((source/'build-metrics.json').read_text())
        record=dict(arm=source.name,returncode=int(row['returncode']),
            build_seconds=build['wall_ns']/1e9,build_rc=build['returncode'],
            child_user_seconds=build.get('child_user_seconds'),
            child_system_seconds=build.get('child_system_seconds'),
            maximum_child_rss_kib=build.get('maximum_child_rss_kib'),
            elf_rc=build['elf_returncode'],validation_rc=build.get('validation_returncode'),
            return_codes=codes,service_p99_ms={k:v['value'] for k,v in metrics.items() if k.endswith('.p99')},
            nginx_errors=metrics['nginx.requests']['errors'],
            publication=None if publication is None else {k:publication.get(k) for k in
                ('loaded_programs','linked_entries','restored_entries','publication_error','restoration_error','pipeline_bugs')},
            host_load1_max=context.get('host_load1_max'),
            host_vcpu_runqueue_wait_ms=context.get('host_vcpu_runqueue_wait_ms'),raw=str(source),
            missing_observations=[])
        result.write_text(json.dumps(record,indent=2)+'\n')
        return record

    with ThreadPoolExecutor(max_workers=min(4,len(rows))) as workers:
        arms=list(workers.map(retain,rows))
    summary=main(run,raw_root)
    progress=dict(job=job,status='retained returned arms; full cohort decision separate',
        snapshot_utc=stamp.isoformat(),completed_arms=len(arms),pairs_complete=summary['valid'],
        arms=arms,pairs=summary['detail'],median_delta_seconds=summary['median_delta_seconds'],
        windows_source=str(snapshot),rule='case2-keep-rule.json',
        final_verdict='pending' if len(rows)<10 else 'requires completed cohort integrity/publication review')
    (destination/('progress-'+suffix+'.json')).write_text(json.dumps(progress,indent=2)+'\n')
    return progress


def finalize(snapshot,collector_job,*,dry_run=False):
    """Apply the prewritten build rule to one retained completed cohort."""
    snapshot=Path(snapshot);data=json.loads(snapshot.read_text());arms=data['arms'];pairs=data['pairs']
    integrity=all(a['returncode']==a['build_rc']==a['elf_rc']==a['validation_rc']==0
        and bool(a['return_codes']) and all(str(code)=='0'for code in a['return_codes'].values())for a in arms)
    candidates=[a for a in arms if a['arm'].endswith('-upstream')]
    publication=all(a['publication'] is not None and
        all(a['publication'].get(k)==0 for k in ('publication_error','restoration_error','pipeline_bugs'))and
        a['publication'].get('linked_entries',0)>0 and
        a['publication'].get('linked_entries')==a['publication'].get('restored_entries')for a in candidates)
    complete=len(arms)==10 and len(pairs)==5 and all(p['ok']and p['delta']is not None for p in pairs)
    median=st.median(p['delta']for p in pairs)if complete else None
    decision=dict(job=data['job'],collector_job=collector_job,arms=len(arms),pairs=len(pairs),
        decision='INCOMPLETE'if not complete else'KEEP'if median<0 and integrity and publication else'WITHDRAW',
        rule='../../case2-keep-rule.json',median_delta_seconds=median,
        median_ratio=st.median(p['ratio']for p in pairs)if complete else None,
        all_integrity_pass=integrity,all_candidate_publication_restoration_pass=publication,
        rerun=False,raw_root=str(Path(arms[0]['raw']).parent)if arms else None)
    if not dry_run:
        destination=snapshot.parent;flat=[]
        for arm in arms:
            row={k:v for k,v in arm.items()if k not in ('publication','service_p99_ms','return_codes','nginx_errors')}
            row.update(arm['service_p99_ms'],all_recorded_status_zero=bool(arm['return_codes'])and all(str(v)=='0'for v in arm['return_codes'].values()),
                nginx_timeouts=arm['nginx_errors'].get('timeouts'))
            pub=arm['publication']or{}
            row.update({k:pub.get(k)for k in ('linked_entries','restored_entries','publication_error','restoration_error','pipeline_bugs')})
            row.update({k:pub.get('loaded_programs',{}).get(k)for k in ('trusted','verified')});flat.append(row)
        for name,rows in [('arms',flat),('pairs',pairs)]:
            with (destination/(name+'.csv')).open('w',newline='')as stream:
                writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        (destination/'decision.json').write_text(json.dumps(decision,indent=2)+'\n')
    return decision

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--raw-root',default='/workspaces/store/trees/edit-loop-native/raw/usecase-applications')
    parser.add_argument('--collect-to',type=Path)
    parser.add_argument('--job',type=int)
    parser.add_argument('--finalize-from',type=Path,help='apply the existing keep rule to this retained cohort snapshot')
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.finalize_from:print(json.dumps(finalize(args.finalize_from,args.job,dry_run=args.dry_run),indent=2))
    elif args.collect_to:
        if args.dry_run:print(json.dumps(dict(run=args.run,job=args.job,
            read_after_cohort=str(Path(args.raw_root)/args.run/'windows.csv'),
            destination=str(args.collect_to),compile=False,guest=False,dry_run=True)))
        else:collect(args.run,args.collect_to,args.job,args.raw_root)
    else:main(args.run,args.raw_root)
