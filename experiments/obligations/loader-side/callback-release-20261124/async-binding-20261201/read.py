"""Read frozen-image async binding helpers, direct references and object layouts."""
import argparse
from collections import Counter, defaultdict
from bisect import bisect_right
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[5]))
from tools.aot.elf import ELF

HELPERS = ('ebpfos_ptview_work_enter','ebpfos_ptview_global_enter','ebpfos_ptview_global_exit',
           'ebpfos_ptview_irq_enter','ebpfos_ptview_irq_exit','ebpfos_ptview_mm',
           'ebpfos_rule_cache_init','ebpfos_rule_cache_init_member','ebpfos_rule_cache_resolve',
           'ebpfos_rule_cache_quiescent_inherit','kthread_use_mm','kthread_unuse_mm',
           'use_temporary_mm','unuse_temporary_mm')
FOCUS = ('__queue_work','worker_thread','process_one_work','process_scheduled_works','__schedule',
         'handle_softirqs','__do_softirq','irq_enter_rcu','irq_exit_rcu','__irq_exit_rcu',
         '__run_hrtimer','__hrtimer_run_queues','hrtimer_interrupt','hrtimer_run_softirq')
TYPES = ('work_struct','worker','hrtimer','ebpfos_rule_cache','task_struct','mm_struct')


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            value.update(block)
    return value.hexdigest()


