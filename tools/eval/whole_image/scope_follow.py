"""Publish retained finite scope-load batches and their original outcomes.

The retired worker supervisor is preserved in
archive/tools/eval/whole_image/scope_follow.py. Current saved-batch writers
and report calculations remain here without launching workers or guests.
"""
from collections import Counter
import csv
from tools.common import json_lines, write_packed, read_packed_json


def packed(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.tmp')
    write_packed(temporary, value, parents=False)
    temporary.replace(path)


def identifiers(path):
    return {int(row['id']) for row in json_lines(path)}


def publish(option,raw,batch,saved):
    outcomes=saved/'functions.jsonl.gz'
    rows=list(json_lines(outcomes))
    summary=read_packed_json(saved/'summary.json.gz')
    classes=Counter((r.get('load_verifier_class')or r.get('load_verification')or r['verification'],
        r.get('own_body_verdict','not_checked'))for r in rows if r.get('rc')!=0)
    with(batch/'failures.csv').open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(['rank','load_failure_class','own_body_verdict','programs','whole_image'])
        writer.writerows((rank,*key,count,False)for rank,(key,count)in enumerate(classes.most_common(),1))
    (batch/'analysis.md').write_text(
        f"This finite {option} batch completes {summary['programs']} prepared roots: "
        f"{summary['own_body_admitted']} own-body admissions and {summary['complete_loads']} complete loads, "
        f"with {summary['verification']['reused']} exact verdicts reused and "
        f"{summary['verification']['fresh_verdicts']} fresh KVM records "
        f"([results CSV](results.csv), [functions CSV](functions.csv), [load failures](failures.csv)). "
        f"The saved selection, command, complete per-root records and worker output are under `{saved}`; "
        f"raw guest logs remain under `{raw/'kvm'}`. These load checks execute no source function. "
        "This is not a whole-image gain, landing order or final tier; scope_measure joins all affected outcomes with the completed baseline.\n")
    return rows,summary
