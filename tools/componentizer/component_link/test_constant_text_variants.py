"""Constant bodies cannot discharge mutable native-text choices."""

import argparse,json,subprocess,tempfile

from pathlib import Path


def main():
    global a, accepted, assembly, d, dynamic, index, name, p, r, report, row, source, temp, tests
    p=argparse.ArgumentParser()
    p.add_argument('tool',type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory()as temp:
     d=Path(temp);assembly=d/'image.S';assembly.write_text('''
.text
.globl plain
.type plain,@function
plain: xorl %eax,%eax; ret
.size plain,.-plain
.globl variant
.type variant,@function
variant: 1: nop; xorl %eax,%eax; ret
.size variant,.-variant
.globl jump
.type jump,@function
jump: 2: nop; xorl %eax,%eax; ret
.size jump,.-jump
.globl static_call
.type static_call,@function
static_call: 3: nop; xorl %eax,%eax; ret
.size static_call,.-static_call
.section .altinstructions,"a"
.long 1b-.
.long 1b-.
.long 324
.byte 1,1
.section __jump_table,"aw"
.long 2b-.
.long 2b-.
.quad 0
.section .static_call_sites,"a"
.long 3b-.
.long 0
''')
     subprocess.run(['clang-18','-c',assembly,'-o',d/'image.o'],check=True)
     subprocess.run(['ld.lld-18','-e','plain','-Ttext=0x100000',d/'image.o','-o',d/'image'],check=True)
     tests=[('plain',False,True),('variant',False,False),('jump',False,False),('static_call',False,False),('variant',True,True)]
     for index,(name,dynamic,accepted)in enumerate(tests):
      source=d/f'{index}.ll';source.write_text('define i1 @'+name+'(i1 %x) { ret i1 '+('%x'if dynamic else'false')+' }')
      report=d/f'{index}.json';r=subprocess.run([a.tool.resolve(),source,d/'image',name,report],capture_output=True)
      row=json.loads(report.read_text());assert (r.returncode==0)==accepted and row['accepted']==accepted,(name,row,r.stderr)
      if not accepted:assert len(row['sites'])==1 and row['refusal']=='constant_source_has_unresolved_native_text_variants',row
      print(name,'dynamic'if dynamic else'constant','accept'if accepted else'refuse')
