#!/usr/bin/env python3
"""Use the retained view-transfer harness for page scans and sparse reads."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def main():
    parser=argparse.ArgumentParser()
    for name in ('base','work','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    work,out=args.work.resolve(),args.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    def run(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True)
        (out/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=argv,rc=p.returncode,stdout=p.stdout.decode(errors='replace'),
            stderr=p.stderr.decode(errors='replace'))).encode()))
        print(label,p.returncode,p.stdout.decode(errors='replace'),flush=True)
        if p.returncode:print(p.stderr.decode(errors='replace'),flush=True)
        p.check_returncode()
    source=gzip.decompress((args.base/'application.c.gz').read_bytes()).decode()
    begin=source.index('static int cli_script(');end=source.index('static int cli_submit(',begin)
    source=source[:begin]+'#include "'+str(here/'harness.h')+'"\n'+source[end:]
    fixture=work/'application.c';fixture.write_text(source)
    (out/'application.c.gz').write_bytes(gzip.compress(source.encode()))
    build=json.loads(gzip.decompress((args.base/'application-build.json.gz').read_bytes()))['argv']
    build[build.index('-o')+1]=str(work/'application')
    build=[('-DRT_RETAINED_APPLICATION="'+str(fixture)+'"')
           if v.startswith('-DRT_RETAINED_APPLICATION=')else v for v in build]
    run('application-build',build)
    run('reader-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',
                        here/'reader.c','-Wl,--wrap=execv','-o',work/'reader'])
    for label in ('receipt-observed','priced-1','priced-2'):
        plan=json.loads(gzip.decompress((args.base/label/'plan.json.gz').read_bytes()))
        plan['files']['sqlite-app']=str(work/'application')
        plan['files']['sqlite3']=plan['files']['shared-test']=str(work/'reader')
        commands=Path(plan['sessions'][0]['commands']).read_bytes()
        path=work/(label+'-commands.jsonl');path.write_bytes(commands)
        (out/(label+'-commands.jsonl.gz')).write_bytes(gzip.compress(commands))
        plan['sessions'][0]['commands']=str(path)
        path=work/(label+'-plan.json');path.write_text(json.dumps(plan,indent=2))
        run(label,['python3','tools/rt.py','run','--plan',path,'--work',work/label,
                   '--out',out/label,'--guest-jobs','1'])


if __name__=='__main__':main()
