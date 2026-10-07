#!/usr/bin/env python3
"""Compare original/transformed fixture execution; LLVM owns all IR changes."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]

def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--build', type=Path, default=ROOT / '.build/v-type-closures')
    p.add_argument('--results', type=Path, required=True)
    a = p.parse_args()
    build, run = a.build.resolve(), a.results.resolve()
    build.mkdir(parents=True, exist_ok=True)
    run.mkdir(parents=True, exist_ok=True)
    commands = []
    def command(label, argv):
        argv = [str(v) for v in argv]
        commands.append({'label': label, 'argv': argv})
        (run / 'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        with (run / (label+'.log')).open('w') as log:
            subprocess.run(argv,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    flags = subprocess.check_output(['llvm-config-18','--cxxflags'],text=True).split()
    links = subprocess.check_output(['llvm-config-18','--ldflags','--system-libs',
        '--libs','core','passes','analysis','transformutils'],text=True).split()
    command('build', ['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',
        ROOT/'tools/componentizer/idioms/pointer_low_bits.cpp',*links,
        '-Wl,-z,defs','-o',build/'pointer_low_bits.so'])
    fixture = ROOT/'experiments/v-verifier/private-argument-equalities.ll'
    lowered = build/'private-equalities.bc'
    command('recover',['opt-18','-load-pass-plugin',build/'pointer_low_bits.so',
        '-passes=ebpfos-private-argument-equalities,verify',fixture,'-o',lowered])
    assert (run/'recover.log').read_text().splitlines() == [
        'private_argument_equality equal_reader arg=1 equal_to=0 callers=2',
        'private_argument_equality typed_reader arg=1 equal_to=0 callers=1',
        'PRIVATE_ARGUMENT_EQUALITIES arguments=2']
    command('idempotence',['opt-18','-load-pass-plugin',build/'pointer_low_bits.so',
        '-passes=ebpfos-private-argument-equalities,verify',lowered,
        '-o',build/'private-equalities-again.bc'])
    assert (run/'idempotence.log').read_text().strip() == 'PRIVATE_ARGUMENT_EQUALITIES arguments=0'
    driver = ROOT/'experiments/v-verifier/test_private_argument_equalities.c'
    for label,ir in [('original',fixture),('candidate',lowered)]:
        command('compile-'+label,['clang-18','-O2',driver,ir,'-o',build/('equal-'+label)])
        command('run-'+label,[build/('equal-'+label)])
    original = (run/'run-original.log').read_text().splitlines()
    assert original == (run/'run-candidate.log').read_text().splitlines() and len(original)==3072
    summary = {'host_inputs':256, 'scalar_observations':3072, 'differences':0,
        'excluded_controls':8, 'idempotent':True, 'kvm_execution_claim':False}
    (run/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))

if __name__ == '__main__': main()
