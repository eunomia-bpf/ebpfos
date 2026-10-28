"""Compose redirects and new APIs without losing registration-only providers."""

import json

from pathlib import Path

import subprocess

import sys

base='NATIVE_FUNCTION(a, a, KF_DESTRUCTIVE)\nNATIVE_ALIAS(alias, a)\nNATIVE_ARG(a, 0, "arg:trusted")\n'

catalog=base+'NATIVE_FUNCTION(other, only_registered, KF_RET_NULL)\nNATIVE_PROTOTYPE(original)\n'

redirect='NATIVE_FUNCTION(a, new_a, KF_DESTRUCTIVE)\nNATIVE_ARG(new_a, 0, "arg:trusted")\n'

addition='NATIVE_FUNCTION(b, new_b, KF_DESTRUCTIVE)\nNATIVE_ARG(new_b, 0, "arg:nonnull")\n'

controls=[]

def check(label,fragment,ok,extend=True,registered=catalog):
    folder=out/label;folder.mkdir(exist_ok=True)
    for name,text in [('old.def',base),('registry.def',registered),('fragment.def',fragment)]:
        (folder/name).write_text(text)
    argv=[str(merge),*(['--extend'] if extend else []),str(folder/'old.def'),str(folder/'compiler.def'),str(folder/'fragment.def')]
    p=subprocess.run(argv,capture_output=True)
    (folder/'merge.log').write_bytes(p.stdout+p.stderr)
    if p.returncode==0:
        p=subprocess.run([str(registry),*[str(folder/n) for n in ['old.def','compiler.def','registry.def','result.def']]],capture_output=True)
        (folder/'registry.log').write_bytes(p.stdout+p.stderr)
    assert (p.returncode==0)==ok,(label,p.stdout,p.stderr)
    if ok:
        text=(folder/'result.def').read_text()
        assert all(line in text for line in catalog.splitlines())
        assert 'NATIVE_FUNCTION(new_b, new_b, KF_DESTRUCTIVE)' in text
        assert 'NATIVE_ARG(new_b, 0, "arg:nonnull")' in text
        if redirect in fragment:
            assert 'NATIVE_ALIAS(alias, new_a)' in (folder/'compiler.def').read_text()
            assert 'NATIVE_FUNCTION(new_a, new_a, KF_DESTRUCTIVE)' in text
    controls.append(dict(control=label,rc=p.returncode,passed=True))

ambiguous='NATIVE_FUNCTION(shared, old_shared, 0)\nNATIVE_FUNCTION(shared, checked_shared, 0)\nNATIVE_FUNCTION(shared, third_shared, 0)\nNATIVE_ALIAS(shared_alias, old_shared)\n'


def main():
    global extend, folder, fragment, label, line, merge, ok, out, p, registry, text
    merge,registry,out=map(Path,sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    check('redirect-and-new',redirect+addition,True)
    check('new-only',addition,True)
    check('opt-in-required',addition,False,extend=False)
    check('old-flags',redirect.replace('KF_DESTRUCTIVE','0')+addition,False)
    check('old-contract',redirect.replace('arg:trusted','arg:nullable')+addition,False)
    check('duplicate-source',addition+addition,False)
    check('duplicate-new-target',addition+'NATIVE_FUNCTION(c, new_b, KF_DESTRUCTIVE)\n',False)
    check('old-target-collision',addition.replace('new_b','a'),False)
    check('alias-target-collision',addition.replace('new_b','alias'),False)
    check('redirect-target-collision',redirect+addition.replace('new_b','new_a'),False)
    check('existing-registry-flags',addition,False,registered=catalog+'NATIVE_FUNCTION(new_b, new_b, 0)\n')
    check('existing-registry-contract',addition,False,registered=catalog+'NATIVE_FUNCTION(new_b, new_b, KF_DESTRUCTIVE)\nNATIVE_ARG(new_b, 0, "arg:nullable")\n')
    check('already-registered',addition,True,registered=catalog+'NATIVE_FUNCTION(new_b, new_b, KF_DESTRUCTIVE)\nNATIVE_ARG(new_b, 0, "arg:nonnull")\n')
    for label,fragment,ok,extend in [
        ('full-registry-new',addition,True,True),
        ('full-registry-strict',addition,False,False),
        ('ambiguous-update','NATIVE_FUNCTION(shared, replacement, 0)\n',False,True),
        ('ambiguous-name-collision','NATIVE_FUNCTION(new_source, shared, 0)\n',False,True),
        ('full-registry-unambiguous-update',redirect+addition,True,True),
    ]:
        folder=out/label;folder.mkdir(exist_ok=True)
        (folder/'old.def').write_text(catalog+ambiguous);(folder/'fragment.def').write_text(fragment)
        p=subprocess.run([str(merge),*(['--extend']if extend else []),str(folder/'old.def'),
                          str(folder/'result.def'),str(folder/'fragment.def')],capture_output=True)
        (folder/'merge.log').write_bytes(p.stdout+p.stderr)
        assert (p.returncode==0)==ok,(label,p.stdout,p.stderr)
        if ok:
            text=(folder/'result.def').read_text()
            assert all(line in text for line in ambiguous.splitlines())
            assert 'NATIVE_PROTOTYPE(original)' in text
            assert all(line in text for line in addition.splitlines())
        controls.append(dict(control=label,rc=p.returncode,passed=True))
    folder=out/'full-registry-missing-alias'
    folder.mkdir(exist_ok=True)
    (folder/'old.def').write_text(catalog+ambiguous+'NATIVE_ALIAS(orphan, missing)\n')
    (folder/'fragment.def').write_text(addition)
    p=subprocess.run([str(merge),'--extend',str(folder/'old.def'),str(folder/'result.def'),
                      str(folder/'fragment.def')],capture_output=True)
    (folder/'merge.log').write_bytes(p.stdout+p.stderr)
    assert p.returncode!=0 and b'alias has no native target' in p.stderr
    controls.append(dict(control='full-registry-missing-alias',rc=p.returncode,passed=True))
    (out/'controls.json').write_text(json.dumps(controls,indent=2))
    print(json.dumps(dict(controls=len(controls),passed=True)))
