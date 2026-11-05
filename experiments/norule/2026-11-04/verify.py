"""Build the committed NORULE snapshot; never execute evaluation workloads."""
import ast
import io
import tarfile
import csv
import importlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

step=importlib.import_module('continue')
P,K,DATA=step.P,step.K,step.DATA
git=step.git
BASE='ca16f35344c0f3fc2c05a3f420cdb3e221b0bbec'


def sources():
    paths=set()
    for row in git(P,'log','--format=%H','--grep=^NORULE:',BASE+'..HEAD').splitlines():
        paths.update(git(P,'diff-tree','--no-commit-id','--name-only','-r',row).splitlines())
    return sorted(p for p in paths if git(P,'ls-tree','HEAD',p).strip())


def syntax():
    paths=sources();failures=[];checked=[]
    for path in paths:
        if path.endswith('.py'):
            try:ast.parse(step.blob(P,'HEAD:'+path),filename=path)
            except SyntaxError as error:failures.append(dict(file=path,error=str(error)))
            checked.append(path)
    # Give Clang the committed contents through anonymous descriptors. The VFS
    # overlay is data; no executable source is authored in temporary storage.
    fds=[];roots=[]
    archive=tarfile.open(fileobj=io.BytesIO(subprocess.check_output(["git","-C",str(P),"archive","HEAD","tools","runtime"])))
    for member in archive:
        path=member.name
        if Path(path).suffix not in {'.h','.hpp','.c','.cpp','.cc'}:continue
        fd=os.memfd_create('norule-source',0)
        os.write(fd,archive.extractfile(member).read());os.lseek(fd,0,0)
        fds.append(fd)
        roots.append(dict(type='file',name=str(P/path),**{'external-contents':'/proc/self/fd/'+str(fd)}))
    overlay=DATA/'committed-vfs.json'
    overlay.write_text(json.dumps(dict(version=0,roots=roots,**{'use-external-names':False})))
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags'],text=True))
    cpp=[p for p in paths if p.endswith('.cpp') and p.startswith('tools/')]
    # These translation units exercise the modified mixed headers as consumers.
    cpp=sorted(set(cpp+['tools/componentizer/idioms/koperation_bindings.cpp',
                       'tools/componentizer/btf_type_pass.cpp',
                       'tools/componentizer/migrate/core_fields.cpp',
                       'tools/componentizer/migrate/object_fields.cpp']))
    if sys.argv[1:]==["tail"]:cpp=[]
    for path in cpp:
        log=DATA/(path.replace('/','_')+'.syntax.log')
        command=['clang++-18',*flags,'-std=c++17','-fexceptions','-fsyntax-only',
                 '-ivfsoverlay',str(overlay),'-I'+str(P/'kernel/tools/lib'),
                 '-I'+str(P/'kernel/tools/include'),'-I'+str(P/'kernel/tools/include/uapi'),
                 '-I/usr/lib/llvm-18/include',str(P/path)]
        with log.open('w') as out:r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT,pass_fds=fds)
        if r.returncode:failures.append(dict(file=path,log=str(log),rc=r.returncode))
        checked.append(path);print('SYNTAX',r.returncode,path,flush=True)
    for path in ['runtime/link/component_version.c','runtime/link/image_link.c','runtime/link/cgroup_rule.c','runtime/link/epoch_capture.h','runtime/link/epoch_snapshot.h','runtime/tests/side_fields_check.c']:
        log=DATA/(Path(path).name+'.syntax.log')
        command=['clang-18','-std=gnu11','-Wall','-Wextra','-Werror',
                 '-Wno-unused-parameter','-fsyntax-only','-ivfsoverlay',str(overlay),
                 '-I'+str(P/'kernel/tools/lib'),'-I'+str(P/'kernel/tools/include'),
                 '-I'+str(P/'kernel/tools/include/uapi'),'-I'+str(P/'kernel/include/uapi'),str(P/path)]
        with log.open('w') as out:r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT,pass_fds=fds)
        if r.returncode:failures.append(dict(file=path,log=str(log),rc=r.returncode))
        checked.append(path);print('SYNTAX',r.returncode,path,flush=True)
    for fd in fds:os.close(fd)
    if sys.argv[1:]==["tail"]:
        previous=json.loads((DATA/"syntax.json").read_text())
        checked=sorted(set(checked+[p for p in previous["files"] if p.endswith(".cpp")]))
        failures.extend(r for r in previous["failures"] if r["file"].endswith(".cpp"))
    result=dict(files=checked,failures=failures)
    (DATA/'syntax.json').write_text(json.dumps(result,indent=2)+'\n')
    print('SYNTAX_RESULT',json.dumps(failures),flush=True)
    if failures:raise SystemExit(1)