def table(path,rows,fields):
    with path.open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fields,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',choices=('native','aot'),required=True)
    parser.add_argument('--tree',type=Path,default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--objdump',type=Path,default=Path('/usr/bin/objdump'))
    parser.add_argument('--bpftool',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args()
    image = args.tree/'inputs'/(args.image+'.vmlinux')
    bpftool = args.bpftool or args.tree/'build/tools/bpf/bpftool/bpftool'
    if args.dry_run:
        print(json.dumps(dict(image=str(image),image_present=image.is_file(),
                              objdump_present=args.objdump.is_file(),bpftool_present=bpftool.is_file(),
                              out=str(args.out),guest=False,compilation=False)))
        return
    args.out.mkdir(parents=True,exist_ok=True)
    elf = ELF(image,relocatable=False,load_data=False)
    symbols = defaultdict(list)
    for _,name,section,address,size in elf.functions():
        symbols[name].append(dict(address=address,bytes=size,section=elf.sections[section].name))
    watched = defaultdict(list)
    for name in HELPERS:
        for symbol in symbols[name]:
            watched[symbol['address']].append(name)
    ranges = sorted((s['address'],s['address']+s['bytes'],name)
                    for name in FOCUS+HELPERS for s in symbols[name])
    range_starts = [r[0] for r in ranges]
    def selected_owner(address):
        index = bisect_right(range_starts,address)-1
        return ranges[index][2] if index>=0 and address<ranges[index][1] else None
    globals_kept = []
    for symbol in elf.symbols:
        name = elf.symbol_name(symbol)
        if name in ('init_mm','cpu_tlbstate'):
            globals_kept.append(dict(name=name,address=symbol[4],bytes=symbol[5]))
    metadata = dict(image=str(image),bytes=image.stat().st_size,sha256=digest(image),
                    function_symbols={n:symbols[n] for n in HELPERS+FOCUS},globals=globals_kept,
                    objdump=str(args.objdump),objdump_sha256=digest(args.objdump),
                    bpftool=str(bpftool),bpftool_sha256=digest(bpftool))
    (args.out/'inputs.json').write_text(json.dumps(metadata,indent=2)+'\n')
    incoming,indirect,body_headers = [],[],Counter()
    scan_hash,scan_bytes,scan_lines,instructions = hashlib.sha256(),0,0,0
    source,selected_function = None,None
    header = re.compile(r'^\s*([0-9a-f]+) <([^>]+)>:$')
    instruction = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
    command = [str(args.objdump),'-d','--no-show-raw-insn',str(image)]
    with (args.out/'objdump.stderr').open('wb') as errors, gzip.open(args.out/'focused-disassembly.txt.gz','wt') as focused:
        process = subprocess.Popen(command,stdout=subprocess.PIPE,stderr=errors)
        for raw in process.stdout:
            scan_hash.update(raw)
            scan_bytes += len(raw)
            scan_lines += 1
            line = raw.decode(errors='replace').rstrip('\n')
            found = header.match(line)
            if found:
                source = found[2]
                selected_function = selected_owner(int(found[1],16))
                if source in FOCUS+HELPERS:
                    body_headers[source] += 1
            found = instruction.match(line)
            if found:
                selected_function = selected_owner(int(found[1],16))
            if selected_function:
                focused.write(line+'\n')
            if not found:
                continue
            instructions += 1
            at,mnemonic,operand = found.groups()
            if mnemonic not in ('call','callq','jmp','jmpq'):
                continue
            if operand.startswith('*'):
                if selected_function:
                    indirect.append(dict(source_symbol=source,selected_function=selected_function,instruction_address=at,
                                         mnemonic=mnemonic,operand=operand,original_line=line))
                continue
            target = re.match(r'([0-9a-f]+)\b',operand)
            if target and int(target[1],16) in watched:
                incoming.append(dict(source_symbol=source,instruction_address=at,mnemonic=mnemonic,
                                     target_address=target[1],target_names=watched[int(target[1],16)],
                                     original_line=line))
        dump_rc = process.wait()
    (args.out/'direct-incoming.json').write_text(json.dumps(incoming,indent=2)+'\n')
    table(args.out/'selected-indirect-transfers.csv',indirect,
          ['source_symbol','selected_function','instruction_address','mnemonic','operand','original_line'])
    count_rows = []
    for name in HELPERS:
        rows = [r for r in incoming if name in r['target_names']]
        count_rows.append(dict(image=args.image,function=name,symbols=len(symbols[name]),
                               direct_calls=sum(r['mnemonic'].startswith('call') for r in rows),
                               direct_jumps=sum(r['mnemonic'].startswith('jmp') for r in rows),
                               source_symbols=';'.join(sorted({r['source_symbol'] or '' for r in rows}))))
    table(args.out/'direct-incoming-counts.csv',count_rows,
          ['image','function','symbols','direct_calls','direct_jumps','source_symbols'])
    btf_command = [str(bpftool),'-j','btf','dump','file',str(image),'format','raw']
    btf = subprocess.run(btf_command,capture_output=True)
    with gzip.open(args.out/'image-btf.json.gz','wb') as stream:
        stream.write(btf.stdout)
    (args.out/'bpftool.stderr').write_bytes(btf.stderr)
    layouts = []
    if btf.returncode==0:
        layouts = [r for r in json.loads(btf.stdout)['types'] if r.get('kind')=='STRUCT' and r.get('name') in TYPES]
    (args.out/'selected-layouts.json').write_text(json.dumps(layouts,indent=2)+'\n')
    fields = [dict(image=args.image,type_id=r['id'],structure=r['name'],bytes=r['size'],
                   member=m['name'],member_type_id=m['type_id'],bits_offset=m['bits_offset'])
              for r in layouts for m in r.get('members',[])]
    table(args.out/'selected-layout-members.csv',fields,
          ['image','type_id','structure','bytes','member','member_type_id','bits_offset'])
    summary = dict(image=args.image,objdump_returncode=dump_rc,btf_returncode=btf.returncode,
                   objdump_stdout_sha256=scan_hash.hexdigest(),objdump_stdout_bytes=scan_bytes,objdump_stdout_lines=scan_lines,
                   decoded_instruction_lines=instructions,focused_body_headers=dict(body_headers),
                   missing_focus_symbols=[n for n in FOCUS if not symbols[n]],
                   btf_stdout_bytes=len(btf.stdout),btf_stdout_sha256=hashlib.sha256(btf.stdout).hexdigest(),
                   selected_layouts=[dict(name=r['name'],type_id=r['id'],bytes=r['size'],members=len(r.get('members',[]))) for r in layouts],
                   direct_incoming=count_rows,selected_indirect_transfers=len(indirect),
                   commands=[command,btf_command],report_only=True,new_guest=False,
                   compilation=dict(CC=0,LD=0,AR=0),
                   scope='Static decoded direct call/unconditional-jump references and selected BTF layouts. Indirect callers, runtime modules, dynamic replacement code and actual callback view choices are not counted as incoming direct references.')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(dict(image=args.image,objdump_returncode=dump_rc,btf_returncode=btf.returncode,
                         decoded_instruction_lines=instructions,direct_incoming=count_rows,
                         selected_layouts=summary['selected_layouts'])))


if __name__=='__main__':
    main()
