"""Recover selected disassembly by original ELF extents, retaining old captures."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess


INSTRUCTION = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')


def table(path,rows,fields):
    with path.open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fields,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args()
    metadata = json.loads((args.input/'inputs.json').read_text())
    extents = [(name,symbol) for name,symbols in metadata['function_symbols'].items() for symbol in symbols]
    if args.dry_run:
        print(json.dumps(dict(image=metadata['image'],functions=len(extents),
                              extent_bytes=sum(r['bytes'] for _,r in extents),
                              original_focus=(args.input/'focused-disassembly.txt.gz').is_file(),
                              out=str(args.out),guest=False,compilation=False)))
        return
    args.out.mkdir(parents=True,exist_ok=True)
    old = {}
    with gzip.open(args.input/'focused-disassembly.txt.gz','rt') as stream:
        for line in stream:
            found = INSTRUCTION.match(line)
            if found:
                old[int(found[1],16)] = line.rstrip()
    image_digest = hashlib.sha256()
    with Path(metadata['image']).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            image_digest.update(block)
    manifest,transfers,missing = [],[],[]
    address_union = set()
    for index,(name,symbol) in enumerate(extents):
        begin,end = symbol['address'],symbol['address']+symbol['bytes']
        command = [metadata['objdump'],'-d','--no-show-raw-insn',
                   '--start-address='+hex(begin),'--stop-address='+hex(end),metadata['image']]
        result = subprocess.run(command,capture_output=True)
        file = f'function-{index:02d}.txt.gz'
        with gzip.open(args.out/file,'wb') as stream:
            stream.write(result.stdout)
        (args.out/f'function-{index:02d}.stderr').write_bytes(result.stderr)
        observed,inner_labels,source = {},[],None
        for line in result.stdout.decode(errors='replace').splitlines():
            label = re.match(r'^\s*([0-9a-f]+) <([^>]+)>:$',line)
            if label:
                source = label[2]
                if begin<int(label[1],16)<end:
                    inner_labels.append(source)
            found = INSTRUCTION.match(line)
            if not found:
                continue
            at,mnemonic,operand = found.groups()
            address = int(at,16)
            if not begin<=address<end:
                continue
            observed[address] = line
            if address not in old:
                missing.append(dict(function=name,address=at,source_symbol=source,original_line=line))
            if mnemonic.startswith('j') or mnemonic in ('call','callq'):
                transfers.append(dict(function=name,source_symbol=source,instruction_address=at,
                                      mnemonic=mnemonic,operand=operand,
                                      indirect=operand.startswith('*'),original_line=line))
        expected_old = {address for address in old if begin<=address<end}
        address_union.update(observed)
        manifest.append(dict(function=name,address=hex(begin),bytes=symbol['bytes'],
                             disassembly=file,returncode=result.returncode,
                             stdout_sha256=hashlib.sha256(result.stdout).hexdigest(),
                             decoded_instructions=len(observed),old_instructions=len(expected_old),
                             old_missing_instructions=len(observed.keys()-expected_old),
                             old_unmatched_addresses=len(expected_old-observed.keys()),
                             inner_symbol_labels=json.dumps(inner_labels),command=json.dumps(command)))
    fields = ['function','source_symbol','instruction_address','mnemonic','operand','indirect','original_line']
    table(args.out/'transfer-instructions.csv',transfers,fields)
    table(args.out/'indirect-transfers.csv',[r for r in transfers if r['indirect']],fields)
    table(args.out/'function-manifest.csv',manifest,list(manifest[0]))
    (args.out/'old-focus-missing-instructions.json').write_text(json.dumps(missing,indent=2)+'\n')
    summary = dict(functions=len(manifest),command_errors=sum(r['returncode']!=0 for r in manifest),
                   image_sha256=image_digest.hexdigest(),image_hash_matches_original=image_digest.hexdigest()==metadata['sha256'],
                   selected_extent_bytes=sum(r['bytes'] for _,r in extents),
                   decoded_instruction_addresses=len(address_union),
                   functions_with_old_missing_instructions=sum(r['old_missing_instructions']>0 for r in manifest),
                   old_missing_instruction_addresses=len({r['address'] for r in missing}),
                   old_addresses_not_recovered=sum(r['old_unmatched_addresses'] for r in manifest),
                   old_focus_addresses_outside_extents=len(old.keys()-address_union),
                   transfer_instructions=len(transfers),indirect_transfers=sum(r['indirect'] for r in transfers),
                   report_only=True,new_guest=False,compilation=dict(CC=0,LD=0,AR=0),
                   scope='Bounded reread of the original named ELF function extents only. Original full-image incoming-reference scan and BTF outputs are unchanged.')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':
    main()
