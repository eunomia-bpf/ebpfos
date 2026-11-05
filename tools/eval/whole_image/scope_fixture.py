"""Measure the experimental C field interface in one synthetic KVM fixture.

This is neither a whole-image admission gain nor a Linux replacement test.
"""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.kvm_guest import guest


def result(raw,rejection=None,expect_mismatch=False):
    output=raw/'C-fixture'
    module=int(gzip.decompress((output/'module.rc.gz').read_bytes()))
    if module:raise RuntimeError('fixture module failed: '+str(module))
    log=gzip.decompress((output/'verifier.log.gz').read_bytes())
    if rejection:
        module=int(gzip.decompress((output/'module.rc.gz').read_bytes()))
        load=int(gzip.decompress((output/'load.rc.gz').read_bytes()))
        words=[b'trusted',b'referenced']if rejection=='owner'else[b'not allowed']
        if module or load!=5 or b'BEGIN PROG LOAD LOG'not in log or not any(word in log for word in words):
            raise RuntimeError('expected '+rejection+' rejection not established')
        summary=dict(scope='synthetic C interface negative control',module_rc=module,load_rc=load,
            expected_rejection=rejection,executed_callbacks=0,whole_image_admission_gain_measured=False)
        (raw/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
        print(json.dumps(summary),flush=True);return
    for label in ['module','load']:
        code=int(gzip.decompress((output/(label+'.rc.gz')).read_bytes()))
        if code!=(1 if label=='load'and expect_mismatch else 0):
            raise RuntimeError('fixture '+label+' failed: '+str(code))
    if b'Error loading .BTF' in log:raise RuntimeError('fixture BTF was rejected')
    rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/'verdict.csv.gz').read_bytes()).decode())))
    if len(rows)!=1:raise RuntimeError('missing fixture observation')
    observed={k:int(v)for k,v in rows[0].items()}
    matches=observed==dict(calls=2048,mismatches=0,actual=1031,expected=1031,retval=0)
    counterexample=observed['calls']==2048 and observed['mismatches']>0 and observed['actual']==observed['expected']==1031 and observed['retval']==0
    if not(counterexample if expect_mismatch else matches):
        raise RuntimeError('fixture comparison failed: '+str(observed))
    summary=dict(scope='synthetic C field-call fixture; no Linux admission gain',module_rc=0,
        load_rc=0,loader_rc=1 if expect_mismatch else 0,BTF_loaded=True,expected_mismatch=expect_mismatch,**observed)
    (raw/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    print(json.dumps(summary),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tool','controls','build','source','pahole','work','raw','retarget-plugin']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--read-saved',action='store_true')
    p.add_argument('--field-registry',action='store_true')
    p.add_argument('--component',action='store_true')
    p.add_argument('--untrusted-owner',action='store_true')
    p.add_argument('--expect-rejection',choices=['context','owner'])
    p.add_argument('--narrow-returns',action='store_true')
    p.add_argument('--expect-mismatch',action='store_true')
    p.add_argument('--bpf-codegen',type=Path)
    a=p.parse_args();work=a.work.resolve();raw=a.raw.resolve();build=a.build.resolve()
    if work.is_relative_to('/workspaces'):p.error('compiler scratch must be on node disk')
    work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
    if a.read_saved:result(raw,a.expect_rejection,a.expect_mismatch);return
    controls=a.controls.resolve();fixtures=ROOT/'tools/componentizer/scope'
    def run(label,argv):
        q=subprocess.run(list(map(str,argv)),capture_output=True)
        (raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=q.args,returncode=q.returncode,
            stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))).encode(),mtime=0))
        print(label,q.returncode,flush=True);q.check_returncode();return q
    run = partial(run_logged, json_log=True, rc_key='returncode', mtime=0, announce=True)
    if a.narrow_returns:
        controls.mkdir(parents=True,exist_ok=True)
        run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', fixtures / 'narrow_calls.c', '-o', controls / 'source.bc'], raw / ('controls-source' + '.json.gz'), label='controls-source')
        run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', fixtures / 'narrow_calls.c', '-o', controls / 'source.o'], raw / ('controls-btf' + '.json.gz'), label='controls-btf')
        run([a.tool.resolve(), controls / 'source.bc', controls / 'source.o', controls / 'compiled.bc', controls / 'native.bc', controls / 'report.json'], raw / ('controls' + '.json.gz'), label='controls')
    else:run([sys.executable, fixtures / 'test_open_field_calls.py', '--tool', a.tool.resolve(), '--out', controls], raw / ('controls' + '.json.gz'), label='controls')
    data=json.loads((controls/'report.json').read_text())
    entry=next(row['entry']for row in data['calls']if row['function']=='plain')
    module=work/'module';module.mkdir(exist_ok=True);shutil.copyfile(fixtures/'fixture.c',module/'fixture.c')
    shutil.copyfile(controls/'native.bc.def',module/'scope-fields.def')
    members='fixture.o dispatch.o';defines=''
    if a.field_registry:
        shutil.copyfile(fixtures/'field_registry.c',module/'registry.c')
        members+=' registry.o';defines='-DSCOPE_FIELD_REGISTRY -DSCOPE_FIELDS_EMBEDDED'
    if a.narrow_returns:defines+=' -DSCOPE_NARROW_RETURN'
    (module/'Makefile').write_text('obj-m += scope_fixture.o\nscope_fixture-y := '+members+'\nccflags-y += '+defines+'\n')
    run(['llc-18', '-mtriple=x86_64-linux-gnu', '-filetype=obj', controls / 'native.bc', '-o', module / 'dispatch.o'], raw / ('native-object' + '.json.gz'), label='native-object')
    run(['make', '-s', '-C', a.source.resolve(), 'O=' + str(build), 'LLVM=-18', 'PAHOLE=' + str(a.pahole.resolve()), 'M=' + str(module), 'modules'], raw / ('module' + '.json.gz'), label='module')
    headers=ROOT/'kernel/tools/lib'
    run(['clang-18', '-target', 'bpf', '-O1', '-g', *(['-DSCOPE_UNTRUSTED_OWNER'] if a.untrusted_owner else []), *(['-DSCOPE_NARROW_RETURN'] if a.narrow_returns else []), '-I' + str(headers), '-I/usr/include/x86_64-linux-gnu', '-emit-llvm', '-c', fixtures / 'fixture.bpf.c', '-o', work / 'probe.bc'], raw / ('probe-source' + '.json.gz'), label='probe-source')
    run(['llvm-link-18', work / 'probe.bc', controls / 'compiled.bc', '-o', work / 'linked.bc'], raw / ('probe-link' + '.json.gz'), label='probe-link')
    run(['opt-18', '-load-pass-plugin=' + str(a.retarget_plugin.resolve()), '-passes=p-x86-lower,verify', work / 'linked.bc', '-o', work / 'bpf.bc'], raw / ('probe-retarget' + '.json.gz'), label='probe-retarget')
    run(['opt-18', '-passes=internalize,default<O2>,globaldce', '-internalize-public-api-list=scope_case,_license,observed', work / 'bpf.bc', '-o', work / 'selected.bc'], raw / ('probe-select' + '.json.gz'), label='probe-select')
    run([a.bpf_codegen.resolve() if a.bpf_codegen else 'llc-18', '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', work / 'selected.bc', '-o', work / 'probe.o'], raw / ('probe-object' + '.json.gz'), label='probe-object')
    libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    run(['cc', '-static', '-O2', '-I' + str(headers), '-I' + str(ROOT / 'kernel/tools/include/uapi'), fixtures / 'fixture_load.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', work / 'loader'], raw / ('loader' + '.json.gz'), label='loader')
    files={'scope_fixture.ko':module/'scope_fixture.ko','probe.o':work/'probe.o','loader':work/'loader'}
    for name,path in files.items():(raw/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes(),mtime=0))
    guest(work,raw,build/'arch/x86/boot/bzImage',files,
        '/bin/busybox insmod /scope_fixture.ko > /output/module.log 2>&1\n'
        'module_result=$?\n/bin/busybox echo "$module_result" > /output/module.rc\n'
        'if [ "$module_result" -eq 0 ]; then /loader /probe.o '+('component'if a.component else'')+' > /output/verdict.csv 2> /output/verifier.log; '
        '/bin/busybox echo "$?" > /output/load.rc; fi',
        'C-fixture',timeout_seconds=180,memory_mib=2048)
    result(raw,a.expect_rejection,a.expect_mismatch)
