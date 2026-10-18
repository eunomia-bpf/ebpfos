#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Retain actual Linux source preconditions without changing executable IR."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['before','after','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    source=out/'requirements.c'
    source.write_text('''#include "compiler-context-analysis.h"
unsigned long exclusive(unsigned long lock) __must_hold(lock);
unsigned long shared(unsigned long lock) __must_hold_shared(lock);
unsigned long excluded(unsigned long lock) __must_not_hold(lock);
unsigned long exclusive(unsigned long lock) { return lock+1; }
unsigned long shared(unsigned long lock) { return lock+2; }
unsigned long excluded(unsigned long lock) { return lock+3; }
''')
    def run(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,text=True)
        (out/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr)).encode()))
        assert p.returncode==0,(label,p.stderr)
        return p.stdout
    for arm in ['before','after']:
        run(arm,['clang-18','-O2','-g','-emit-llvm','-c','-I'+str(getattr(args,arm).resolve()),
                 source,'-o',out/(arm+'.bc')])
    before=run('before-dis',['llvm-dis-18',out/'before.bc','-o','-'])
    after=run('after-dis',['llvm-dis-18',out/'after.bc','-o','-'])
    tags=['context_require:lock','context_require_shared:lock','context_exclude:lock']
    for tag in tags:
        assert tag not in before and tag in after,tag
    run('same-executable-graphs',['llvm-diff-18',out/'before.bc',out/'after.bc',
                                'exclusive','shared','excluded'])
    print(json.dumps(dict(retained_source_requirements=len(tags),
                          unchanged_function_graphs=3,verifier_capabilities_added=0)))


if __name__=='__main__':main()
