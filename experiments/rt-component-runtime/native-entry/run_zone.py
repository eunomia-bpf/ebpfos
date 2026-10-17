#!/usr/bin/env python3
"""Focused original zone entry compilation; no image-wide inventory or batch."""
import argparse,gzip,importlib.util,json,os,sys,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE.parent))
from run_minmax import command,packed,restore_compiler,retained_work_members,CANONICAL

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();image=ROOT/'.build/rt-native-entry-20261014-01/image-final'
 for f in [Path(__file__),HERE/'zone_entries.c',HERE/'zone_load.cpp']:packed(out/(f.name+'.gz'),f.read_bytes())
 try:
  record=restore_compiler(ROOT/'results/rt-rseq-remove-20261014-02',work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  for name,data in retained_work_members(ROOT/'results/rt-fileref-layout-20261014-03',('context','prepare.so')).items():(work/name).write_bytes(data);(work/name).chmod(0o755)
  for name,data in retained_work_members(ROOT/'results/rt-busybox-rseq-entry-20261014-06',('imports',)).items():(work/name).write_bytes(data);(work/name).chmod(0o755)
  for name,data in retained_work_members(ROOT/'results/rt-busybox-setup-20261014-04',('write-contract',)).items():(work/name).write_bytes(data);(work/name).chmod(0o755)
  original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/mm/page_alloc.o')
  command(out,['llvm-extract-18','--func=__zone_watermark_ok','--recursive',original,'-o',work/'original.bc'],'select');packed(out/'original.bc.gz',(work/'original.bc').read_bytes())
  command(out,[work/'write-contract','--input',work/'original.bc','--out',work/'source.bc','--report',work/'writes.tsv','--btf',image/'vmlinux','--header',work/'zone_types.h','--type','zone'],'source-abi')
  command(out,['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',work,'-emit-llvm','-c',HERE/'zone_entries.c','-o',work/'entry.bc'],'entry')
  command(out,[work/'imports',work/'entry.bc',work/'bound.bc',work/'source.bc'],'imports')
  command(out,['llvm-link-18',work/'source.bc',work/'bound.bc','-o',work/'linked.bc'],'link')
  current=work/'linked.bc';env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(image/'vmlinux'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  for stage,plugins,passes in record['lowering_stages']:
   target=work/(stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],stage,env=env);current=target
  command(out,[work/'context',current,work/'private.bc','--scalar-computations','rt_zone'],'context')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',work/'private.bc','-o',work/'context.bc'],'subprograms')
  command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',work/'context.bc','-o',work/'prepared.bc'],'prepare')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'prepared.bc','-o',work/'zone.o'],'emit');packed(out/'zone.o.gz',(work/'zone.o').read_bytes())
  command(out,['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi',HERE/'zone_load.cpp',image/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',work/'zone-load'],'loader')
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('zone_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  transport.guest(out,work,image/'arch/x86/boot/bzImage',{'zone-load':work/'zone-load','zone.o':work/'zone.o'},'/zone-load > /output/zone-load.stdout 2> /output/zone-load.log\necho $? > /output/control.rc\n','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0'

 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as t:t.add(work,arcname='work')
if __name__=='__main__':main()