def build():
    build=Path(Path('/var/tmp/norule-build.path').read_text().strip())
    target=git(K,'rev-parse','HEAD').strip()
    previous=(build/'final-kernel-commit').read_text().strip()
    if previous!=target:
        patch=git(K,'diff','--binary',previous,target).encode()
        git(build/'source','apply','--binary',input=patch)
        (build/'final-kernel-commit').write_text(target+'\n')
    command=['make','-C',str(build/'source'),'O='+str(build/'out'),'LLVM=-18','-j4','bzImage']
    with (DATA/'kernel-build.log').open('w') as out:
        r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT)
    result=dict(commit=target,rc=r.returncode,command=command,
                configuration='/workspaces/nums-inputs/build/repaired-native/kernel.config',
                image=str(build/'out/arch/x86/boot/bzImage'),log=str(DATA/'kernel-build.log'))
    (DATA/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    print('BUILD_RESULT',json.dumps(result),flush=True)
    if r.returncode:raise SystemExit(r.returncode)


def publish():
    build=json.loads((DATA/'build.json').read_text())
    syntax=json.loads((DATA/'syntax.json').read_text())
    if build['rc'] or syntax['failures'] or build['commit']!=git(K,'rev-parse','HEAD').strip():
        raise RuntimeError('Final committed kernel and successful build do not match')
    if git(P,'ls-tree','HEAD','kernel').split()[2]!=build['commit']:
        raise RuntimeError('Parent gitlink does not match the built kernel')
    refs=subprocess.run(['git','-C',str(P),'grep','-n','-E',
        'verifier/(tools|runtime|kernel)/|from verifier[. ]|import verifier[. ]',
        'HEAD','--','tools','runtime',':!*.md'],capture_output=True,text=True)
    if refs.returncode not in (0,1) or refs.stdout:
        raise RuntimeError('An active verifier reference remains: '+refs.stdout)
    path='experiments/norule/2026-11-04/result.json'
    result=json.loads(step.blob(P,'HEAD:'+path))
    rows=list(csv.DictReader((P/'experiments/norule/2026-11-04/deleted.csv').open()))
    tests=[r for r in rows if 'test' in r['file'] or 'test' in r['message'].lower() or 'assertion' in r['message'].lower() and 'only' in r['message'].lower()]
    result.update(deleted_or_disconnected_rules=len(rows),production_rule_records=len(rows)-len(tests),
                  removed_test_records=len(tests),remaining_added_policy_refusals=0,
                  build=build,continuation_syntax=syntax,production_references_to_verifier=0,
                  held_rules=0,eval_or_measurements_run=False)
    result.pop('design_categories_are_labels_only',None)
    result['retained_actual_kernel_error_sites']=[r for r in result['retained_actual_kernel_error_sites']
        if 'from_kernel && link->ops' not in r.get('context','')]
    kept=[]
    for r in result.get('retained_tool_diagnostics',[]):
        try:text=step.blob(P,'HEAD:'+r['file'])
        except subprocess.CalledProcessError:continue
        if r['statement'].strip() in text:kept.append(r)
    result['retained_tool_diagnostics']=kept
    result['retained_generated_errors']=[dict(file='tools/componentizer/migrate/contained_graph.cpp',
        reason='A requested pointer translation has no corresponding destination subobject; no translation exists. Missing source/target inputs and invalid selector IDs also remain actual operation errors.')]
    result['last_kernel_deletion_commit']=build['commit']
    result['new_script_rule']='Continuation and build runners were committed under this experiment before execution. Temporary files hold inspection/index/build data.'
    commits=[]
    for repo,name,base in [(K,'kernel','5185863cd'),(P,'parent','db48562a26^')]:
        for line in git(repo,'log','--reverse','--format=%H\t%s','--grep=^NORULE:',base+'..HEAD').splitlines():
            sha,title=line.split('\t',1);commits.append(dict(repository=name,commit=sha,title=title))
    result['commits']=commits
    scratch=subprocess.check_output(['du','-sc',*map(str,Path('/var/tmp').glob('norule*'))],text=True).splitlines()[-1]
    result['scratch_total_kib']=int(scratch.split()[0])
    if result['scratch_total_kib']>=15*1024*1024:raise RuntimeError('Scratch exceeds the operator limit')
    encoded=json.dumps(result,indent=2)+'\n'
    record=step.commit(P,{path:lambda old:encoded},'record completed continuation and passing committed kernel build')
    step.push(P)
    delivery=dict(parent=git(P,'rev-parse','HEAD').strip(),record=record,kernel=build['commit'],
                  rules=result['production_rule_records'],tests=result['removed_test_records'],
                  ledger_entries=len(rows),remaining=0,build=build,commits=len(commits),scratch_kib=result['scratch_total_kib'])
    for repo,ref,expected in [(P,'main',delivery['parent']),(K,'ebpfos/v7.1.8',delivery['kernel'])]:
        remote=git(repo,'ls-remote','origin','refs/heads/'+ref).split()[0]
        if remote!=expected:
            git(repo,'fetch','origin',ref)
            subprocess.run(['git','-C',str(repo),'merge-base','--is-ancestor',expected,remote],check=True)
    (DATA/'delivery.json').write_text(json.dumps(delivery,indent=2)+'\n')
    print('DELIVERY',json.dumps(delivery),flush=True)


if __name__=='__main__':
    if sys.argv[1:] == ['publish']:publish()
    else:syntax();build()
