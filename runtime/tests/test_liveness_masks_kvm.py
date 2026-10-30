"""Focused execution and bounds checks for heap-backed liveness masks."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest
ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_liveness_masks(request,tmp_path):
    output=request.config.getoption('--guest-results')/'liveness-masks'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();binary=tmp_path/'check'
    command=['cc','-O2','-static','-I'+str(library.parent.parent/'uapi'),
             '-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu',
             str(ROOT/'runtime/tests/liveness_masks_check.c'),str(library),
             '-lelf','-lz','-lzstd','-o',str(binary)]
    built=subprocess.run(command,capture_output=True,text=True)
    (output/'build.json').write_text(json.dumps(dict(argv=command,rc=built.returncode,
        stdout=built.stdout,stderr=built.stderr),indent=2)+'\n');built.check_returncode()
    arms=[]
    if baseline:=os.environ.get('EBPFOS_LIVENESS_MASK_BASELINE'):
        arms.append(('baseline',Path(baseline)))
    arms.append(('candidate',request.config.getoption('--kernel-image')))
    for name,image in arms:
        guest(tmp_path/name,output,image,{'check':binary},
              '/check > /output/results.csv 2> /output/check.stderr\n',name,
              memory_mib=2048,timeout_seconds=180,retire_staging=True)
        def read(file):return gzip.decompress((output/name/(file+'.gz')).read_bytes()).decode()
        assert read('launch.rc').strip()=='0',read('check.stderr')
        rows=list(csv.DictReader(io.StringIO(read('results.csv'))))
        expected={'deep_quiet','deep_logged','high_slot','cross_word_halves',
                  'reused_callee','variable_ancestor','out_of_bounds','variable_out_of_bounds'}
        assert {row['case'] for row in rows}==expected
        for row in rows:
            negative='out_of_bounds' in row['case']
            assert row['verdict']==('rejected' if negative else 'verified'),row
            if negative:
                log=read(row['case']+'.verifier')
                assert 'invalid' in log and 'stack' in log,log[-3000:]
            else:
                assert row['tier']=='0',row
                assert int(row['run_result'])=={'reused_callee':97,'variable_ancestor':49}.get(row['case'],48),row
