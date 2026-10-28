"""Keep explicit compiler ABIs while extending a larger registration catalog."""

import argparse,json,subprocess

from pathlib import Path

selected='NATIVE_FUNCTION(source, checked_export, KF_DESTRUCTIVE)\nNATIVE_ARG(checked_export, 0, "arg:trusted")\n'

registered=selected+'NATIVE_FUNCTION(source, source, KF_DESTRUCTIVE)\nNATIVE_FUNCTION(new_source, new_source, 0)\n'

checks=['KF_SLEEPABLE','KF_RCU_PROTECTED','KF_RELEASE']

rows=[]

outputs={}


def main():
    global a, before, cases, catalog, d, expected, flag, name, outputs, p, r, report, rr
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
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
    for flag in checks:
     cases.append(('add_'+flag,selected,registered.replace('checked_export, KF_DESTRUCTIVE','checked_export, KF_DESTRUCTIVE | '+flag),0))
     cases.append(('remove_'+flag,selected.replace('checked_export, KF_DESTRUCTIVE','checked_export, KF_DESTRUCTIVE | '+flag),registered,3))
     cases.append(('inline_'+flag,'NATIVE_INLINE_FUNCTION(a, a, 0)\n','NATIVE_INLINE_FUNCTION(a, a, '+flag+')\n',0))
    for flag in ['KF_ACQUIRE','KF_RET_NULL','KF_RCU','KF_TRUSTED_ARGS','KF_SLEEPABLE_EXTRA','32']:
     cases.append(('grant_'+flag,selected,registered.replace('checked_export, KF_DESTRUCTIVE','checked_export, KF_DESTRUCTIVE | '+flag),3))
    cases += [
     ('all_checks',selected,registered.replace('checked_export, KF_DESTRUCTIVE','checked_export, KF_DESTRUCTIVE | '+' | '.join(checks)),0),
     ('reordered_checks',selected.replace('checked_export, KF_DESTRUCTIVE','checked_export, KF_DESTRUCTIVE | KF_SLEEPABLE'),registered.replace('checked_export, KF_DESTRUCTIVE','checked_export, KF_SLEEPABLE | KF_DESTRUCTIVE'),0),
     ('renamed_target',selected,registered.replace('checked_export','another_export'),3),
     ('replace_check',selected.replace('checked_export, KF_DESTRUCTIVE','checked_export, KF_DESTRUCTIVE | KF_SLEEPABLE'),registered.replace('checked_export, KF_DESTRUCTIVE','checked_export, KF_DESTRUCTIVE | KF_RELEASE'),3),
     ('zero_to_check','NATIVE_FUNCTION(a, a, 0)\n','NATIVE_FUNCTION(a, a, KF_SLEEPABLE)\n',0),
     ('unknown_retained','NATIVE_FUNCTION(a, a, KF_FUTURE)\n','NATIVE_FUNCTION(a, a, KF_FUTURE | KF_SLEEPABLE)\n',0),
    ]
    for name,before,catalog,expected in cases:
     d=a.out/name;d.mkdir(exist_ok=True)
     (d/'selected.def').write_text(before);(d/'registered.def').write_text(catalog)
     r=subprocess.run([str(a.tool.resolve()),str(d/'selected.def'),str(d/'registered.def'),str(d/'output.def')],capture_output=True)
     (d/'run.log').write_bytes(r.stdout+r.stderr)
     assert r.returncode==expected,(name,r.returncode,r.stderr)
     if r.returncode:assert not (d/'output.def').exists(),name+' emitted a partial selection'
     if not r.returncode:
      outputs[name]=(d/'output.def').read_text()
      report=json.loads(r.stdout)
      if name in ['explicit_selection','catalog_order']:
       assert 'NATIVE_FUNCTION("source", "checked_export", "KF_DESTRUCTIVE")' in outputs[name]
       assert 'NATIVE_FUNCTION("source", "source"' not in outputs[name]
       assert 'NATIVE_FUNCTION("new_source", "new_source", "0")' in outputs[name]
      if name=='inline_kind':
       assert 'NATIVE_FUNCTION("a", "a", "0")' in outputs[name]
       assert 'NATIVE_INLINE_FUNCTION' not in outputs[name]
      if name.startswith('inline_') and name!='inline_kind':
       assert 'NATIVE_FUNCTION("a", "a", "'+name[len('inline_'):]+'")' in outputs[name]
       assert 'NATIVE_INLINE_FUNCTION' not in outputs[name]
       assert report['strengthened_checks'][0]['requires_native_call']
      if name.startswith('add_') or name in ['all_checks','zero_to_check','unknown_retained']:
       assert len(report['strengthened_checks'])==1
       assert report['strengthened_checks'][0]['required_flags'] in outputs[name]
      if name=='reordered_checks':assert report['strengthened_checks']==[]
      # Renewing the selected registry must be stable and must not erase the
      # additional stock checks or revive an inline choice that bypasses them.
      rr=subprocess.run([str(a.tool.resolve()),str(d/'output.def'),str(d/'registered.def'),str(d/'repeat.def')],capture_output=True)
      assert rr.returncode==0,(name,rr.stderr)
      assert (d/'repeat.def').read_bytes()==(d/'output.def').read_bytes(),name
      assert json.loads(rr.stdout)['strengthened_checks']==[],name
     rows.append(dict(control=name,rc=r.returncode,passed=True))
    assert outputs['explicit_selection']==outputs['catalog_order']
    (a.out/'summary.json').write_text(json.dumps(rows,indent=2))
    print(json.dumps(dict(controls=len(rows),passed=True)))
