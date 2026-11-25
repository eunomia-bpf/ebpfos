"""Summarise one alternating-pairs run: ratios, medians, integrity, host load."""
import csv,json,statistics as st,sys
from pathlib import Path

def main(run, raw_root='/workspaces/store/trees/edit-loop-native/raw/usecase-applications'):
    rows=list(csv.DictReader(open(Path(raw_root)/run/'windows.csv')))
    arm={(r['cycle'],r['variant']):r for r in rows}
    pairs=[]
    for c in sorted({r['cycle'] for r in rows}):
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

if __name__=='__main__':
    main(sys.argv[1])
