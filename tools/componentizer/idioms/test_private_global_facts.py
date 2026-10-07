#!/usr/bin/env python3
"""LLVM owns recovery; compare the original and transformed host fixtures."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
ROOT = Path(__file__).resolve().parents[3]
def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--build',type=Path,default=ROOT/'.build/v-type-closures')
    p.add_argument('--results',type=Path,required=True)
    a = p.parse_args()
    build,run = a.build.resolve(),a.results.resolve()
    build.mkdir(parents=True,exist_ok=True)
    run.mkdir(parents=True,exist_ok=True)
    commands = []
    def command(label,argv):
        argv = [str(v) for v in argv]
        commands.append({'label':label,'argv':argv})
        (run/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        with (run/(label+'.log')).open('w') as log:
            subprocess.run(argv,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    plugin=build/'private_global_facts.so'
    flags=subprocess.check_output(['llvm-config-18','--cxxflags'],text=True).split()
    links=subprocess.check_output(['llvm-config-18','--ldflags','--system-libs',
        '--libs','core','passes','analysis','transformutils'],text=True).split()
    command('build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',
        ROOT/'tools/componentizer/idioms/private_global_facts.cpp',*links,
        '-Wl,-z,defs','-o',plugin])
    fixture=ROOT/'experiments/v-verifier/private-global-facts.ll'
    lowered=build/'private-globals-unit.bc'
    command('recover',['opt-18','-load-pass-plugin',plugin,
        '-passes=ebpfos-private-global-facts,verify',fixture,'-o',lowered])
    assert (run/'recover.log').read_text().splitlines()==[
        'private_global_fact reader slot=base cells=1',
        'private_global_fact reader slot=offsets cells=4',
        'private_global_fact update_reader slot=update_base cells=1',
        'private_global_fact updater slot=update_base cells=1',
        'private_global_fact updater slot=update_offsets cells=4',
        'private_global_fact update_reader slot=update_offsets cells=4',
        'PRIVATE_GLOBAL_FACTS changes=9']
    command('idempotence',['opt-18','-load-pass-plugin',plugin,
        '-passes=ebpfos-private-global-facts,dce,verify',lowered,
        '-o',build/'private-globals-again.bc'])
    assert (run/'idempotence.log').read_text().strip()=='PRIVATE_GLOBAL_FACTS changes=0'
    driver=ROOT/'experiments/v-verifier/test_private_global_facts.c'
    for label,ir in [('original',fixture),('candidate',lowered)]:
        command('build-'+label,['clang-18','-O2',driver,ir,'-o',build/('globals-'+label)])
        command('run-'+label,[build/('globals-'+label)])
    original=(run/'run-original.log').read_text().splitlines()
    assert original==(run/'run-candidate.log').read_text().splitlines() and len(original)==4608
    summary={'host_inputs':256,'scalar_observations':4608,'differences':0,
        'excluded_controls':14,'idempotent':True,'kvm_execution_claim':False}
    (run/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    for source in [fixture,driver,Path(__file__),ROOT/'tools/componentizer/idioms/private_global_facts.cpp',
                   plugin,lowered,build/'private-globals-again.bc',build/'globals-original',build/'globals-candidate']:
        shutil.copy2(source,run/source.name)
    print(json.dumps(summary))
if __name__=='__main__':main()
