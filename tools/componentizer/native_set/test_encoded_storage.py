#!/usr/bin/env python3
"""Describe compressed native integer cells without inventing source decoding."""
from functools import partial
from tools.common import run_logged as run_labeled
import argparse, json, struct, shutil
from pathlib import Path
from tools.aot.elf import ELF

SOURCE='''static int ordinary;
static int inverse=1;
static int offset=10;
static int negative=-3;
static int wide;
static volatile int direct=9;
int read_ordinary(void){return ordinary;}
int read_inverse(void){return inverse;}
int read_offset(void){return offset;}
int read_negative(void){return negative;}
int read_wide(void){return wide;}
int read_direct(void){return direct;}
void set_ordinary(int x){if(x)ordinary=1;}
void set_inverse(int x){if(x)inverse=0;}
void set_offset(int x){if(x)offset=20;}
void set_negative(int x){if(x)negative=17;}
void set_wide(int x){if(x)wide=10000;}
int main(void){set_ordinary(1);set_inverse(1);set_offset(1);set_negative(1);set_wide(1);return read_ordinary()+read_inverse()+read_offset()+read_negative()+read_wide()+read_direct();}
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['before','after','globals','reader','finalizer','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 run = partial(run_labeled, commands=commands, record=a.out / 'commands.json', newline='\n')
 for case in ['poc','alias','wrong-extent','init-data','no-byte','wrong-logical']:
  folder=a.out/case;folder.mkdir(exist_ok=True);text=SOURCE
  if case=='alias':text+='asm(".local encoding_alias\\n.type encoding_alias,@object\\n.set encoding_alias,ordinary\\n.size encoding_alias,1");\n'
  if case=='init-data':text=text.replace('static int ordinary;','static int ordinary __attribute__((section(".init.data")));')
  source=folder/'source.c';source.write_text(text)
  run(['clang-18', '-g', '-O2', '-gdwarf-5', '-no-pie', source, '-o', folder / 'native'], a.out / (case + '-native' + '.log.gz'), label=case + '-native')
  if case=='wrong-extent':
   # Change only the actual ELF symbol size; never run this invalid fixture.
   native=bytearray((folder/'native').read_bytes());image=ELF(bytes(native),relocatable=False,machine=None,load_symbols=False);changed=0
   for index,section in enumerate(image.sections):
    area=section.header
    if area[1]!=2:continue
    strings=image.sections[area[6]].data
    for i,symbol in enumerate(image.symbol_entries(index)):
     name=symbol[0];end=strings.index(0,name)
     if strings[name:end]==b'ordinary':struct.pack_into('<Q',native,area[4]+i*area[9]+16,2);changed+=1
   assert changed==1;(folder/'native').write_bytes(native)
  run([a.reader.resolve(), 'vocabulary', folder / 'native', case, folder / 'old.btf'], a.out / (case + '-types' + '.log.gz'), label=case + '-types')
  run(['llvm-objcopy-18', '--add-section=.BTF=' + str(folder / 'old.btf'), folder / 'native', folder / 'image'], a.out / (case + '-image' + '.log.gz'), label=case + '-image')
  run(['clang-18', '-g', '-O2', '-target', 'bpf', '-emit-llvm', '-c', source, '-o', folder / 'source.bc'], a.out / (case + '-source' + '.log.gz'), label=case + '-source')
  for arm,encoder in [('before',a.before),('after',a.after)]:
   run([encoder.resolve(), folder / 'image', folder / 'old.btf', folder / (arm + '.btf')], a.out / (case + '-' + arm + '.log.gz'), label=case + '-' + arm)
   run(['llvm-objcopy-18', '--update-section=.BTF=' + str(folder / (arm + '.btf')), folder / 'image', folder / (arm + '-image')], a.out / (case + '-' + arm + '-image' + '.log.gz'), label=case + '-' + arm + '-image')
   values=json.loads(run([a.reader.resolve(), 'read', folder / (arm + '-image')], a.out / (case + '-' + arm + '-read' + '.log.gz'), label=case + '-' + arm + '-read').stdout)
   compressed={x['symbol']for x in values if x['encoded_contracts']}
   expected=set()if arm=='before'or case in ['no-byte','wrong-logical']else{'ordinary','inverse','offset','negative','wide'}-({'ordinary'}if case in ['alias','wrong-extent','init-data']else set())
   assert compressed==expected,(case,arm,values,expected)
   assert all(x['encoded_contracts']==1 and x['bytes']==1 and x['unsigned_cell']for x in values if x['symbol']in expected)
   run([a.reader.resolve(), 'compare', folder / 'image', folder / (arm + '-image')], a.out / (case + '-' + arm + '-types-preserved' + '.log.gz'), label=case + '-' + arm + '-types-preserved')
   result=run([a.globals.resolve(), folder / 'source.bc', folder / (arm + '-image'), folder / (arm + '.bc')], a.out / (case + '-' + arm + '-binding' + '.log.gz'), label=case + '-' + arm + '-binding');bindings=json.loads(result.stdout)
   byname={x['symbol']:x for x in bindings if'symbol'in x}
   for name in expected:assert byname[name]['status']=='uncomposed variable contract',(name,byname[name])
   assert not any(x['status']=='typed kernel symbol'for x in bindings if x.get('symbol')in {'ordinary','inverse','offset','negative','wide'})
   functions=['read_ordinary','read_inverse','read_offset','read_negative','read_wide','read_direct','set_ordinary','set_inverse','set_offset','set_negative','set_wide','main']
   run(['llvm-diff-18', folder / 'source.bc', folder / (arm + '.bc'), *functions], a.out / (case + '-' + arm + '-bodies' + '.log.gz'), label=case + '-' + arm + '-bodies')
   result=run([a.globals.resolve(), folder / 'source.bc', folder / (arm + '-image'), folder / (arm + '-strict.bc'), '--require-bound'], a.out / (case + '-' + arm + '-strict' + '.log.gz'), check=False, label=case + '-' + arm + '-strict')
   assert result.returncode==6 and not(folder/(arm+'-strict.bc')).exists()
   run([encoder.resolve(), folder / (arm + '-image'), folder / 'old.btf', folder / (arm + '-repeat.btf')], a.out / (case + '-' + arm + '-repeat' + '.log.gz'), label=case + '-' + arm + '-repeat')
   assert (folder/(arm+'-repeat.btf')).read_bytes()==(folder/(arm+'.btf')).read_bytes()
   finalized=case=='poc'and arm=='after'
   if finalized:
    shutil.copyfile(folder/(arm+'.btf'),folder/'finalized.btf')
    run([a.finalizer.resolve(), folder / (arm + '-image'), folder / 'finalized.btf', '--typed-storage'], a.out / ('finalize-poc' + '.log.gz'), label='finalize-poc')
    run(['llvm-objcopy-18', '--update-section=.BTF=' + str(folder / 'finalized.btf'), folder / (arm + '-image'), folder / 'finalized-image'], a.out / ('finalize-image' + '.log.gz'), label='finalize-image')
    described=json.loads(run([a.reader.resolve(), 'read', folder / 'finalized-image'], a.out / ('finalize-read' + '.log.gz'), label='finalize-read').stdout)
    assert {x['symbol']for x in described if x['encoded_contracts']==1}==expected
    result=run([a.globals.resolve(), folder / 'source.bc', folder / 'finalized-image', folder / 'finalized.bc'], a.out / ('finalize-binding' + '.log.gz'), label='finalize-binding')
    bindings=json.loads(result.stdout)
    assert all(x['status']=='uncomposed variable contract'for x in bindings if x.get('symbol')in expected)
   rows.append(dict(case=case,arm=arm,described_encoded_cells=len(compressed),unproved_encoded_bindings=0,source_bodies_preserved=12,strict_rc=6,finalization_checked=finalized,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
