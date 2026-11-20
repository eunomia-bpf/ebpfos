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
    load=int(gzip.decompress((output/'load.rc.gz').read_bytes()))
    log=gzip.decompress((output/'verifier.log.gz').read_bytes())
    summary=dict(scope='saved synthetic C interface observations; no Linux admission gain',
        module_rc=module,load_rc=load,loader_rc=load,BTF_loaded=None,
        BTF_error_observed=b'Error loading .BTF' in log,
        expected_rejection=rejection,expected_mismatch=expect_mismatch,
        whole_image_admission_gain_measured=False)
    verdict=output/'verdict.csv.gz'
    rows=(list(csv.DictReader(io.StringIO(gzip.decompress(verdict.read_bytes()).decode())))
          if verdict.is_file() else [])
    observed=[{key:int(value) for key,value in row.items()} for row in rows]
    summary['observations']=observed
    if len(observed)==1:summary.update(observed[0])
    write_packed(raw/'summary.json.gz',summary,parents=False,mtime=0)
    print(json.dumps(summary),flush=True)
    return summary
