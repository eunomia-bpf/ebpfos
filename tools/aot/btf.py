"""Bind materialized BTF IDs to the final image, never to the build guest."""
import csv
import io
import subprocess

from tools.aot.elf import ELF, object_input

TABLE_TYPES = {'__bug_table': 'bug_entry', '.altinstructions': 'alt_instr',
               '__jump_table': 'jump_entry', '__ex_table': 'exception_table_entry',
               '.static_call_sites': 'static_call_site'}


def required_ids(entries, *, loaded_inputs=None):
    loaded_inputs = {} if loaded_inputs is None else loaded_inputs
    names = set()
    for entry in entries or []:
        obj = object_input(entry['object'], loaded_inputs)
        for symbol, section in zip(obj.symbols, obj.symbol_sections):
            name = obj.symbol_name(symbol)
            if section == 0 and name.startswith('__ebpfos_btf_id_'):
                names.add(name)
    return names


def resolve(tool, image, names):
    if not names:
        return {}
    output = subprocess.check_output([str(tool), str(image)],
                                     input='\n'.join(sorted(names))+'\n', text=True)
    return {row['symbol']: int(row['id']) for row in csv.DictReader(io.StringIO(output))}


def record_sizes(tool, image):
    native = ELF(image, relocatable=False)
    present = {s.name for s in native.sections if s.data}
    wanted = {name: typ for name, typ in TABLE_TYPES.items() if name in present}
    if not wanted:
        return {}
    output = subprocess.check_output([str(tool), '--sizes', str(image)],
                                     input='\n'.join(sorted(set(wanted.values())))+'\n', text=True)
    sizes = {row['symbol']: int(row['id']) for row in csv.DictReader(io.StringIO(output))}
    return {name: sizes[typ] for name, typ in wanted.items()}
