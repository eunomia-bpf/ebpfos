"""Read saved synthetic C-interface fixture outcomes.

The retired fixture builder/guest launcher is preserved in
archive/tools/eval/whole_image/scope_fixture.py. The underlying C fixtures
and their historical evidence retain their original paths.
"""
import csv
import gzip
import io
import json
from tools.common import write_packed


def result(raw,rejection=None,expect_mismatch=False):
    output=raw/'C-fixture'
    module=int(gzip.decompress((output/'module.rc.gz').read_bytes()))
    if module:raise RuntimeError('fixture module failed: '+str(module))
    log=gzip.decompress((output/'verifier.log.gz').read_bytes())
    if rejection:
        module=int(gzip.decompress((output/'module.rc.gz').read_bytes()))
        load=int(gzip.decompress((output/'load.rc.gz').read_bytes()))
        words=[b'trusted',b'referenced']if rejection=='owner'else[b'not allowed']
        if module or load!=5 or b'BEGIN PROG LOAD LOG'not in log or not any(word in log for word in words):
            raise RuntimeError('expected '+rejection+' rejection not established')
        summary=dict(scope='synthetic C interface negative control',module_rc=module,load_rc=load,
            expected_rejection=rejection,executed_callbacks=0,whole_image_admission_gain_measured=False)
        write_packed(raw/'summary.json.gz', summary, parents=False, mtime=0)
        print(json.dumps(summary),flush=True);return
    for label in ['module','load']:
        code=int(gzip.decompress((output/(label+'.rc.gz')).read_bytes()))
        if code!=(1 if label=='load'and expect_mismatch else 0):
            raise RuntimeError('fixture '+label+' failed: '+str(code))
    if b'Error loading .BTF' in log:raise RuntimeError('fixture BTF was rejected')
    rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/'verdict.csv.gz').read_bytes()).decode())))
    if len(rows)!=1:raise RuntimeError('missing fixture observation')
    observed={k:int(v)for k,v in rows[0].items()}
    matches=observed==dict(calls=2048,mismatches=0,actual=1031,expected=1031,retval=0)
    counterexample=observed['calls']==2048 and observed['mismatches']>0 and observed['actual']==observed['expected']==1031 and observed['retval']==0
    if not(counterexample if expect_mismatch else matches):
        raise RuntimeError('fixture comparison failed: '+str(observed))
    summary=dict(scope='synthetic C field-call fixture; no Linux admission gain',module_rc=0,
        load_rc=0,loader_rc=1 if expect_mismatch else 0,BTF_loaded=True,expected_mismatch=expect_mismatch,**observed)
    write_packed(raw/'summary.json.gz', summary, parents=False, mtime=0)
    print(json.dumps(summary),flush=True)
