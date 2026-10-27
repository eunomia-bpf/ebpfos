#!/usr/bin/env python3
"""Replay Linux source changes and link their native bodies through RT in KVM."""
import argparse, gzip, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent

import pytest


@pytest.mark.guest
def test_guest(guest_arguments):
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--kernel-work',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args(guest_arguments)
 config=json.loads(a.config.read_text())
 k=a.kernel_work.resolve();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
  print(label,r.returncode,flush=True);r.check_returncode()
 (w/'roots.txt').write_text(config['entry']+'\n')
 original=(k/'source'/config['changed_file']).read_text();start=original.index(config['anchor'])
 assert original[start:].count(config['before'])==1
 for priority in config['values']:
  d=w/('source'+str(priority));d.mkdir(exist_ok=True)
  (d/Path(config['translation_unit']).name).write_bytes((k/'source'/config['translation_unit']).read_bytes())
  (d/Path(config['changed_file']).name).write_text(original[:start]+original[start:].replace(config['before'],config['after'].format(value=priority),1))
 run('build-extractor',['sh',ROOT/'tools/componentizer/component_link/build-native-version.sh',w/'native-version'])
 command=['python3',ROOT/'tools/rt.py','native-build','--build',k/'build','--source-tree',k/'source',
  '--recipe',k/'build'/str(Path(config['translation_unit']).with_name('.'+Path(config['translation_unit']).stem+'.o.cmd')),
  '--roots',w/'roots.txt','--extractor',w/'native-version',
  '--pahole','/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole','--out',w/'modules']
 for value in config['values']:command+=['--source',w/('source'+str(value))/Path(config['translation_unit']).name]
 run('source-module',command)
 run('workload-build',['cc','-static','-O2',HERE/'workload.c','-o',w/'source-workload'])
 run('source-kvm',['python3',ROOT/'tools/rt.py','native-link','--mode','native-comparison','--manifest',w/'modules/functions.tsv',
  '--initial-module',w/'modules/rt_source_versions.ko','--sdk',ROOT/'kernel',
  '--libbpf',ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a',
  '--image',k/'build/arch/x86/boot/bzImage','--work',w/'run','--out',out/'run',
  '--workload',HERE/'workload.sh','--file','source-workload='+str(w/'source-workload'),'--rounds',str(config['rounds'])])
