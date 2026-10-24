#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build the C++ result-ABI observer and its libbpf execution runner."""
from pathlib import Path
import argparse,json,subprocess
ROOT=Path(__file__).resolve().parents[3]

def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--out',required=True,type=Path);p.add_argument('--libbpf',type=Path,default=ROOT/'.build/rt-distinct-components-image-20261018-01/policy-selection/workload/build-inputs/libbpf.a');args=p.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);source=ROOT/'tools/componentizer/component_link'
    text=(source/'test_pointer_graph_fixture.cpp').read_text();end=text.rfind('}');assert end>=0
    helper=out/'graph_fixture_main.cpp';helper.write_text(text[:end]+'  return 0;\n'+text[end:])
    runner=(source/'test_pointer_graph_runner.cpp').read_text()
    # Level 2 filled a 16 MB trace and returned ENOSPC after function safety.
    # Level 1 preserves errors and final statistics without changing admission.
    assert runner.count('kernel_log_level=2')==runner.count('set_log_level(program,2)')==1
    runner=runner.replace('kernel_log_level=2','kernel_log_level=1').replace('set_log_level(program,2)','set_log_level(program,1)');runtime=out/'success-log-runner.cpp';runtime.write_text(runner)
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'],text=True).split()
    commands=[['clang++-18','-O1',*flags,'-std=c++17','-Dmain=graphFixtureMain','-c',str(helper),'-o',str(out/'graph-fixture.o')],['clang++-18','-O1',*flags,'-std=c++17',str(source/'test_finite_data_result_fixture.cpp'),str(out/'graph-fixture.o'),'-o',str(out/'symbol-fixture')],['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),str(runtime),str(args.libbpf),'-lelf','-lz','-lzstd','-o',str(out/'graph-runner')]]
    (out/'commands.json').write_text(json.dumps(commands,indent=2))
    for i,command in enumerate(commands):
        with(out/('build-'+str(i)+'.log')).open('w')as f:subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,check=True)
    print(out/'symbol-fixture')
if __name__=='__main__':main()
