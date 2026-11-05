"""Build and compare single-register C record calls in real KVM guests."""
import argparse
from functools import partial
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest
from tools.common import run_labeled


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'work', 'raw']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(argv)
    config = json.loads(args.config.read_text())
    work, raw = args.work.resolve(), args.raw.resolve()
    work.mkdir(parents=True, exist_ok=True); raw.mkdir(parents=True, exist_ok=True)
    source = ROOT/'tools/componentizer/native_set'
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv)); p = subprocess.run(argv, env=env, capture_output=True)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (raw/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        (raw/(label+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr))
        p.check_returncode(); return p.stdout
    run = partial(run_labeled, commands=commands, out=raw)

    module = work/'module'; module.mkdir(exist_ok=True)
    for name in ['integer_record_test.h', 'integer_record_test_module.c']:
        shutil.copyfile(source/name, module/name)
    (module/'Makefile').write_text('obj-m += integer_record_test_module.o\n')
    run('module', ['make', '-s', '-C', config['kernel_build'], 'LLVM=-18',
                   'PAHOLE='+config['pahole'], 'M='+str(module), 'modules']).stdout
    vocabulary = work/'vocabulary.o'
    shutil.copyfile(module/'integer_record_test_module.o', vocabulary)
    run('vocabulary', [config['pahole'], '-J', vocabulary]).stdout
    names = ['record_byte', 'record_half', 'record_word', 'record_full', 'record_bool',
             'record_nested', 'record_array', 'record_oracle', 'record_ops_get', 'record_consume']
    selection = work/'native.def'
    selection.write_text(''.join('NATIVE_FUNCTION('+n+', '+n+', KF_DESTRUCTIVE)\n' for n in names))
    run('source', ['clang-18', '-O2', '-g', '-I'+str(ROOT/'kernel/tools/lib'),
                   '-I/usr/include/x86_64-linux-gnu', '-emit-llvm', '-c',
                   source/'integer_record_test.bpf.c', '-o', work/'source.bc']).stdout
    env = dict(os.environ, EBPFOS_NATIVE_SET=str(selection), EBPFOS_TYPE_BTF=str(vocabulary))
    for key in ['EBPFOS_NATIVE_INLINE_IR', 'EBPFOS_NATIVE_REGISTRY']:
        env.pop(key, None)
    # The baseline compiler must refuse the same physical/logical record pair.
    old = subprocess.run(['opt-18', '-load-pass-plugin='+config['types_before'],
                          '-passes=ebpfos-native-set,verify', str(work/'source.bc'),
                          '-o', str(work/'before.bc')], env=env, capture_output=True)
    (raw/'compiler-before.log.gz').write_bytes(gzip.compress(old.stdout+old.stderr))
    if old.returncode == 0 or b'source ABI differs from matching-image FUNC_PROTO' not in old.stderr:
        raise RuntimeError('missing original native result ABI refusal')
    run('argument-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c',
                           source/'integer_record_argument.c', '-o', work/'argument.bc']).stdout
    argument = subprocess.run(['opt-18', '-load-pass-plugin='+config['types_after'],
                               '-passes=ebpfos-native-set,verify', str(work/'argument.bc'),
                               '-o', str(work/'argument-native.bc')], env=env, capture_output=True)
    (raw/'compiler-argument.log.gz').write_bytes(gzip.compress(argument.stdout+argument.stderr))
    if argument.returncode == 0 or b'native-set record_consume: source ABI differs' not in argument.stderr:
        raise RuntimeError('record argument ABI refusal changed')
    run('native-import', ['opt-18', '-load-pass-plugin='+config['types_after'],
                         '-passes=ebpfos-native-set,verify', work/'source.bc', '-o', work/'native.bc'], env=env).stdout
    run('retarget', ['opt-18', '-load-pass-plugin='+config['assembly'],
                     '-passes=p-x86-lower,verify', work/'native.bc', '-o', work/'bpf.bc']).stdout
    run('codegen', [config['bpf_codegen'], '-mtriple=bpf', '-mcpu=v4', '-filetype=obj',
                    work/'bpf.bc', '-o', work/'test.bpf.o']).stdout
    library = Path(config['kernel_build'])/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    run('loader', ['clang++-18', '-O2', '-static', '-I'+str(ROOT/'kernel/tools/lib'),
                   source/'test_integer_record_kvm.cpp', library, '-lelf', '-lz', '-lzstd', '-o', work/'probe']).stdout
    for mode in ['before', 'after']:
        memory = subprocess.check_output(['free', '-g'], text=True)
        (raw/(mode+'-memory.txt')).write_text(memory)
        if int(memory.splitlines()[1].split()[-1]) < 6:
            raise RuntimeError('insufficient available memory')
        output = raw/mode; output.mkdir(exist_ok=True)
        files = {'fixture.ko': module/'integer_record_test_module.ko',
                 'test.bpf.o': work/'test.bpf.o', 'probe': work/'probe'}
        launch = ('/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\n'
                  'echo $? > /output/module.rc\n'
                  '/probe /test.bpf.o /output'+(' --baseline' if mode == 'before' else '')+
                  ' > /output/results.csv 2> /output/probe.stderr\n'
                  'echo $? > /output/probe.rc\n')
        guest(work/('guest-'+mode), output, Path(config['image_'+mode]), files, launch,
              'records', memory_mib=1024, timeout_seconds=180)
        for name in ['module', 'probe']:
            rc = int(gzip.decompress((output/'records'/(name+'.rc.gz')).read_bytes()))
            if rc: raise RuntimeError(mode+' '+name+' failed: '+str(rc))
    print('paired record result fixture completed', flush=True)
