"""Summarise one alternating-pairs run: ratios, medians, integrity, host load."""
import argparse,csv,importlib,json,shutil,statistics as st,sys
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
        if result.exists():return json.loads(result.read_text())
        # These are returned guest data, not sources or a second build tree.
        # Running/unreturned arm directories are never copied.
        shutil.copytree(source,target,dirs_exist_ok=True)
        codes={p.name.removesuffix('.gz'):read(source/'run',p.name.removesuffix('.gz')).strip()
               for p in (source/'run').glob('*.gz')
               if p.name.endswith(('.rc.gz','-rc.gz'))}
        metrics=parse(source/'run',['nginx','redis','database'],'postgres')
        publication=json.loads(read(source,'switch-metrics.json'))['publication']
        context=json.loads((source/'contention.json').read_text())
        build=json.loads((source/'build-metrics.json').read_text())
        record=dict(arm=source.name,returncode=int(row['returncode']),
            build_seconds=build['wall_ns']/1e9,build_rc=build['returncode'],
            elf_rc=build['elf_returncode'],validation_rc=build.get('validation_returncode'),
            return_codes=codes,service_p99_ms={k:v['value'] for k,v in metrics.items() if k.endswith('.p99')},
            nginx_errors={k:v['value'] for k,v in metrics.items() if k.startswith('nginx.') and
                k.split('.')[-1] in ('connect_errors','read_errors','write_errors','timeouts','http_errors')},
            publication=None if publication is None else {k:publication.get(k) for k in
                ('loaded_programs','linked_entries','restored_entries','publication_error','restoration_error','pipeline_bugs')},
            host_load1_max=context.get('host_load1_max'),
            host_vcpu_runqueue_wait_ms=context.get('host_vcpu_runqueue_wait_ms'),raw=str(source))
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

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--raw-root',default='/workspaces/store/trees/edit-loop-native/raw/usecase-applications')
    parser.add_argument('--collect-to',type=Path)
    parser.add_argument('--job',type=int)
    args=parser.parse_args()
    if args.collect_to:collect(args.run,args.collect_to,args.job,args.raw_root)
    else:main(args.run,args.raw_root)
