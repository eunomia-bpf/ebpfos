#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Registration is a superset of compiler aliases; ABI exports preserve it."""
import argparse,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 old='NATIVE_FUNCTION(a, a, KF_DESTRUCTIVE)\nNATIVE_ALIAS(alias, a)\nNATIVE_ARG(a, 0, "arg:trusted")\n'
 new=old.replace(', a',', new_a').replace('NATIVE_ARG(a,','NATIVE_ARG(new_a,')
 catalog=old+'NATIVE_FUNCTION(a, extra_provider, KF_RET_NULL)\nNATIVE_PROTOTYPE(original)\n'
 rows=[]
 cases=[('complete',old,new,catalog,True),('identity',old,old,catalog,True),('missing_alias',old,new.replace('NATIVE_ALIAS(alias, new_a)\n',''),catalog,False),('divergent_alias',old,new.replace('NATIVE_ALIAS(alias, new_a)','NATIVE_ALIAS(alias, a)'),catalog,False),('flags',old,new.replace('KF_DESTRUCTIVE','0'),catalog,False),('contract',old,new.replace('arg:trusted','arg:nullable'),catalog,False),('omitted_catalog_contract',old,new,catalog+'NATIVE_ARG(a, 0, "arg:nonnull")\n',False),('collision',old,new,catalog+'NATIVE_FUNCTION(other, new_a, 0)\n',False),('idempotent',old,new,catalog+'NATIVE_FUNCTION(new_a, new_a, KF_DESTRUCTIVE)\nNATIVE_ARG(new_a, 0, "arg:trusted")\n',True),('missing_registration',old,new,'NATIVE_FUNCTION(extra, extra, 0)\n',False)]
 for name,before,after,registry,ok in cases:
  root=a.out/name;root.mkdir(exist_ok=True)
  for path,text in [('before.def',before),('after.def',after),('registry.def',registry)]: (root/path).write_text(text)
  r=subprocess.run([str(a.tool),*[str(root/n) for n in ['before.def','after.def','registry.def','result.def']]],capture_output=True)
  (root/'run.log').write_bytes(r.stdout+r.stderr);assert (r.returncode==0)==ok,(name,r.stdout,r.stderr)
  if ok:
   result=(root/'result.def').read_text();assert 'NATIVE_FUNCTION(a, extra_provider, KF_RET_NULL)' in result and 'NATIVE_PROTOTYPE(original)' in result
   assert result.count('NATIVE_FUNCTION(')==(2 if name=='identity' else 3)
   assert 'NATIVE_FUNCTION(a, a, KF_DESTRUCTIVE)' in result
   if name=='complete':assert 'NATIVE_ARG(new_a, 0, "arg:trusted")' in result
  rows.append(dict(control=name,rc=r.returncode,passed=True))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2));print(json.dumps(dict(controls=len(rows),passed=True)))
if __name__=='__main__':main()
