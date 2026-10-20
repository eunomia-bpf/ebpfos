#!/usr/bin/env python3
"""Fresh C query compilation and two publications through the framework."""
import argparse,gzip,json,subprocess
from pathlib import Path
SOURCE=Path(__file__).resolve().parent

def run(a):
 a.work.mkdir(parents=True,exist_ok=True);a.raw.mkdir(parents=True,exist_ok=True)
 def command(label,argv):
  argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True)
  (a.raw/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace'))).encode()));p.check_returncode()
 def saved(path):return json.loads(gzip.decompress(path.read_bytes()))['argv']
 def set_arg(argv,flag,value):argv[argv.index(flag)+1]=str(value)
 names=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'];(a.work/'names.txt').write_text(''.join(n+'\n'for n in names))
 command('workload-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',SOURCE/'workload.c','-o',a.work/'priority-workload'])
 (a.work/'workload.sh').write_text('#!/bin/busybox sh\nexec /priority-workload\n')
 argv=saved(a.pipeline_command)
 for flag,value in [('--functions-file',a.work/'names.txt'),('--work',a.work/'pipeline'),('--out',a.raw/'pipeline')]:set_arg(argv,flag,value)
 command('pipeline',argv)
 commands=[dict(op='link',functions=names[:1],require_all=True),dict(op='link',functions=names[1:],require_all=True),dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),dict(op='rollback'),dict(op='unlink',functions=names[:1],require_all=True)]
 (a.work/'commands.jsonl').write_text(''.join(json.dumps(c)+'\n'for c in commands))
 argv=saved(a.batch_command)
 for flag,value in [('--snapshot',a.work/'pipeline/entry/functions.json'),('--commands',a.work/'commands.jsonl'),('--workload',a.work/'workload.sh'),('--workload-file',a.work/'priority-workload'),('--sample-size','2'),('--batch-size','1'),('--work',a.work/'fixed-batches'),('--out',a.raw/'fixed-batches')]:set_arg(argv,flag,value)
 command('fixed-batches',argv)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['work','raw','pipeline-command','batch-command']:p.add_argument('--'+name,type=lambda value:Path(value).resolve(),required=True)
 run(p.parse_args())
