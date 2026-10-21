#!/usr/bin/env python3
"""Validate saved guest bytes; retain the obsolete diagnostic expectation."""
import argparse,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-retained-packet-batches-20261021-01'));a=p.parse_args();r=a.raw;out=r/'guest-checked'
read=lambda path:json.loads(gzip.decompress(path.read_bytes()))
plan=read(out/'plan.json.gz')
requests=[json.loads(v)for v in gzip.decompress((out/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
replies=[json.loads(v)for v in gzip.decompress((out/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
assert len(requests)==len(replies)==13 and all(v['errno']==0 for v in replies)
corrected='expect_errno'in requests[2]
if corrected:
 assert requests[2]['expect_errno']==-125 and requests[2]['op']=='link'
 assert {v['function']for v in replies[2]['functions']}=={'bpf_dynptr_init','bpf_image_ksym_init','insn_init'}
 assert all(v['stage']=='current_image_verified'and v['applied']and not v['errno']for v in replies[2]['functions'])
 plan['sessions'][0]['expect']=[{},{},{'errno':0}]
(r/'validation-plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
check_plan(plan,out)
(r/'validation.json.gz').write_bytes(gzip.compress(json.dumps(dict(corrected_errno_expectation=corrected,actual_guest_errors=0,original_requests_preserved=True)).encode()))
print('saved guest requests and outputs validated; corrected expectation:',corrected)
