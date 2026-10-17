#!/usr/bin/env python3
"""Keep explicit compiler ABIs while extending a larger registration catalog."""
import argparse,json,subprocess
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--tool',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
selected='NATIVE_FUNCTION(source, checked_export, KF_DESTRUCTIVE)\nNATIVE_ARG(checked_export, 0, "arg:trusted")\n'
registered=selected+'NATIVE_FUNCTION(source, source, KF_DESTRUCTIVE)\nNATIVE_FUNCTION(new_source, new_source, 0)\n'
cases=[
 ('explicit_selection',selected,registered,0),
 ('catalog_order',selected,'\n'.join(reversed(registered.splitlines()))+'\n',0),
 ('missing_selected',selected,registered.replace('NATIVE_FUNCTION(source, checked_export, KF_DESTRUCTIVE)\n','').replace('NATIVE_ARG(checked_export, 0, "arg:trusted")\n',''),3),
 ('changed_effect',selected,registered.replace('checked_export, KF_DESTRUCTIVE','checked_export, 0'),3),
 ('lost_contract',selected,registered.replace('NATIVE_ARG(checked_export, 0, "arg:trusted")\n',''),3),
 ('new_contract',selected,registered+'NATIVE_ARG(checked_export, 0, "arg:nonnull")\n',3),
 ('unselected_ambiguity',selected,registered+'NATIVE_FUNCTION(new_source, other_export, 0)\n',4),
 ('inline_kind', 'NATIVE_FUNCTION(a, a, 0)\n','NATIVE_INLINE_FUNCTION(a, a, 0)\n',0),
]
rows=[];outputs={}
for name,before,catalog,expected in cases:
 d=a.out/name;d.mkdir(exist_ok=True)
 (d/'selected.def').write_text(before);(d/'registered.def').write_text(catalog)
 r=subprocess.run([str(a.tool.resolve()),str(d/'selected.def'),str(d/'registered.def'),str(d/'output.def')],capture_output=True)
 (d/'run.log').write_bytes(r.stdout+r.stderr)
 assert r.returncode==expected,(name,r.returncode,r.stderr)
 if not r.returncode:
  outputs[name]=(d/'output.def').read_text()
  if name in ['explicit_selection','catalog_order']:
   assert 'NATIVE_FUNCTION("source", "checked_export", "KF_DESTRUCTIVE")' in outputs[name]
   assert 'NATIVE_FUNCTION("source", "source"' not in outputs[name]
   assert 'NATIVE_FUNCTION("new_source", "new_source", "0")' in outputs[name]
  if name=='inline_kind':
   assert 'NATIVE_FUNCTION("a", "a", "0")' in outputs[name]
   assert 'NATIVE_INLINE_FUNCTION' not in outputs[name]
 rows.append(dict(control=name,rc=r.returncode,passed=True))
assert outputs['explicit_selection']==outputs['catalog_order']
(a.out/'summary.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(dict(controls=len(rows),passed=True)))
