#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Actual L1 unit refresh and ownership/ABI refusal controls; host only."""
import argparse,gzip,json,resource,subprocess,time
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('tool','mutator','native','unit','roots','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0));a.out.mkdir(parents=True,exist_ok=False)
 commands=[];checks=[]
 def run(label,argv,refusal=None):
  argv=list(map(str,argv));t=time.monotonic();q=subprocess.run(argv,capture_output=True,text=True)
  commands.append(dict(label=label,argv=argv,rc=q.returncode,seconds=time.monotonic()-t,stdout=q.stdout,stderr=q.stderr))
  (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode(),mtime=0))
  if refusal is None:assert q.returncode==0,(label,q.stdout,q.stderr)
  else:assert q.returncode and refusal in q.stderr,(label,q.stdout,q.stderr)
  return q
 for mode in ('initializer','readonly','public-initializer','calling-convention','result-extension','missing-description','source-type','pointer-external','new-state','outside-reader','storage-escape','assembly-escape','layout','triple'):
  base=mode in ('outside-reader','storage-escape','assembly-escape')
  changed=a.out/(mode+'.bc');output=a.out/'refused.bc'
  run('mutate-'+mode,[a.mutator,a.native if base else a.unit,mode,changed])
  message=''
  if mode in ('initializer','outside-reader','storage-escape','assembly-escape'):message='private state is shared or its initializer differs'
  elif mode=='readonly':message='allocation ABI differs'
  elif mode=='public-initializer':message='cannot replace public initialized storage'
  elif mode in ('calling-convention','result-extension','missing-description','source-type'):message='existing function ABI or unrelated body'
  elif mode=='pointer-external':message='lacks a checked external ABI'
  elif mode=='new-state':message='cannot add mutable/unproved storage'
  q=run(mode,[a.tool,changed if base else a.native,a.unit if base else changed,a.roots,output],message)
  assert not output.exists(),mode
  checks.append(dict(case=mode,rc=q.returncode,refused=True))
 print(json.dumps(dict(controls=len(checks),checks=checks,kvm=False,admitted=0)))
if __name__=='__main__':main()
