"""Install pinned kprog and prepare actual KOperation proof inputs.

Each immediate source directory is an archive of the tree object selected by
the pinned commit. This avoids transferring the upstream historical results
directory (over seven GB). Root-level files come from the same commit's raw
HTTPS endpoint. Tracked analysis and theorem patches are recorded with their
affected proof inputs. Nothing builds in this source prefix.
"""
import argparse
import copy
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import csv
from dataclasses import asdict, replace
import gzip
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import time
import traceback
import urllib.request


REPOSITORY = 'eunomia-bpf/bpf-benchmark'
COMMIT = '1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722'
API = 'https://api.github.com/repos/' + REPOSITORY
RAW = 'https://raw.githubusercontent.com/' + REPOSITORY + '/' + COMMIT
PREFIX = Path('/workspaces/store/tools') / ('kprog-' + COMMIT)


def read_json(url):
    with urllib.request.urlopen(url) as response:
        return json.load(response)


def sources():
    commit = read_json(API + '/git/commits/' + COMMIT)
    root = read_json(API + '/git/trees/' + commit['tree']['sha'])['tree']
    kprog = next(item for item in root if item['path'] == 'kprog')
    entries = read_json(API + '/git/trees/' + kprog['sha'])['tree']
    result = []
    for entry in entries:
        if entry['path'] == 'results':
            continue  # Upstream measurements are not dependencies of this tool.
        relative = 'kprog/' + entry['path']
        archive = entry['type'] == 'tree'
        url = ('https://codeload.github.com/' + REPOSITORY + '/tar.gz/' + entry['sha']
               if archive else RAW + '/' + relative)
        result.append(dict(path=relative, archive=archive, url=url))
    result.append(dict(path='LICENSE', archive=False, url=RAW + '/LICENSE'))
    # The simulator includes this public interface from its sibling directory.
    interface = 'kinsn/module/include/native_lab_input.h'
    result.append(dict(path=interface, archive=False, url=RAW + '/' + interface))
    # The unmodified encoder reads helper declarations even for MOV. Follow
    # the upstream gitlink rather than substituting this kernel's headers.
    vendor = next(item for item in root if item['path'] == 'vendor')
    dependencies = read_json(API + '/git/trees/' + vendor['sha'])['tree']
    libbpf = next(item for item in dependencies if item['path'] == 'libbpf')
    result.append(dict(path='vendor/libbpf', archive=True,
                       url='https://codeload.github.com/libbpf/libbpf/tar.gz/' + libbpf['sha']))
    return result


def encoder_module():
    path = PREFIX/'kprog/x86/micro-prog/generate_micro_sim_proofs.py'
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location('kprog_encoder', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def fidelity_module():
    path = PREFIX/'kprog/fidelity/generate.py'
    sys.path.insert(0,str(path.parent))
    spec = importlib.util.spec_from_file_location('kprog_fidelity',path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def operation_inputs(tree, ranking, output, *, jobs, family=None):
    """Prepare a whole observed family for the unmodified kprog encoder.

    Translation is an intermediate result. No row claims verifier acceptance
    or ISA refinement, and no compiled unit or canonical package is written.
    """
    from tools.aot.elf import ELF
    from tools.aot.link import write_tiers
    from tools.aot.native_sequence import native_records
    encoder = encoder_module()
    inventory = json.loads((ranking/'inline-mc.json').read_text())
    ranks = list(csv.DictReader((ranking/'family-ranking.csv').open()))
    family = family or ranks[0]['family']
    selected = (None if family == '*' else
                next(set(row['function_names']) for row in inventory['families']
                     if row['opcode'] == family))
    rows = [row for row in json.loads((tree/'units/compilation.json').read_text())
            if row['stage'] == 'compiled' and (selected is None or row['function'] in selected)]
    output.mkdir(parents=True, exist_ok=True)

    def inspect(row):
        folder = output/str(row['id'])
        folder.mkdir(exist_ok=True)
        record_rows = []
        program = ELF(row['object'], machine=247, load_symbols=False)
        for offset, header, payload in native_records(program):
            native = folder/(str(offset)+'.o')
            native.write_bytes(payload)
            command = ['objdump', '-dr', '-j', '.text', '--insn-width=16', '-Mintel', str(native)]
            decoded = subprocess.run(command, capture_output=True, text=True)
            (folder/(str(offset)+'.asm')).write_text(decoded.stdout+decoded.stderr)
            instructions = encoder.parse_asm_text(decoded.stdout) if decoded.returncode == 0 else []
            emitted, errors = [], []
            if decoded.returncode or not instructions:
                errors.append('native disassembly unavailable')
            addresses = {instruction.addr for instruction in instructions}
            if instructions:
                addresses.add(instructions[-1].end_addr)
            for number, instruction in enumerate(instructions):
                try:
                    lines = []
                    encoder.append_branch_or_ret(lines, instruction, addresses,
                        next_addr=(instructions[number+1].addr if number+1 < len(instructions)
                                   else instruction.end_addr))
                    try:
                        encoded = asdict(encoder.encode(instruction, {}))
                    except (ValueError, KeyError, NotImplementedError):
                        encoded = None  # Branches, RET and UD2 use the full renderer.
                    emitted.append(dict(instruction=asdict(instruction), encoded=encoded,
                                        statement='\n'.join(lines)))
                except (ValueError, KeyError, NotImplementedError) as error:
                    errors.append(str(error))
            (folder/(str(offset)+'.json')).write_text(json.dumps(dict(
                command=command, instructions=emitted, errors=errors), indent=2)+'\n')
            record_rows.append(dict(id=row['id'], function=row['function'], offset=offset,
                                    object=row['object'], read_mask=header[11], write_mask=header[12],
                                    machine_mnemonics='; '.join(sorted({i.mnemonic for i in instructions})),
                                    status='translation_unavailable' if errors else 'translated',
                                    reason='; '.join(errors), label='trusted'))
        return dict(id=row['id'], function=row['function'], family=family,
                    records=len(record_rows), translated=sum(r['status']=='translated' for r in record_rows),
                    label='trusted', reason=('kprog refinement and verifier load pending' if record_rows else
                                            'no native-sequence record in retained compiled unit')), record_rows

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(inspect, rows))
    definitions = [row for row, _ in results]
    records = [row for _, rows in results for row in rows]
    write_tiers(output/'definitions.csv', definitions,
                fieldnames=['id','function','family','records','translated','label','reason'])
    write_tiers(output/'records.csv', records,
                fieldnames=['id','function','offset','object','read_mask','write_mask','machine_mnemonics','status','reason','label'])
    owners = {}
    for row in records:
        for mnemonic in row['machine_mnemonics'].split('; '):
            if mnemonic:
                owners.setdefault(mnemonic, set()).add(row['function'])
    write_tiers(output/'family-ranking.csv',
                [dict(mnemonic=mnemonic, definitions=len(names)) for mnemonic, names in
                 sorted(owners.items(), key=lambda item: (-len(item[1]), item[0]))],
                fieldnames=['mnemonic','definitions'])
    receipt = dict(family=family, definitions=len(definitions), records=len(records),
                   translations=dict(Counter(row['status'] for row in records)),
                   compiler_results=str(tree/'units/compilation.json'), kprog_commit=COMMIT,
                   scope='unmodified kprog full instruction renderer for actual Source native records; no refinement or load verdict')
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt), flush=True)


def apply_source_patch(patch,output,state):
    """Apply a tracked upstream source edit once, keeping the provider's log."""
    patch = Path(patch).resolve()
    state.mkdir(parents=True,exist_ok=True)
    applied = state/(patch.name+'.applied')
    if applied.is_file() and applied.stat().st_mtime >= patch.stat().st_mtime:
        (output/(patch.stem+'-apply.log')).write_text('Retained applied input: '+str(patch)+'\n')
        return
    command = ['patch','--batch','--no-backup-if-mismatch','-p1','-i',str(patch)]
    present = subprocess.run([*command,'--reverse','--dry-run','--force'],cwd=PREFIX,capture_output=True,text=True)
    with (output/(patch.stem+'-apply.log')).open('w') as stream:
        if present.returncode == 0:
            stream.write('Already applied: '+str(patch)+'\n')
        else:
            subprocess.run([*command,'--forward'],cwd=PREFIX,stdout=stream,stderr=subprocess.STDOUT,check=True)
    applied.touch()


def linked_operation_inputs(tree, inputs, output, jobs, *, repair=None, empty_stream_fix=False):
    """Run actual records through the full upstream proof-link input stage.

    A sized entry symbol supplies the record boundary that native-link needs;
    the canonical compiled unit and its native bytes are never overwritten.
    """
    from tools.aot.elf import ELF
    from tools.aot.link import write_tiers,read_tiers
    output.mkdir(parents=True,exist_ok=True)
    patch = Path(__file__).resolve().parents[3]/'experiments/verifier/2026-11-08-raise-verified/kprog-empty-stream.patch'
    if empty_stream_fix:
        apply_source_patch(patch,output,tree/'build/tools/kprog/patches')
    encoder = encoder_module()
    linker = tree/'build/tools/kprog/release/native-link'
    selected = [row for page in sorted(inputs.glob('records*.csv')) for row in csv.DictReader(page.open())]
    retained = []
    if repair is not None:
        previous = read_tiers(repair/'records.csv')
        failed = {(row['id'],row['offset']) for row in previous if row['status'] == 'pipeline_bug'}
        selected = [row for row in selected if (row['id'],row['offset']) in failed]
        retained = [dict(row,artifact=row.get('artifact') or str(repair/row['id']/row['offset']))
                    for row in previous if row['status'] != 'pipeline_bug']

    def link_one(row):
        folder = output/row['id']/row['offset']
        folder.mkdir(parents=True,exist_ok=True)
        image = ELF(inputs/row['id']/(row['offset']+'.o'))
        text = next(i for i,s in enumerate(image.sections) if s.name == '.text')
        before = image.sections[text].data
        image.add_global('__kprog_record_entry',text,0,len(before))
        image.symbols[-1][1] = 0x12
        native = folder/'operation.native.o'
        image.write(native)
        proof = folder/'operation.proof.o'
        command = [str(linker),'--input',str(native),'--symbol','__kprog_record_entry',
                   '--mode','proof','--preserve-entry-abi','--output',str(proof)]
        (folder/'command.json').write_text(json.dumps(command)+'\n')
        result = subprocess.run(command,capture_output=True,text=True)
        (folder/'native-link.log').write_text(result.stdout+result.stderr)
        status,error,after_size,objects = 'link_unavailable',result.stderr.strip(),'',0
        if result.returncode == 0:
            try:
                entry,functions,end,rodata = encoder.parse_proof_object_program('operation',folder)
                source = encoder.render_program('operation',entry,functions,kind='xdp',exit_addr=end,rodata16=rodata)
                (folder/'operation.bpf.c').write_text(source)
                after = ELF(proof,load_symbols=False)
                after_size = len(next(s.data for s in after.sections if s.name == '.text'))
                objects = len(rodata)
                status,error = 'linked_and_rendered',''
            except (ValueError,KeyError,NotImplementedError,RuntimeError,subprocess.CalledProcessError) as failure:
                status,error = 'linked_render_unavailable',str(failure)
        return dict(id=row['id'],function=row['function'],offset=row['offset'],
                    families=row['machine_mnemonics'],status=status,returncode=result.returncode,
                    original_bytes=len(before),linked_bytes=after_size,readonly_objects=objects,
                    reason=error,label='trusted',artifact=str(folder))
    def link(row):
        try:
            return link_one(row)
        except Exception as failure:
            folder = output/row['id']/row['offset']
            folder.mkdir(parents=True,exist_ok=True)
            (folder/'pipeline-error.log').write_text(traceback.format_exc())
            return dict(id=row['id'],function=row['function'],offset=row['offset'],
                        families=row['machine_mnemonics'],status='pipeline_bug',returncode='',
                        original_bytes='',linked_bytes='',readonly_objects='',
                        reason=type(failure).__name__+': '+str(failure),label='trusted',artifact=str(folder))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        records = retained+list(pool.map(link,selected))
    write_tiers(output/'records.csv',records,
                fieldnames=['id','function','offset','families','status','returncode','original_bytes',
                            'linked_bytes','readonly_objects','reason','label','artifact'])
    receipt = dict(records=len(records),definitions=len({row['id'] for row in records}),
                   statuses=dict(Counter(row['status'] for row in records)),kprog_commit=COMMIT,
                   inputs=str(inputs),linker=str(linker),
                   retained_records=len(retained),attempted_records=len(selected),
                   repaired_from=str(repair) if repair is not None else None,
                   source_patch=str(patch) if empty_stream_fix else None,
                   scope='upstream proof-link and renderer input stage; entry boundary is fixture metadata; original compiled definitions unchanged; no verifier or ISA-fidelity verdict')
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt),flush=True)
    if receipt['statuses'].get('pipeline_bug'):
        raise RuntimeError('upstream proof-link pipeline errors; all record outcomes retained in '+str(output/'records.csv'))


def operation_observations(tree, inputs, output, *, family='mov-gs'):
    """Compare observed instruction bytes with the unmodified kprog statement."""
    from tools.aot.elf import ELF
    encoder = encoder_module()
    fidelity = fidelity_module()
    forms, unavailable = {}, []
    for page in sorted(inputs.glob('records*.csv')):
        for row in csv.DictReader(page.open()):
            folder = inputs/row['id']
            record = json.loads((folder/(row['offset']+'.json')).read_text())
            if len(record['instructions']) != 1:
                continue
            instruction = record['instructions'][0]
            opcode = (instruction['encoded'] or {}).get('op')
            matches = (opcode == 'X86_OP_LEA' if family in ('lea','lea-code') else
                       opcode == 'X86_OP_MOV_LOAD' and
                       any('gs:' in operand for operand in instruction['instruction']['operands']))
            if not matches:
                continue
            image = ELF(folder/(row['offset']+'.o'))
            text = next(section.data for section in image.sections if section.name == '.text')
            relocations = []
            for index, section in enumerate(image.sections):
                if section.header[1] not in (4, 9) or image.sections[section.header[7]].name != '.text':
                    continue
                for at, info, addend in image.relocation_entries(index):
                    target = image.symbol_sections[info >> 32]
                    symbol = image.symbols[info >> 32]
                    if not target or info & 0xffffffff != 2:
                        unavailable.append(dict(id=row['id'], offset=row['offset'], function=row['function'],
                                                reason='native relocation needs its resident target'))
                        relocations = None
                        break
                    obj = image.sections[target]
                    relocations.append(dict(offset=at, addend=addend+symbol[4],
                                            symbol=image.symbol_name(symbol) or obj.name,
                                            section=obj.name, size=obj.header[5], flags=obj.header[2]))
                if relocations is None:
                    break
            if relocations is None:
                continue
            native_insn = encoder.NativeInsn(**instruction['instruction'])
            code_address = encoder.code_address(native_insn)
            if family == 'lea-code':
                if relocations or code_address not in {native_insn.addr,native_insn.end_addr}:
                    continue
                lines = []
                encoder.append_branch_or_ret(lines,native_insn,{native_insn.addr,native_insn.end_addr},
                                             next_addr=native_insn.end_addr)
                instruction = dict(instruction,statement='\n'.join(lines))
            if family == 'lea' and not relocations and code_address is not None:
                unavailable.append(dict(id=row['id'], offset=row['offset'], function=row['function'],
                                        reason='whole-program code-address relation required; direct encoder alone is insufficient'))
                continue
            shape = (text, tuple(tuple(sorted(relocation.items())) for relocation in relocations))
            form = forms.setdefault(shape, dict(instruction=instruction, relocations=relocations, owners=[]))
            if family == 'lea-code':
                form.update(code_address=code_address, code_destination=encoder.reg_info(native_insn.operands[0])[0])
            form['owners'].append(dict(id=row['id'], offset=row['offset'], function=row['function']))
    build = tree/'build/tools/kprog'
    build.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    registers = ['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi']+[f'r{i}' for i in range(8,16)]
    code = [f'#include "{PREFIX}/kprog/fidelity/driver.h"',
            '#define X86_SIM_ENABLE_STACK 1', f'#include "{PREFIX}/kprog/x86/x86_sim_local_bpf.h"',
            'extern uint64_t native_stack_base;',
            'struct kprog_code_relation { unsigned reg; uint64_t token; const unsigned char *address; };']
    assembly = ['.intel_syntax noprefix', '.text']
    metadata = []
    for index, ((text, _), form) in enumerate(sorted(forms.items())):
        step = form['instruction']['statement']
        body = '.byte '+','.join(str(byte) for byte in text)
        if form['relocations']:
            bindings = {}
            for number, relocation in enumerate(form['relocations']):
                name = f'kprog_object_{index}_{number}'
                code += [f'const unsigned char {name}[{relocation["size"]}] = {{0}};']
                bindings[relocation['symbol']] = '&'+name
                body += (f'\n.reloc native_pc_{index}+{relocation["offset"]},R_X86_64_PC32,'+
                         name+f'+({relocation["addend"]})')
            native_insn = encoder.NativeInsn(**form['instruction']['instruction'])
            step = encoder.direct_step_statement(encoder.encode(native_insn, bindings))
        code += [f'extern void native_{index}(struct state *);',
                 f'extern unsigned char native_pc_{index}, native_next_{index};',
                 f'static void sim_{index}(struct state *s) {{',
                 'X86_SIM_L_DECLARE_STATE(); X86_SIM_L_DECLARE_STACK();',
                 '__u8 __x86_sim_abi_kind = KPROG_ABI_KIND_XDP;',
                 '__x86_native_stack_base = native_stack_base;']
        code += [f'__x86_{reg}.ptr=(void *)(uintptr_t)s->r[{number}];'
                 for number, reg in enumerate(registers)]
        code += [step+';']
        if family == 'lea-code':
            code += [f's->r[16]=X86_SIM_L_REG_TAG({form["code_destination"]});']
        code += [f's->r[{number}]='+('(uintptr_t)__x86_rsp.ptr;' if reg == 'rsp' else
                                    f'X86_SIM_L_READ_REG({number});')
                 for number, reg in enumerate(registers)]
        code += ['}']
        assembly += [fidelity.native_wrapper('x86', index, body)]
        metadata.append(dict(form=index, native_bytes=list(text), **form))
    if not metadata:
        raise ValueError('retained family has no executable single-instruction form')
    code += ['const struct form forms[] = {']
    mode = 3 if family == 'lea-code' else 2 if family == 'lea' else 1
    code += ['{"", "", native_'+str(index)+', sim_'+str(index)+f', 0, 64, 0, {mode}, 0, 0'+ '},'
             for index in range(len(metadata))]
    code += ['};', 'const unsigned form_count=sizeof(forms)/sizeof(forms[0]);']
    code += ['const struct kprog_code_relation code_relations[] = {']
    for index, form in enumerate(metadata):
        if family == 'lea-code':
            prefix = 'pc' if form['code_address']==form['instruction']['instruction']['addr'] else 'next'
            code += [f'{{{form["code_destination"]},{form["code_address"]},&native_{prefix}_{index}}},']
        else:
            code += ['{0,0,0},']
    code += ['};']
    assembly += ['.section .note.GNU-stack,"",@progbits']
    (build/'kprog-operations.h').write_text('\n'.join(code)+'\n')
    (build/'segment.S').write_text('\n'.join(assembly)+'\n')
    (output/'forms.json').write_text(json.dumps(metadata, indent=2)+'\n')
    (output/'unavailable.json').write_text(json.dumps(unavailable, indent=2)+'\n')
    run_operation_observer(tree,output,subject=family)
    print(json.dumps(dict(forms=len(metadata), records=sum(len(row['owners']) for row in metadata),
                          result=('LEA code-address relation agrees' if family == 'lea-code' else
                                  'LEA GPR observations agree' if family == 'lea' else
                                  'GS=0 agrees; GS=32 differs from unmodified kprog'),
                          scope='concrete GPR observations, not a universal KOperation proof')), flush=True)


def run_operation_observer(tree,output,*,subject,workers=1,oracle_sources=(),bpf_model=None):
    """Compile the shared observation fixture and retain its real guest run."""
    from tools.kvm_guest import guest
    build = tree/'build/tools/kprog'
    build.mkdir(parents=True,exist_ok=True)
    output.mkdir(parents=True,exist_ok=True)
    source = Path(__file__).resolve().parents[3]/'experiments/verifier/2026-11-08-raise-verified/kops_segment_controls.c'
    command = ['cc', '-O1', '-static', '-I'+str(build), '-I'+str(PREFIX/'vendor/libbpf/src'),
               '-I'+str(PREFIX/'vendor/libbpf/include/uapi'), str(source), str(build/'segment.S'),
               '-o', str(build/'segment-control')]
    if bpf_model:
        root=Path(__file__).resolve().parents[3]
        command += ['-I'+str(root/'kernel/tools/lib'),
                    str(tree/'build/tools/bpf/bpftool/libbpf/libbpf.a'),'-lelf','-lz','-lzstd']
    programs=[]
    if oracle_sources:
        for index,source in enumerate(oracle_sources):
            binary=build/source.stem
            command=['cc','-O2','-static','-I'+str(PREFIX/'kprog/formal'),
                     '-I'+str(PREFIX),'-I'+str(PREFIX/'vendor/libbpf/src'),
                     '-I'+str(PREFIX/'vendor/libbpf/include/uapi'),str(source),'-o',str(binary)]
            programs.append((f'check-{index}',binary,command))
    else:
        programs.append(('check',build/'segment-control',command))
    def compile_program(program):
        key,binary,command=program
        stem=key if oracle_sources else 'build'
        (output/(stem+'.json')).write_text(json.dumps(command)+'\n')
        with (output/(stem+'.log')).open('wb') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    models=list(bpf_model) if bpf_model else []
    def compile_model(item):
        index,source=item
        stem=f'model-{index}'
        with gzip.open(output/(stem+'.bpf.c.gz'),'wb') as stream:
            stream.write(source.read_bytes())
        command=['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-ffreestanding',
                 '-I'+str(build),'-I'+str(PREFIX/'vendor/libbpf/src'),
                 '-I'+str(PREFIX/'vendor/libbpf/include/uapi'),'-I/usr/include/x86_64-linux-gnu',
                 '-c',str(source),'-o',str(build/(stem+'.o'))]
        (output/(stem+'-build.json')).write_text(json.dumps(command)+'\n')
        with (output/(stem+'-build.log')).open('wb') as log:
            subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
        with gzip.open(output/(stem+'.o.gz'),'wb') as stream:
            stream.write((build/(stem+'.o')).read_bytes())
    with ThreadPoolExecutor(max_workers=min(os.cpu_count() or 1,len(programs)+len(models))) as pool:
        model_jobs=[pool.submit(compile_model,item) for item in enumerate(models)]
        list(pool.map(compile_program,programs))
        for model in model_jobs:
            model.result()
    files={key:binary for key,binary,_ in programs}
    script='/check > /output/check.csv 2> /output/check.stderr\necho $? > /output/check.rc\n'
    if bpf_model:
        files.update({f'model-{index}.o':build/f'model-{index}.o' for index in range(len(models))})
        script=f'/check --bpf-observer {workers} > /output/controller.stdout 2> /output/controller.stderr\n'
        script+='echo $? > /output/check.rc\n'
    elif oracle_sources:
        script=''.join(f'/{key} > /output/{key}.txt 2> /output/{key}.stderr &\npid_{index}=$!\n'
                       for index,(key,_,_) in enumerate(programs))
        script+='result=0\n'+''.join(f'wait "$pid_{index}" || result=1\n' for index in range(len(programs)))
        script+='echo "$result" > /output/check.rc\n'
    elif workers > 1:
        # Each process owns its native stack marker and GS state. Threads
        # would race on the upstream observer's native_stack_base global.
        script=''.join(f'/check {index} {workers} > /output/check-{index}.csv '
                       f'2> /output/check-{index}.stderr &\npid_{index}=$!\n'
                       for index in range(workers))
        script+='result=0\n'+''.join(f'wait "$pid_{index}" || result=1\n' for index in range(workers))
        script+='echo "$result" > /output/check.rc\n'
    guest(build, output, tree/'inputs/native.bzImage', files, script,
          'run', memory_mib=2048, cpus=4, timeout_seconds=180)
    status = gzip.decompress((output/'run/check.rc.gz').read_bytes()).decode().strip()
    if status != '0':
        raise RuntimeError(subject+' observation control failed: '+status)


def register_observations(tree,output,jobs,*,stack_aliases=False,dispatch=False,bpf=False):
    """Compare the actual C register-width adapter with processor MOVs."""
    from tools.aot.export import csv_rows
    fidelity=fidelity_module()
    build=tree/'build/tools/kprog'
    build.mkdir(parents=True,exist_ok=True)
    output.mkdir(parents=True,exist_ok=True)
    registers=['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi']+[f'r{i}' for i in range(8,16)]
    offsets={reg:-(reg%5)*8 for reg in range(16) if reg!=4}
    forms=[(width,dst,src,0,0) for width in (8,16,32,64) for dst in range(16)
           for src in (dst,(dst+1)%16)]
    # Legacy high-byte lanes cannot coexist with a REX prefix. Cover alias,
    # distinct-register and mixed high/low writes in the encodable bank.
    forms += [(8,dst,src,dshift,sshift) for dst in range(4)
              for src,dshift,sshift in ((dst,8,8),((dst+1)%4,8,8),(dst,8,0),(dst,0,8))]
    model_chunks=[list(range(index,len(forms),max(1,min(jobs,16))))
                  for index in range(max(1,min(jobs,16)))] if bpf else []
    code=[f'#include "{PREFIX}/kprog/fidelity/driver.h"',
          '#define X86_SIM_ENABLE_STACK 1',f'#include "{PREFIX}/kprog/x86/x86_sim_local_bpf.h"',
          '#ifdef KOPS_MODEL_BPF',
          '#define native_stack_base (((struct model_observation *)s)->native_base)',
          '#undef X86_SIM_L_ENTRY_STACK_BASE',
          '#define X86_SIM_L_ENTRY_STACK_BASE() native_stack_base',
          '#undef X86_SIM_L_UNSPECIFIED', '#define X86_SIM_L_UNSPECIFIED() 0ULL',
          '#else', 'extern uint64_t native_stack_base;', '#endif',
          'struct kprog_code_relation {unsigned reg;uint64_t token;const unsigned char *address;};']
    if bpf:
        # The upstream simulator's BPF helper header and the host loader
        # both declare libbpf_tristate. Keep the helper enum private to the
        # host observation translation unit; the BPF source stays unchanged.
        code=['#ifndef KOPS_MODEL_BPF',
              '#define libbpf_tristate kprog_helper_tristate',
              '#define TRI_NO KPROG_HELPER_TRI_NO',
              '#define TRI_YES KPROG_HELPER_TRI_YES',
              '#define TRI_MODULE KPROG_HELPER_TRI_MODULE','#endif',*code]
        code += ['#define KOPS_REGISTER_BPF 1',f'#define KOPS_MODEL_OBJECTS {len(model_chunks)}',
                 'struct register_arguments { uint32_t destination,input,width,aux; };',
                 'struct model_observation { struct state state; uint64_t native_base; struct register_arguments args; };']
    if dispatch:
        code += ['#ifndef KOPS_MODEL_BPF','unsigned long native_lab_entry_input(unsigned int kind) {',
                 'return kind==NATIVE_LAB_INPUT_SP ? native_stack_base : 0;', '}','#endif']
    assembly=['.intel_syntax noprefix','.text']
    metadata=[]
    for index,(width,dst,src,dshift,sshift) in enumerate(forms):
        prefix=[]
        if width==16:
            prefix.append(0x66)
        if dshift or sshift:
            destination,source=dst+(4 if dshift else 0),src+(4 if sshift else 0)
        else:
            rex=0x40+(8 if width==64 else 0)+4*(src//8)+dst//8
            if width in (8,64) or rex!=0x40:
                prefix.append(rex)
            destination,source=dst%8,src%8
        octets=bytes(prefix+[0x88 if width==8 else 0x89,0xc0+8*source+destination])
        # LEA seeds the architectural inputs from the wrapper's actual SP,
        # preserving flags. The C side uses the corresponding private-arena
        # pointers and STACK tags, rather than guessing a numeric stack base.
        setup=([f'lea {registers[reg]}, [rsp{offset:+d}]' for reg,offset in offsets.items()]
               if stack_aliases else [])
        wrapper=fidelity.native_wrapper('x86',index,'\n'.join(setup+['.byte '+','.join(map(str,octets))]))
        assembly.append(wrapper.removesuffix('\nret')+'\ncld\nret')
        adapter=[('X86_SIM_ENTRY_RAW((void *)0);' if dispatch else
                  'X86_SIM_L_DECLARE_STATE(); X86_SIM_L_DECLARE_STACK();'),
                 '__x86_native_stack_base=native_stack_base;']
        if stack_aliases:
            adapter += [f'__x86_{registers[reg]}.ptr=X86_SIM_L_STACK_PTR({offset}); '
                     f'__x86_{registers[reg]}_tag=X86_SIM_TAG_STACK;'
                     for reg,offset in offsets.items()]
        else:
            adapter += [f'__x86_{reg}.ptr=(void *)(uintptr_t)s->r[{number}];'
                     for number,reg in enumerate(registers)]
        if dispatch:
            flags=[('cf',0),('pf',2),('af',4),('zf',6),('sf',7),('of',11)]
            adapter += [f'__x86_{flag}=(s->flags>>{bit})&1;' for flag,bit in flags]
            adapter += ['__x86_xmm0_lo=s->vec[0]; __x86_xmm0_hi=s->vec[1];',
                        'X86_SIM_L_EXEC(X86_OP_MOV_REG,destination,input,width,aux,UINT64_C(0));']
        else:
            adapter += [f'X86_SIM_L_WRITE_REG_WIDTH_SHIFT({dst},'
                     f'X86_SIM_L_READ_REG_WIDTH_SHIFT({src},X86_WIDTH_{width},{sshift}),'
                     f'X86_WIDTH_{width},{dshift});']
        adapter += [f's->r[{number}]='+('(uintptr_t)__x86_rsp.ptr;' if reg=='rsp' else
                                    f'X86_SIM_L_READ_REG({number});')
                 for number,reg in enumerate(registers)]
        if dispatch:
            adapter += ['s->flags=(s->flags&~UINT64_C(0x8d5))|'+
                     '|'.join(f'((uint64_t)__x86_{flag}<<{bit})' for flag,bit in flags)+';',
                     's->vec[0]=__x86_xmm0_lo; s->vec[1]=__x86_xmm0_hi;']
        if dispatch:
            # One full macro expansion serves every operand tuple. Keep the
            # adapter out of line so the host compiler cannot duplicate its
            # large dispatcher into every fixed-form observation wrapper.
            if index==0:
                # Consume an explicit scalar BPF return: a void subprogram
                # can leave a private stack pointer in R0 at its exit.
                result_type='unsigned' if bpf else 'void'
                result=['return width;'] if bpf else []
                code += ['#ifdef KOPS_MODEL_BPF',
                         '#define KOPS_DISPATCH_ATTRIBUTE __attribute__((always_inline)) inline',
                         '#else','#define KOPS_DISPATCH_ATTRIBUTE __attribute__((noinline))','#endif',
                         f'static KOPS_DISPATCH_ATTRIBUTE {result_type} sim_dispatch(struct state *s,',
                         'unsigned destination,unsigned input,unsigned width,unsigned aux) {',
                         *adapter,*result,'}']
            simulation=[f'sim_dispatch(s,{dst},{src},X86_WIDTH_{width},{(dshift<<8)|(sshift<<16)});']
        else:
            simulation=adapter
        code += ['#ifndef KOPS_MODEL_BPF',f'extern void native_{index}(struct state *);',
                 f'static void sim_{index}(struct state *s) {{',*simulation,'}','#endif']
        metadata.append(dict(form=index,width=width,destination=dst,source=src,
                             destination_shift=dshift,source_shift=sshift,native_bytes=list(octets),
                             entry_kind='stack-aliases' if stack_aliases else 'scalar',
                             adapter_path='dispatcher' if dispatch else 'width-macros',
                             stack_offsets=offsets if stack_aliases else None))
    code += ['#ifndef KOPS_MODEL_BPF','const struct form forms[] = {']
    code += [f'{{"","",native_{i},sim_{i},0,64,0,4,0,0}},' for i in range(len(forms))]
    code += ['};','const unsigned form_count=sizeof(forms)/sizeof(forms[0]);',
             f'const struct kprog_code_relation code_relations[{len(forms)}] = {{0}};']
    if bpf:
        code += ['const struct register_arguments model_arguments[] = {']
        code += [f'{{{dst},{src},X86_WIDTH_{width},{(dshift<<8)|(sshift<<16)}}},'
                 for width,dst,src,dshift,sshift in forms]
        code += ['};']
    code += ['#endif']
    if bpf:
        code += ['#ifndef KOPS_MODEL_BPF','#undef libbpf_tristate','#undef TRI_NO',
                 '#undef TRI_YES','#undef TRI_MODULE','#endif']
    assembly.append('.section .note.GNU-stack,"",@progbits')
    (build/'kprog-operations.h').write_text('\n'.join(code)+'\n')
    (build/'segment.S').write_text('\n'.join(assembly)+'\n')
    (output/'forms.json').write_text(json.dumps(metadata,indent=2)+'\n')
    bpf_model=None
    if bpf:
        bpf_model=[]
        for chunk,indices in enumerate(model_chunks):
            source=build/f'register-model-{chunk}.bpf.c'
            text='''#define KOPS_MODEL_BPF 1
#include "kprog-operations.h"
struct {
 __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,4);
 __type(key,__u32); __type(value,struct model_observation);
} observations SEC(".maps");
'''
            for index in indices:
                width,dst,src,dshift,sshift=forms[index]
                text+=f'''SEC("socket") int observe_registers_{index}(struct __sk_buff *ctx) {{
 __u32 key=ctx->mark;
 struct model_observation *input=bpf_map_lookup_elem(&observations,&key);
 if (!input) return 0;
 return sim_dispatch(&input->state,{dst},{src},X86_WIDTH_{width},{(dshift<<8)|(sshift<<16)});
}}
'''
            source.write_text(text+'char LICENSE[] SEC("license")="GPL";\n')
            bpf_model.append(source)
    workers=min(4,max(1,jobs))
    run_operation_observer(tree,output,subject='kprog scalar register/frame adapter',workers=workers,bpf_model=bpf_model)
    paths=([output/f'run/check-{index}.csv.gz' for index in range(workers)] if workers>1 else
           [output/'run/check.csv.gz'])
    rows=[row for path in paths for row in csv_rows(path)]
    receipt=dict(forms=len(forms),workers=workers,cases=sum(int(row['cases']) for row in rows),
                 mismatches=sum(int(row['mismatches']) for row in rows),kprog_commit=COMMIT,
                 entry_kind='stack-aliases' if stack_aliases else 'scalar',
                 adapter_path='dispatcher' if dispatch else 'width-macros',
                 adapter_expansions=1 if dispatch else len(forms),
                 bpf_execution=bpf,
                 bpf_mismatches=sum(int(row.get('bpf_mismatches',0)) for row in rows) if bpf else None,
                 scope='bounded processor/C-adapter comparison for scalar register writes; '
                       'all GPRs/flags/modeled XMM0/caller stack; SP is relative to the observed native base; '
                       'not an entry ABI, private-stack/helper-effect or whole-definition proof')
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt),flush=True)


def lea_boundary_observations(tree,output,kind='rip'):
    """Observe hardware against the canonical LEA post-state."""
    from tools.aot.export import csv_rows
    fidelity = fidelity_module()
    build = tree/'build/tools/kprog'
    build.mkdir(parents=True,exist_ok=True)
    output.mkdir(parents=True,exist_ok=True)
    code = [f'#include "{PREFIX}/kprog/fidelity/driver.h"',
            f'#include "{PREFIX}/kprog/x86/x86_sim_local_bpf.h"',
            'extern uint64_t native_stack_base;',
            'struct kprog_code_relation {unsigned reg;uint64_t token;const unsigned char *address;};']
    assembly,metadata = ['.intel_syntax noprefix','.text'],[]
    for dst in range(16):
        displacements = (-128,-1,0,1,4,127) if kind=='self' else (-2**31,-1,0,1,2**31-1)
        for displacement in displacements:
            index = len(metadata)
            if kind=='self':
                octets = bytes((0x48+5*(dst//8),0x8d,0x40+9*(dst%8)))
                if dst%8==4:
                    octets += bytes((0x24,))
                octets += displacement.to_bytes(1,'little',signed=True)
                expected = f's->r[{dst}]'
            else:
                octets = bytes((0x48+4*(dst//8),0x8d,5+8*(dst%8)))+displacement.to_bytes(4,'little',signed=True)
                expected = f'(uint64_t)(uintptr_t)&native_next_{index}'
            body = '.byte '+','.join(str(byte) for byte in octets)
            wrapper = fidelity.native_wrapper('x86',index,body)
            # The upstream observer captures flags before this epilogue.
            # Restore the host C ABI's DF without changing the observation.
            assembly.append(wrapper.removesuffix('\nret')+'\ncld\nret')
            code += [f'extern void native_{index}(struct state *);',f'extern unsigned char native_next_{index};',
                     f'static void sim_{index}(struct state *s) {{',
                     f's->r[{dst}]={expected}+(uint64_t)(int64_t)({displacement}LL)'+
                     ('-native_stack_base;' if kind=='rip' and dst==4 else ';'),'}']
            metadata.append(dict(form=index,kind=kind,destination=dst,displacement=displacement,native_bytes=list(octets)))
    code += ['const struct form forms[] = {']
    code += [f'{{"","",native_{i},sim_{i},0,64,0,4,0,0}},' for i in range(len(metadata))]
    code += ['};','const unsigned form_count=sizeof(forms)/sizeof(forms[0]);',
             f'const struct kprog_code_relation code_relations[{len(metadata)}] = {{0}};']
    assembly.append('.section .note.GNU-stack,"",@progbits')
    (build/'kprog-operations.h').write_text('\n'.join(code)+'\n')
    (build/'segment.S').write_text('\n'.join(assembly)+'\n')
    (output/'forms.json').write_text(json.dumps(metadata,indent=2)+'\n')
    run_operation_observer(tree,output,subject='canonical LEA '+kind+' boundary')
    rows = list(csv_rows(output/'run/check.csv.gz'))
    receipt = dict(kind=kind,forms=len(metadata),cases=sum(int(row['cases']) for row in rows),
        mismatches=sum(int(row['mismatches']) for row in rows),kprog_commit=COMMIT,
        scope='bounded hardware observations against the canonical LEA post-state; GPRs/flags/modeled XMM0 and private stack; observer RSP is relative to entry base; no whole-definition or object-authority proof')
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt),flush=True)


def ud2_observations(tree,inputs,output):
    """Observe actual UD2 bytes through userspace #UD signal delivery."""
    from tools.aot.elf import ELF
    from tools.aot.export import csv_rows
    from tools.aot.link import read_tiers
    owners, forms = [], set()
    for row in read_tiers(inputs/'records.csv'):
        if row['machine_mnemonics'] == 'ud2':
            image = ELF(inputs/row['id']/(row['offset']+'.o'),load_symbols=False)
            forms.add(next(section.data for section in image.sections if section.name=='.text'))
            owners.append({key:row[key] for key in ('id','function','offset')})
    # This fixture's recovery skips one two-byte UD2; other byte streams need
    # their own decoded extent, never a silent interpretation as this form.
    if forms != {bytes((0x0f,0x0b))}:
        raise ValueError('UD2 observer requires the actual two-byte opcode family')
    build = tree/'build/tools/kprog'
    build.mkdir(parents=True,exist_ok=True)
    output.mkdir(parents=True,exist_ok=True)
    code = [f'#include "{PREFIX}/kprog/fidelity/driver.h"',
            f'#include "{PREFIX}/kprog/x86/x86_sim_local_bpf.h"',
            '#define KOPS_UD2_OBSERVER 1',
            'extern unsigned char native_pc_0, native_next_0;',
            'extern void native_0(struct state *);',
            'static void sim_0(struct state *s) {(void)s;}',
            'struct kprog_code_relation {unsigned reg;uint64_t token;const unsigned char *address;};',
            'const struct kprog_code_relation code_relations[1] = {0};',
            'const struct form forms[] = {{"ud2","invalidOpcode",native_0,sim_0,0,64,0,5,&native_pc_0,&native_next_0}};',
            'const unsigned form_count=1;']
    wrapper = fidelity_module().native_wrapper('x86',0,'.byte 0x0f,0x0b')
    assembly = '.intel_syntax noprefix\n.text\n'+wrapper.removesuffix('\nret')+\
        '\ncld\nret\n.section .note.GNU-stack,"",@progbits\n'
    (build/'kprog-operations.h').write_text('\n'.join(code)+'\n')
    (build/'segment.S').write_text(assembly)
    (output/'forms.json').write_text(json.dumps(dict(native_bytes=[15,11],owners=owners),indent=2)+'\n')
    run_operation_observer(tree,output,subject='UD2 architectural fault and userspace delivery frame')
    rows = list(csv_rows(output/'run/check.csv.gz'))
    receipt = dict(forms=1,records=len(owners),cases=sum(int(row['cases']) for row in rows),
        mismatches=sum(int(row['mismatches']) for row in rows),kprog_commit=COMMIT,
        scope='bounded userspace #UD observations: exact fault PC, trap 6, zero error, SIGILL/ILL_ILLOPN, saved RF added by delivery, all GPRs/flags/modeled XMM0/private stack; signal-frame recovery is fixture-only, not a kernel WARN/BUG return or a whole-definition proof')
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt),flush=True)


def operation_family(inputs, output, family=None, proof=None, linked=None, additional_proofs=()):
    """Publish per-definition proof dispositions for an actual machine family."""
    from tools.aot.link import write_tiers,read_tiers
    from tools.eval.whole_image.verifier_diagnostics import verifier_failure
    ranking = list(csv.DictReader((inputs/'family-ranking.csv').open()))
    family = family or ranking[0]['mnemonic']
    proof_paths = ([proof] if proof is not None else [])+list(additional_proofs)
    models = [json.loads((path/'receipt.json').read_text()) for path in proof_paths]
    model_records = {}
    for path,model in zip(proof_paths,models):
        loaded = {row['program']:row for row in model['rows']}
        for index,form in enumerate(json.loads((path/'forms.json').read_text())):
            result = (loaded.get('entry-'+str(form.get('load_index',index)))
                      if form.get('status') != 'pipeline_bug' else None)
            tier = result['tier'] if result is not None else 'pipeline_bug'
            reason = (verifier_failure(result.get('rejection',''))[0] or result.get('verified_error','')) if result else form.get('reason','missing model load row')
            for owner in form['owners']:
                for mnemonic in owner.get('families',model['family']).split('; '):
                    model_records.setdefault((mnemonic,owner['id'],owner['offset']),[]).append(
                        dict(tier=tier,reason=reason,entry=model.get('model_entry','private')))
    linked_rows = ({(row['id'],row['offset']):row for row in read_tiers(linked/'records.csv')}
                   if linked is not None else {})
    definitions = {}
    for page in sorted(inputs.glob('records*.csv')):
        for row in csv.DictReader(page.open()):
            families = row['machine_mnemonics'].split('; ')
            if family != '*' and family not in families:
                continue
            for mnemonic in families if family == '*' else [family]:
                entry = definitions.setdefault((mnemonic,row['id'],row['function']),
                    dict(records=0,reasons=set(),linked_statuses=set(),model_refusals=set(),
                         model_accepted=0,model_rejected=0,model_errors=set(),model_entries=set()))
                entry['records'] += 1
                outcomes = model_records.get((mnemonic,row['id'],row['offset']),[])
                entry['model_accepted'] += any(result['tier']=='verified' for result in outcomes)
                entry['model_rejected'] += any(result['tier']=='rejected' for result in outcomes)
                for result in outcomes:
                    entry['model_entries'].add(result['entry'])
                    if result['tier']=='rejected':
                        entry['model_refusals'].add(result['reason'])
                    elif result['tier']=='pipeline_bug':
                        entry['model_errors'].add(result['reason'])
                if linked is None and row['status'] == 'translation_unavailable':
                    entry['reasons'].add(row['reason'])
                if linked is not None:
                    artifact = linked_rows.get((row['id'],row['offset']))
                    status = artifact['status'] if artifact else 'missing_link_row'
                    entry['linked_statuses'].add(status)
                    if status != 'linked_and_rendered':
                        entry['reasons'].add('proof-link '+status+': '+
                                             (artifact['reason'] if artifact else 'no recorded attempt'))
    rows = [dict(id=identifier, function=name, family=mnemonic, label='trusted',
                 status=('proof_pipeline_bug' if record['model_errors'] or record['linked_statuses'] & {'pipeline_bug','missing_link_row'} else
                         'kprog_link_unavailable' if 'link_unavailable' in record['linked_statuses'] else
                         'kprog_verifier_refused' if record['model_refusals'] else
                         'kprog_render_unavailable' if record['reasons'] else
                         'model_accepted_refinement_pending' if record['model_accepted'] else 'proof_pending'),
                 reason='; '.join(sorted(record['model_errors'])) or
                        ('; '.join(sorted(record['model_refusals'])) if
                         not record['linked_statuses'] & {'pipeline_bug','missing_link_row','link_unavailable'} else '') or
                        '; '.join(sorted(record['model_errors'] or record['reasons'])) or
                        ('model acceptance needs native entry/stack, object/callback and scoped helper-effect refinement' if record['model_accepted'] else
                         'rendering alone is not a refinement proof'),
                 records=record['records'],model_accepted_records=record['model_accepted'],
                 model_rejected_records=record['model_rejected'],model_entries='; '.join(sorted(record['model_entries'])))
            for (mnemonic, identifier, name), record in sorted(definitions.items())]
    output.mkdir(parents=True, exist_ok=True)
    write_tiers(output/'verdicts.csv', rows,
                fieldnames=['id','function','family','label','status','reason','records',
                            'model_accepted_records','model_rejected_records','model_entries'])
    receipt = dict(family=family, definitions=len({row['id'] for row in rows}),
                   family_definitions=len(rows),
                   statuses=dict(Counter(row['status'] for row in rows)),
                   inputs=str(inputs), proof=str(proof) if proof is not None else None, kprog_commit=COMMIT,
                   linked_inputs=str(linked) if linked is not None else None,
                   additional_proofs=[str(path) for path in additional_proofs],
                   model_entries=sorted({model.get('model_entry','private') for model in models}),
                   source_patch=json.loads((linked/'receipt.json').read_text()).get('source_patch') if linked else None,
                   scope='KOperation proof dispositions; accepted/refused proof models retain their entry scope and all definition labels remain trusted pending refinement; normal-load census and image bytes are unchanged')
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt), flush=True)


def model_observations(tree, inputs, output, *, opcode_only=False, linked=False, family='ud2', entry='private', jobs=1, load_jobs=1):
    """Load actual opcode or linked proof models through the normal verifier."""
    from tools.aot.elf import ELF
    from tools.aot.export import csv_rows
    from tools.kvm_guest import guest
    encoder = encoder_module()
    if entry != 'private' and not linked:
        raise ValueError('scalar-choice entry probe requires retained full proof-link inputs')
    forms = {}
    if linked:
        from tools.aot.link import read_tiers
        for row in read_tiers(inputs/'records.csv'):
            if (family != '*' and row['families'] != family) or row['status'] != 'linked_and_rendered':
                continue
            source = Path(row['artifact'])/'operation.bpf.c'
            form = forms.setdefault(source.read_bytes(),dict(source=str(source),owners=[]))
            form['owners'].append(dict(id=row['id'],function=row['function'],offset=row['offset'],families=row['families']))
    else:
        for page in sorted(inputs.glob('records*.csv')):
            for row in csv.DictReader(page.open()):
                if row['machine_mnemonics'] != family:
                    continue
                image = ELF(inputs/row['id']/(row['offset']+'.o'), load_symbols=False)
                text = next(section.data for section in image.sections if section.name == '.text')
                form = forms.setdefault(text, dict(assembly=str(inputs/row['id']/(row['offset']+'.asm')), owners=[]))
                form['owners'].append(dict(id=row['id'], function=row['function'], offset=row['offset']))
    build = tree/'build/tools/kprog'
    output.mkdir(parents=True, exist_ok=True)
    from tools.common import memory_workers, unit_memory_slot, profiled_run
    memory = build/'model-memory'
    workers = memory_workers(jobs,root=memory)
    family_name = 'all' if family == '*' else family
    machine = subprocess.check_output(['cc','-dumpmachine'],text=True).strip()

    def prepare(item):
        index,(text,form) = item
        name = 'operation' if linked else 'kprog_fault_'+str(index)
        source = Path(form['source']) if linked else build/(name+'.bpf.c')
        obj = build/(('linked_'+family_name+'_'+str(index)) if linked else name)
        obj = obj.with_suffix('.o')
        instructions = [] if linked else encoder.parse_asm_text(Path(form['assembly']).read_text())
        if linked and entry in ('socket-scalar-choice','socket-scalar-all'):
            original = Path(form['source'])
            body,functions,end,rodata = encoder.parse_proof_object_program('operation',original.parent)
            prelude = Path(__file__).resolve().parents[3]/'experiments/verifier/2026-11-08-raise-verified/kprog-scalar-choice-entry.h'
            source = build/('linked_'+family_name+'_'+str(index)+'_scalar_choice.bpf.c')
            prefix = '#define KPROG_SCALAR_ENTRY_ALL_GPRS 1\n' if entry=='socket-scalar-all' else ''
            source.write_text(encoder.render_program(name,body,functions,kind='raw',program_section='socket',
                exit_addr=end,rodata16=rodata,source_prelude=prefix+prelude.read_text()))
            obj = build/('linked_'+family_name+'_'+str(index)+'_scalar_choice.o')
        elif not linked and opcode_only:
            lines = [f'#include "{PREFIX}/kprog/x86/x86_sim_local_bpf.h"',
                     'SEC("xdp")', f'int {name}_x86_sim_xdp(struct xdp_md *ctx) {{']
            for instruction in instructions:
                encoder.append_branch_or_ret(lines, instruction, {i.addr for i in instructions},
                                             next_addr=instruction.end_addr)
            lines += ['}', 'X86_SIM_LICENSE();']
            source.write_text('\n'.join(lines)+'\n')
        elif not linked:
            source.write_text(encoder.render_program(name, instructions, kind='xdp', exit_addr=len(text)))
        command = ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                   '-I'+str(PREFIX/'kprog/x86/micro-prog'),
                   '-I'+str(PREFIX/'vendor/libbpf/src'), '-I'+str(PREFIX/'vendor/libbpf/include/uapi'),
                   '-I/usr/include/'+machine,
                   '-c', str(source), '-o', str(obj)]
        (output/(obj.stem+'.build.json')).write_text(json.dumps(command)+'\n')
        with gzip.open(output/(obj.stem+'.bpf.c.gz'),'wb') as stream:
            stream.write(source.read_bytes())
        with unit_memory_slot(memory/obj.stem,'clang'):
            with (output/(obj.stem+'.build.log')).open('wb') as stream:
                result = profiled_run(command,stdout=stream,stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError('proof model clang exit '+str(result.returncode))
        # Build paths are reused by later probes; retain exact generated proof
        # input and BPF bytes in this run's raw evidence before entering a guest.
        with gzip.open(output/(obj.stem+'.o.gz'),'wb') as stream:
            stream.write(obj.read_bytes())
        metadata = (dict(**form,loaded_source=str(source),model_entry=entry) if linked else
                    dict(native_bytes=list(text), **form))
        return obj,name+'_x86_sim_xdp',dict(metadata,status='compiled',form=index,bpf_object=obj.name)

    def isolated(item):
        try:
            return prepare(item)
        except Exception as failure:
            index,(_,form) = item
            (output/('form-'+str(index)+'.pipeline-error.log')).write_text(traceback.format_exc())
            return None,None,dict(**form,form=index,status='pipeline_bug',reason=type(failure).__name__+': '+str(failure))

    with ThreadPoolExecutor(max_workers=workers) as pool:
        outcomes = list(pool.map(isolated,enumerate(sorted(forms.items()))))
    files,plan,metadata = {},[],[]
    for obj,program,record in outcomes:
        if obj is not None:
            record['load_index'] = len(plan)
            record['plan_target'] = 'kprog_model_'+str(record['form'])
            files[obj.name] = obj
            plan.append('\t'.join((obj.name,program,record['plan_target'],'auto','-')))
        metadata.append(record)
    if not forms:
        raise ValueError('actual record inventory has no loadable '+family+' model')
    (output/'image.tsv').write_text('\n'.join(plan)+'\n')
    (output/'forms.json').write_text(json.dumps(metadata, indent=2)+'\n')
    if not plan:
        raise RuntimeError('all proof model preparations failed; see '+str(output/'forms.json'))
    files.update({'image.tsv':output/'image.tsv', 'driver':tree/'inputs/exporter/image_export'})
    guest(build, output, tree/'inputs/native.bzImage', files,
          f'/driver --verify-only /image.tsv /output/objects {load_jobs} > /output/driver.stdout 2> /output/driver.stderr\n'
          'echo $? > /output/driver.rc\n', 'run', memory_mib=2048, cpus=4, timeout_seconds=600 if len(plan)>1 else 180)
    rows = list(csv_rows(output/'run/objects/loads.csv.gz'))
    driver_rc = gzip.decompress((output/'run/driver.rc.gz').read_bytes()).decode().strip()
    receipt = dict(family=family, forms=len(forms), records=sum(len(form['owners']) for form in forms.values()),
                   rows=rows, kprog_commit=COMMIT,workers=workers,load_jobs=load_jobs,
                   driver_rc=driver_rc,model_tiers=dict(Counter(row['tier'] for row in rows)),
                   preparations=dict(Counter(row['status'] for row in metadata)),
                   source_patch=json.loads((inputs/'receipt.json').read_text()).get('source_patch') if linked else None,
                   model_entry=entry,
                   entry_obligations=('native input/stack representation, helper abstract-choice simulation and scoped ghost effects remain unproved; CODE/RETURN/NUMERIC/exclusive inputs unchanged'
                                      if entry != 'private' else 'upstream private proof-entry ISA'),
                   scope=(('full linked kprog '+family+' proof program') if linked else
                          'operand-free kprog UD2 opcode fragment' if opcode_only else 'full kprog UD2 architectural-fault program')+
                         '; actual opcode fidelity, boot transformations and Linux environment remain separate')
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt), flush=True)
    if (receipt['preparations'].get('pipeline_bug') or len(rows)!=len(plan) or
            receipt['model_tiers'].get('pipeline_bug') or driver_rc!='0'):
        raise RuntimeError('proof model preparation/load rows incomplete; see '+str(output/'receipt.json'))


def ud2_contexts(tree, inputs, output, jobs, model=None):
    """Retain the Linux metadata obligations of the actual UD2 record family."""
    from tools.aot.elf import ELF, btf_dump
    from tools.aot.link import write_tiers, read_tiers
    types = {row['id']:row for row in btf_dump(tree/'inputs/native.vmlinux')}
    bug = next(row for row in types.values() if row['kind']=='STRUCT' and row.get('name')=='bug_entry')
    flags = next(member for member in bug['members'] if member['name']=='flags')
    address = next(member for member in bug['members'] if member['name'].startswith('bug_addr'))
    typ = types[flags['type_id']]
    while typ['kind'] != 'INT':
        typ = types[typ['type_id']]
    layout = dict(size=bug['size'], flags_offset=flags['bits_offset']//8,
                  flags_bytes=typ['size'], address_offset=address['bits_offset']//8)
    module = next((row for row in read_tiers(model/'modules.csv')
                   if row['module']=='NativeLinkRelocation'),None) if model is not None else None
    model_status = module['status'] if module else 'unrecorded'
    selected = []
    for page in sorted(inputs.glob('records*.csv')):
        selected.extend(row for row in csv.DictReader(page.open())
                        if row['machine_mnemonics']=='ud2')

    def inspect(row):
        image = ELF(inputs/row['id']/(row['offset']+'.o'))
        table_index = next((i for i, section in enumerate(image.sections) if section.name=='__bug_table'), None)
        values, bindings, relation, section_flags = [], [], 'no_bug_table', ''
        if table_index is not None:
            data = image.sections[table_index].data
            section_flags = image.sections[table_index].header[2]
            relation = 'unresolved_bug_binding'
            if len(data) % layout['size']:
                relation = 'table_layout_mismatch'
            else:
                for index, section in enumerate(image.sections):
                    if section.header[1] != 4 or section.header[7] != table_index:
                        continue
                    for offset, info, addend in image.relocation_entries(index):
                        if offset % layout['size'] != layout['address_offset']:
                            continue
                        symbol = image.symbols[info >> 32]
                        target = image.symbol_sections[info >> 32]
                        if (info & 0xffffffff == 2 and target and target < len(image.sections) and image.sections[target].name=='.text'
                                and symbol[4]+addend==0):
                            first = offset-layout['address_offset']+layout['flags_offset']
                            if first+layout['flags_bytes'] > len(data):
                                continue
                            value = int.from_bytes(data[first:first+layout['flags_bytes']], 'little')
                            values.append(value)
                            bindings.append(dict(field_offset=offset,type=info&0xffffffff,
                                symbol=image.symbol_name(symbol),symbol_offset=symbol[4],addend=addend,
                                target_section=image.sections[target].name,target_offset=symbol[4]+addend,
                                initial_flags=value,initial_done=bool(value&4),
                                initial_done_store=bool(value&1 and value&2 and not value&4),
                                once=bool(value&1 and value&2)))
                if values:
                    # BUGFLAG_WARNING is bit zero in this kernel's asm-generic/bug.h.
                    relation = ('warning_metadata' if all(value & 1 for value in values) else
                                'nonwarning_metadata' if all(not value & 1 for value in values) else 'mixed_metadata')
        return dict(id=row['id'], function=row['function'], offset=row['offset'], context=relation,
                    bug_flags='; '.join(map(str, values)),object_flags=section_flags,
                    writable=bool(section_flags&1) if isinstance(section_flags,int) else '',
                    warning_once=any(value&1 and value&2 for value in values),
                    initial_done_store=any(value&1 and value&2 and not value&4 for value in values),
                    bindings=json.dumps(bindings,separators=(',',':')),
                    runtime_flags='shared mutable; DONE may change' if values else 'unbound',
                    return_contract=('report/CFI must return; retain its arbitrary state and events; '
                        'advance PC only if handled and unchanged; warning bit alone cannot establish return'),
                    formal_model=model_status,label='trusted',
                    obligation='final relocated table/PC identity and signed range; metadata write authority/lifetime; report effects and panic policy; exception entry/exit and source B/D')
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        records = list(pool.map(inspect, selected))
    output.mkdir(parents=True, exist_ok=True)
    write_tiers(output/'records.csv', records)
    definitions = {}
    for row in records:
        definitions.setdefault((row['id'],row['function']),set()).add(row['context'])
    write_tiers(output/'definitions.csv', [dict(id=identifier,function=name,contexts='; '.join(sorted(contexts)),
                                               label='trusted')
                                         for (identifier,name),contexts in sorted(definitions.items())],
                fieldnames=['id','function','contexts','label'])
    receipt = dict(records=len(records), definitions=len(definitions), layout=layout,
                   contexts=dict(Counter(row['context'] for row in records)),
                   writable_tables=sum(row['writable'] is True for row in records),
                   warning_once=sum(row['warning_once'] for row in records),
                   initial_done_stores=sum(row['initial_done_store'] for row in records),
                   formal_results=str(model) if model else None,formal_model=model_status,
                   native=str(tree/'inputs/native.vmlinux'), inputs=str(inputs),
                   scope='actual UD2 PC32 bug metadata and initial mutable flags, with conditional report/return model; no C-source, runtime-object, handler-return certificate or normal-load verdict')
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt),flush=True)


def lea_relocation_contexts(inputs,output,jobs,model=None):
    """Bind actual LEA bytes to the checked address-only model premises."""
    from tools.aot.elf import ELF
    from tools.aot.link import read_tiers,write_tiers
    encoder = encoder_module()
    selected = [row for row in read_tiers(inputs/'records.csv')
                if 'lea' in row['machine_mnemonics'].split('; ')]
    module = next((row for row in read_tiers(model/'modules.csv')
                   if row['module']=='NativeLinkRelocation'),None) if model is not None else None
    model_status = module['status'] if module else 'unrecorded'

    def inspect(row):
        folder = inputs/row['id']
        image = ELF(folder/(row['offset']+'.o'))
        text_index = next(i for i,s in enumerate(image.sections) if s.name=='.text')
        text = image.sections[text_index].data
        instructions = encoder.parse_asm_text((folder/(row['offset']+'.asm')).read_text())
        entries = [entry for i,s in enumerate(image.sections)
                   if s.header[1]==4 and s.header[7]==text_index for entry in image.relocation_entries(i)]
        records = []
        for insn in instructions:
            if insn.mnemonic != 'lea':
                continue
            code = text[insn.addr:insn.end_addr]
            rip = (len(code)==7 and code[0] in (0x48,0x4c) and code[1]==0x8d and code[2]&0xc7==5)
            self_base = (len(code) in (4,5) and code[0] in (0x48,0x4d) and code[1]==0x8d
                         and code[2]&0xc0==0x40 and (code[2]>>3)&7==code[2]&7
                         and ((code[2]&7==4 and len(code)==5 and code[3]==0x24)
                              or (code[2]&7!=4 and len(code)==4)))
            template = 'RIP64' if rip else 'SELF64_disp8' if self_base else 'outside_model'
            destination = ((code[2]>>3)&7) | ((code[0]&4)<<1) if rip or self_base else ''
            relocations = [entry for entry in entries if entry[0]==insn.addr+3] if rip else []
            context,target,object_offset,size,flags,contents = ('PC-relative' if rip else 'register-relative' if self_base else 'outside-template'),'', '', '', '', []
            for offset,info,addend in relocations:
                symbol = image.symbols[info>>32]
                section = image.symbol_sections[info>>32]
                target = image.symbol_name(symbol)
                object_offset = symbol[4]+addend+4
                if section and section<len(image.sections):
                    obj = image.sections[section]
                    context,size,flags = obj.name,obj.header[5],obj.header[2]
                    for index,s in enumerate(image.sections):
                        if s.header[1]==4 and s.header[7]==section:
                            for at,reloc,delta in image.relocation_entries(index):
                                contents.append(dict(offset=at,type=reloc&0xffffffff,
                                    symbol=image.symbol_name(image.symbols[reloc>>32]),addend=delta))
                else:
                    context = 'external-symbol'
            records.append(dict(id=row['id'],function=row['function'],offset=row['offset'],
                instruction=insn.addr,record_instructions=len(instructions),native_bytes=code.hex(' '),
                template=template,destination=destination,
                source_displacement=(int.from_bytes(code[3:7],'little',signed=True) if rip else
                                     int.from_bytes(code[-1:],'little',signed=True) if self_base else ''),
                context=context,target=target,object_offset=object_offset,object_bytes=size,object_flags=flags,
                writable=bool(flags&1) if isinstance(flags,int) else '',
                text_relocations=json.dumps(relocations,separators=(',',':')),
                object_relocations=json.dumps(contents,separators=(',',':')),
                formal_model=model_status,label='trusted',
                obligation='final PC/range/target and object capability; compound-record composition and Linux environment remain separate'))
        return records
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        records = [row for rows in pool.map(inspect,selected) for row in rows]
    output.mkdir(parents=True,exist_ok=True)
    write_tiers(output/'instructions.csv',records)
    definitions = {}
    for row in records:
        value = definitions.setdefault((row['id'],row['function']),dict(instructions=0,templates=set(),contexts=set()))
        value['instructions'] += 1
        value['templates'].add(row['template'])
        value['contexts'].add(row['context'])
    write_tiers(output/'definitions.csv',[dict(id=identity,function=name,instructions=row['instructions'],
        templates='; '.join(sorted(row['templates'])),contexts='; '.join(sorted(row['contexts'])),
        formal_model=model_status,label='trusted') for (identity,name),row in sorted(definitions.items())])
    receipt = dict(records=len(selected),instructions=len(records),definitions=len(definitions),
        templates=dict(Counter(row['template'] for row in records)),contexts=dict(Counter(row['context'] for row in records)),
        writable_targets=sum(row['writable'] is True for row in records),
        formal_results=str(model) if model else None,formal_model=model_status,inputs=str(inputs),kprog_commit=COMMIT,
        scope='actual selected LEA template/relocation premises for the universal address-only model; target mutability retained; no object authority or whole-definition acceptance claim')
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt),flush=True)


def call_contexts(tree, inputs, output, jobs, *, bodies=False, relocations=False):
    """Report actual call bindings through the upstream target-BTF bridge.

    BTF supplies a C signature, not an assembly calling convention or a
    callee-effect proof. Every resulting definition therefore stays trusted.
    """
    from tools.aot.link import write_tiers
    encoder = encoder_module()
    sys.path.insert(0, str(PREFIX/'kprog'))
    from kernel_function_abi import KernelTypes
    selected = [row for page in sorted(inputs.glob('records*.csv'))
                for row in csv.DictReader(page.open())
                if 'call' in row['machine_mnemonics'].split('; ')]

    def parse(row):
        instructions = encoder.parse_asm_text((inputs/row['id']/(row['offset']+'.asm')).read_text())
        return row, instructions
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        parsed = list(pool.map(parse, selected))
    names = sorted({insn.reloc_symbol for _, instructions in parsed for insn in instructions
                    if insn.mnemonic == 'call' and insn.reloc_symbol})

    def signature(name):
        types = KernelTypes(tree/'inputs/native.vmlinux')
        try:
            return name, dict(signature=types.function(name, False), error='')
        except (ValueError, OSError) as error:
            return name, dict(signature=None, error=str(error))
        finally:
            types.close()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        signatures = dict(pool.map(signature, names))
    records, targets, definitions = [], {}, {}
    for row, instructions in parsed:
        addresses = {insn.addr for insn in instructions} | {instructions[-1].end_addr}
        for insn in instructions:
            if insn.mnemonic != 'call':
                continue
            target = insn.reloc_symbol or ''
            info = signatures.get(target, dict(signature=None, error='no relocated target'))
            signature = info['signature']
            statement, error = '', info['error']
            if signature is not None:
                insn = replace(insn, kernel_function=signature)
                try:
                    lines = []
                    encoder.append_branch_or_ret(lines, insn, addresses, next_addr=insn.end_addr)
                    statement = '\n'.join(lines)
                except (ValueError, KeyError, NotImplementedError) as failure:
                    error = str(failure)
            status = ('typed_bridge_rendered' if statement else
                      'typed_bridge_unavailable' if signature is not None else 'target_signature_unavailable')
            records.append(dict(id=row['id'], function=row['function'], offset=row['offset'],
                                instruction=insn.addr, target=target, status=status,
                                reason=error or ('target BTF signature absent' if signature is None else ''),
                                label='trusted'))
            key = (row['id'], row['function'])
            definitions.setdefault(key, set()).add(status)
            group = targets.setdefault(target, dict(owners=set(), calls=0, status=status))
            group['owners'].add(key)
            group['calls'] += 1
            if statement:
                signatures[target]['statement'] = statement
    output.mkdir(parents=True, exist_ok=True)
    write_tiers(output/'calls.csv', records,
                fieldnames=['id','function','offset','instruction','target','status','reason','label'])
    write_tiers(output/'definitions.csv', [dict(id=identifier,function=name,statuses='; '.join(sorted(statuses)),
                                               label='trusted')
                                         for (identifier,name),statuses in sorted(definitions.items())],
                fieldnames=['id','function','statuses','label'])
    write_tiers(output/'targets.csv', [dict(target=name,definitions=len(group['owners']),
                                           calls=group['calls'],status=group['status'])
                                     for name,group in sorted(targets.items(),
                                         key=lambda item:(-len(item[1]['owners']),item[0]))],
                fieldnames=['target','definitions','calls','status'])
    (output/'signatures.json').write_text(json.dumps(signatures,indent=2)+'\n')
    body_rows = []
    relocation_rows = []
    if bodies or relocations:
        from tools.aot.elf import ELF
        native = tree/'inputs/native.vmlinux'
        image = ELF(native,relocatable=False,load_data=False)
        symbols = {image.symbol_name(symbol):(symbol[4],symbol[5])
                   for symbol in image.symbols if symbol[3] and symbol[5] and symbol[1] & 15 == 2}
    if relocations:
        def call_relocations(pair):
            row,instructions = pair
            image = ELF(inputs/row['id']/(row['offset']+'.o'))
            text_index = next(i for i,s in enumerate(image.sections) if s.name == '.text')
            text = image.sections[text_index].data
            entries = [entry for i,section in enumerate(image.sections)
                       if section.header[1] == 4 and section.header[7] == text_index
                       for entry in image.relocation_entries(i)]
            calls = []
            for insn in instructions:
                if insn.mnemonic != 'call':
                    continue
                matches = [entry for entry in entries if entry[0] == insn.addr+1]
                binding = []
                for offset,info,addend in matches:
                    symbol = image.symbols[info >> 32]
                    binding.append(dict(offset=offset,type=info & 0xffffffff,addend=addend,
                                        symbol=image.symbol_name(symbol),section=image.symbol_sections[info >> 32]))
                direct = (insn.end_addr-insn.addr == 5 and text[insn.addr] == 0xe8)
                exact = (direct and len(binding) == 1 and binding[0]['type'] in (2,4)
                         and binding[0]['addend'] == -4 and binding[0]['section'] == 0
                         and binding[0]['symbol'] == insn.reloc_symbol)
                address,size = symbols.get(insn.reloc_symbol,(0,0))
                calls.append(dict(id=row['id'],function=row['function'],offset=row['offset'],
                    instruction=insn.addr,target=insn.reloc_symbol or '',native_address=address,
                    native_size=size,relocations=json.dumps(binding,separators=(',',':')),
                    status='symbolic_rel32' if exact else 'binding_unresolved',label='trusted',
                    obligation='load-time PC/range and target identity; caller stack and callee effects remain separate'))
            return calls
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            relocation_rows = [row for rows in pool.map(call_relocations,parsed) for row in rows]
        write_tiers(output/'relocations.csv',relocation_rows,
                    fieldnames=['id','function','offset','instruction','target','native_address','native_size',
                                'relocations','status','label','obligation'])
    if bodies:
        folder = output/'bodies'
        folder.mkdir(exist_ok=True)

        def body(name):
            address,size = symbols.get(name,(0,0))
            if not size:
                return dict(target=name,address=address,size=size,instructions=0,
                            status='native_symbol_unavailable',reason='no sized Native function symbol')
            command = ['objdump','-d','--insn-width=16','-Mintel',
                       '--start-address='+str(address),'--stop-address='+str(address+size),str(native)]
            result = subprocess.run(command,capture_output=True,text=True)
            (folder/(name+'.asm')).write_text(result.stdout+result.stderr)
            instructions = encoder.parse_asm_text(result.stdout) if result.returncode == 0 else []
            addresses = {insn.addr for insn in instructions} | {address+size}
            emitted,errors = [],[]
            for insn in instructions:
                try:
                    lines = []
                    encoder.append_branch_or_ret(lines,insn,addresses,next_addr=insn.end_addr)
                    emitted.append(dict(instruction=asdict(insn),statement='\n'.join(lines)))
                except (ValueError,KeyError,NotImplementedError) as error:
                    errors.append(str(error))
            if result.returncode or not instructions:
                errors.append('Native disassembly unavailable')
            (folder/(name+'.json')).write_text(json.dumps(dict(command=command,
                instructions=emitted,errors=errors),indent=2)+'\n')
            return dict(target=name,address=address,size=size,instructions=len(instructions),
                        status='render_unavailable' if errors else 'rendered',reason='; '.join(errors))
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            body_rows = list(pool.map(body,names))
        write_tiers(output/'bodies.csv',body_rows,
                    fieldnames=['target','address','size','instructions','status','reason'])
    receipt = dict(records=len(selected), calls=len(records), definitions=len(definitions),
                   targets=len(targets), statuses=dict(Counter(row['status'] for row in records)),
                   native=str(tree/'inputs/native.vmlinux'), inputs=str(inputs), kprog_commit=COMMIT,
                   scope='target-BTF signature and upstream bridge rendering; actual call ABI, effects and normal-load verdict remain separate')
    if bodies:
        receipt['body_statuses'] = dict(Counter(row['status'] for row in body_rows))
        receipt['body_scope'] = ('pre-boot Native ELF bytes; runtime constants, alternatives, exception recovery '
                                 'and nested-call effects remain separate')
    if relocations:
        receipt['relocation_statuses'] = dict(Counter(row['status'] for row in relocation_rows))
        receipt['relocation_scope'] = ('source ELF E8/relocation shape and pre-boot Native symbol; '
                                       'symbolic PC/range premise, not an observed relocated execution')
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt),flush=True)


def install_one(entry, archives):
    target = PREFIX / entry['path']
    target.parent.mkdir(parents=True, exist_ok=True)
    if not entry['archive']:
        if not target.exists():
            with urllib.request.urlopen(entry['url']) as response, target.open('wb') as output:
                shutil.copyfileobj(response, output)
            target.chmod(0o444)
        return entry['path']
    archive_path = archives / (target.name + '.tar.gz')
    if not archive_path.exists():
        with urllib.request.urlopen(entry['url']) as response, archive_path.open('wb') as output:
            shutil.copyfileobj(response, output)
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path) as archive:
        def selected(member, destination):
            relative = Path(member.name).parts[1:]
            if not relative:
                return None
            member = copy.copy(member)
            member.name = str(Path(*relative))
            if (target / member.name).exists():
                return None
            return tarfile.data_filter(member, destination)
        archive.extractall(target, filter=selected)
    for path in target.rglob('*'):
        if path.is_file() and not path.is_symlink():
            path.chmod(0o555 if path.stat().st_mode & 0o111 else 0o444)
    return entry['path']


def build_linker(tree, jobs, *, dry_run=False):
    """Build the pinned upstream linker with one shared host Rust installation."""
    from tools.common import memory_workers
    version = '1.85.0'
    distribution = 'rust-'+version+'-x86_64-unknown-linux-gnu'
    rust = PREFIX.parent/distribution
    manifest = PREFIX/'kprog/x86/native_lab/native_link/Cargo.toml'
    output = tree/'build/tools/kprog'
    command = [str(rust/'bin/cargo'),'build','--manifest-path',str(manifest),
               '--locked','--release','--jobs',str(jobs),'--target-dir',str(output)]
    if dry_run:
        print(json.dumps(dict(commit=COMMIT,rust=version,command=command)),flush=True)
        return
    if not (rust/'bin/rustc').is_file():
        archives = tree/'raw/kprog-archives'
        archives.mkdir(parents=True,exist_ok=True)
        archive = archives/(distribution+'.tar.xz')
        if not archive.is_file():
            pending = archive.with_name(archive.name+'.partial-'+str(time.time_ns()))
            with urllib.request.urlopen('https://static.rust-lang.org/dist/'+archive.name) as response, pending.open('wb') as stream:
                shutil.copyfileobj(response,stream)
            os.replace(pending,archive)
        rust.mkdir(parents=True,exist_ok=True)
        # Install binary components directly into their single shared prefix;
        # the complete download remains raw, without a second unpacked copy.
        components = {'rustc','cargo','rust-std-x86_64-unknown-linux-gnu'}
        with tarfile.open(archive) as package:
            for member in package:
                parts = Path(member.name).parts
                if len(parts) < 4 or parts[1] not in components or parts[2] not in {'bin','lib','share'}:
                    continue
                member = copy.copy(member)
                member.name = str(Path(*parts[2:]))
                package.extract(member,rust,filter='data')
    workers = memory_workers(jobs,root=output/'rust-memory')
    command[command.index('--jobs')+1] = str(workers)
    environment = dict(os.environ)
    environment.update(CARGO_HOME='/var/tmp/kops-cargo',RUSTC=str(rust/'bin/rustc'),
                       PATH=str(rust/'bin')+os.pathsep+os.defpath)
    print(json.dumps(dict(commit=COMMIT,rust=version,command=command)),flush=True)
    subprocess.run(command,env=environment,check=True)


def formal_check(tree, targets, output, jobs, *, lean_threads=None, lean_async=True, patches=()):
    """Check upstream model theorems, retaining builds in the shared tool tree."""
    from tools.common import memory_workers, unit_memory_slot, profiled_run
    from tools.aot.link import write_tiers
    source = PREFIX/'kprog/formal'
    translation = PREFIX/'kprog/tv'
    version = (source/'lean-toolchain').read_text().strip().split(':v')[1]
    distribution = 'lean-'+version+'-linux'
    prefix = PREFIX.parent/distribution
    lean = prefix/'bin/lean'
    output.mkdir(parents=True, exist_ok=True)
    for patch in patches:
        apply_source_patch(patch,output,tree/'build/tools/kprog/patches')
    if not lean.is_file():
        archives = tree/'raw/kprog-archives'
        archives.mkdir(parents=True, exist_ok=True)
        archive = archives/(distribution+'.zip')
        if not archive.is_file():
            pending = archive.with_name(archive.name+'.partial-'+str(time.time_ns()))
            with urllib.request.urlopen('https://github.com/leanprover/lean4/releases/download/v'+
                                        version+'/'+archive.name) as response, pending.open('wb') as stream:
                shutil.copyfileobj(response, stream)
            os.replace(pending, archive)
        subprocess.run(['unzip', '-q', '-n', str(archive), '-d', str(PREFIX.parent)], check=True)
    build = tree/'build/tools/kprog/formal'
    build.mkdir(parents=True, exist_ok=True)
    graph = {}
    paths = {}

    def module_path(name):
        relative = name.replace('.', '/')+'.lean'
        return next((root/relative for root in (source,translation) if (root/relative).is_file()),None)

    def visit(name):
        if name in graph:
            return
        path = module_path(name)
        if path is None:
            raise FileNotFoundError('upstream Lean module '+name)
        paths[name] = path
        dependencies = set()
        graph[name] = dependencies
        for line in path.read_text().splitlines():
            if line.startswith('import '):
                for dependency in line.split()[1:]:
                    if module_path(dependency) is not None:
                        dependencies.add(dependency)
                        visit(dependency)
    for target in targets:
        visit(target.removeprefix('tv:') if target.startswith('tv:') else 'KProgFormal.'+target)
    (output/'plan.json').write_text(json.dumps(dict(targets=targets, imports={
        name: sorted(dependencies) for name, dependencies in graph.items()},
        lean_version=version,kprog_commit=COMMIT,lean_threads=lean_threads,lean_async=lean_async,
        source_patches=[str(Path(patch).resolve()) for patch in patches]),indent=2)+'\n')
    memory = tree/'build/tools/kprog/formal-memory'
    workers = memory_workers(jobs, root=memory)

    def compile_module(name):
        path = paths[name]
        obj = build/(name.replace('.', '/')+'.olean')
        obj.parent.mkdir(parents=True, exist_ok=True)
        inputs = [path, lean, *(build/(dependency.replace('.', '/')+'.olean')
                              for dependency in graph[name])]
        if obj.is_file() and all(obj.stat().st_mtime >= dependency.stat().st_mtime for dependency in inputs):
            return dict(module=name, status='retained', seconds=0, returncode=0)
        begun = time.monotonic()
        threads = lean_threads if lean_threads is not None else max(1, jobs//workers)
        command = [str(lean), '-j', str(threads), '-o', str(obj), str(path)]
        if not lean_async:
            # Large chains of asynchronous declaration checks can create
            # many more OS threads than -j. Keep the module pool parallel;
            # this changes scheduling only, never statements or trust level.
            command.extend(['-D', 'Elab.async=false'])
        (output/(name+'.json')).write_text(json.dumps(command)+'\n')
        with unit_memory_slot(memory/name.replace('.', '_'), 'lean'):
            with (output/(name+'.log')).open('wb') as stream:
                result = profiled_run(command, cwd=translation if path.is_relative_to(translation) else source,
                                      stdout=stream, stderr=subprocess.STDOUT,
                                      env={**os.environ, 'LEAN_PATH':str(build)})
        return dict(module=name, status='checked' if result.returncode == 0 else 'failed',
                    seconds=round(time.monotonic()-begun, 3), returncode=result.returncode)
    pending, done, failed, active, results = set(graph), set(), set(), {}, []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while pending or active:
            while blocked := sorted(name for name in pending if graph[name] & failed):
                for name in blocked:
                    results.append(dict(module=name, status='dependency_failed', seconds=0, returncode=''))
                    failed.add(name)
                    pending.remove(name)
            for name in sorted(pending):
                if graph[name] <= done and len(active) < workers:
                    active[pool.submit(compile_module, name)] = name
            pending.difference_update(active.values())
            if not active:
                if pending:
                    raise RuntimeError('upstream formal imports have a cycle')
                break
            finished, _ = wait(active, return_when=FIRST_COMPLETED)
            for future in finished:
                result = future.result()
                results.append(result)
                name = active.pop(future)
                (done if result['status'] in ('checked', 'retained') else failed).add(name)
    write_tiers(output/'modules.csv', sorted(results, key=lambda row: row['module']),
                fieldnames=['module','status','seconds','returncode'])
    print(json.dumps(dict(targets=targets, modules=len(results), workers=workers,
                          statuses=dict(Counter(row['status'] for row in results)),
                          scope='upstream Lean model theorems; concrete record binding and ISA fidelity remain separate')), flush=True)
    if failed:
        raise RuntimeError('upstream formal modules failed; see '+str(output/'modules.csv'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archives', type=Path,
                        help='retained download archives in the tree raw directory')
    parser.add_argument('--build-linker', action='store_true')
    parser.add_argument('--tree', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--operation-inputs', type=Path, help='ranked compiled Source report')
    parser.add_argument('--linked-operation-inputs', type=Path, help='actual records for the full upstream proof-link input stage')
    parser.add_argument('--repair-linked-inputs', type=Path, help='reuse a complete prior table and retry its recorded pipeline errors')
    parser.add_argument('--empty-stream-fix', action='store_true', help='apply the tracked upstream empty-stream stack-analysis patch')
    parser.add_argument('--segment-observations', type=Path, help='retained actual record translations')
    parser.add_argument('--lea-observations', type=Path, help='retained actual LEA record translations')
    parser.add_argument('--lea-code-observations', type=Path, help='retained LEA records for their code-address relation')
    parser.add_argument('--lea-boundary-observations', action='store_true', help='hardware controls for all RIP64 destinations and displacement boundaries')
    parser.add_argument('--lea-boundary-kind', choices=['rip','self'], default='rip', help='canonical LEA addressing template for the hardware controls')
    parser.add_argument('--register-observations', action='store_true', help='processor/C-adapter controls for scalar widths, aliases and SP conversion')
    parser.add_argument('--register-stack-aliases', action='store_true', help='seed MOV inputs with actual native-SP offsets and private-arena STACK tags')
    parser.add_argument('--register-dispatch', action='store_true', help='run the full MOV dispatcher, including provenance/SP routes and observed flags/vector state')
    parser.add_argument('--register-bpf', action='store_true', help='also compare a normal-load BPF build of the shared adapter using the observed native base')
    parser.add_argument('--oracle-observations', type=Path, nargs='+', help='run existing upstream C oracle sources concurrently in the observation guest')
    parser.add_argument('--operation-family', type=Path, help='actual record inventory for a per-definition proof table')
    parser.add_argument('--proof-results', type=Path, help='retained complete kprog model load results')
    parser.add_argument('--proof-linked-inputs', type=Path, help='retained full proof-link results for per-definition dispositions')
    parser.add_argument('--additional-proof-results', type=Path, nargs='+', default=[], help='additional actual opcode-family model-load receipts')
    parser.add_argument('--fault-observations', type=Path, help='actual UD2 records for a complete kprog model load')
    parser.add_argument('--linked-model-observations', type=Path, help='actual linked proof programs for a normal model load')
    parser.add_argument('--model-load-jobs', type=int, default=1, help='concurrent proof-model loads inside the two-GiB guest')
    parser.add_argument('--model-entry', choices=['private','socket-scalar-choice','socket-scalar-all'], default='private',
                        help='proof-only input ABI; socket scalar choices are a compatibility probe, not native entry certification')
    parser.add_argument('--fault-fragment', action='store_true', help='use the operand-free opcode wrapper without entry-state observers')
    parser.add_argument('--ud2-contexts', type=Path, help='actual UD2 records for Linux bug-table context reporting')
    parser.add_argument('--ud2-observations', type=Path, help='actual UD2 bytes for userspace fault-frame observations')
    parser.add_argument('--call-contexts', type=Path, help='actual CALL records for upstream target-BTF bridge reporting')
    parser.add_argument('--lea-relocation-contexts', type=Path, help='actual LEA records for checked address-only model premises')
    parser.add_argument('--formal-results', type=Path, help='retained model-module outcomes for a premise report')
    parser.add_argument('--native-call-bodies', action='store_true', help='also retain actual Native target-body rendering')
    parser.add_argument('--native-call-relocations', action='store_true', help='also report actual CALL relocation premises')
    parser.add_argument('--formal-targets', nargs='+', help='upstream ISA theorem modules and imports; tv: selects translation-validation modules')
    parser.add_argument('--lean-threads', type=int, help='Lean threads per module; the independent-module pool remains parallel')
    parser.add_argument('--lean-async', action=argparse.BooleanOptionalAction, default=True,
                        help='asynchronous declarations within each Lean module; the module pool remains parallel')
    parser.add_argument('--formal-patches', type=Path, nargs='+', default=[], help='tracked upstream theorem source patches')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--family')
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    args = parser.parse_args()
    if args.oracle_observations:
        run_operation_observer(args.tree,args.output,subject='upstream C lifetime oracles',
                               workers=max(1,args.jobs),oracle_sources=args.oracle_observations)
        (args.output/'receipt.json').write_text(json.dumps(dict(
            sources=[str(path) for path in args.oracle_observations],kprog_commit=COMMIT,
            status='passed',scope='existing upstream C oracles executed in KVM; '
            'bounded adapter/lifetime controls, not concrete entry or whole-definition refinement'),indent=2)+'\n')
        return
    if args.register_observations:
        register_observations(args.tree,args.output,args.jobs,stack_aliases=args.register_stack_aliases,
                              dispatch=args.register_dispatch or args.register_bpf,bpf=args.register_bpf)
        return
    if args.ud2_observations:
        ud2_observations(args.tree,args.ud2_observations,args.output)
        return
    if args.lea_boundary_observations:
        lea_boundary_observations(args.tree,args.output,args.lea_boundary_kind)
        return
    if args.lea_relocation_contexts:
        lea_relocation_contexts(args.lea_relocation_contexts,args.output,args.jobs,args.formal_results)
        return
    if args.linked_operation_inputs:
        linked_operation_inputs(args.tree,args.linked_operation_inputs,args.output,args.jobs,
                                repair=args.repair_linked_inputs,empty_stream_fix=args.empty_stream_fix)
        return
    if args.call_contexts:
        call_contexts(args.tree,args.call_contexts,args.output,args.jobs,bodies=args.native_call_bodies,
                      relocations=args.native_call_relocations)
        return
    if args.ud2_contexts:
        ud2_contexts(args.tree,args.ud2_contexts,args.output,args.jobs,args.formal_results)
        return
    if args.fault_observations or args.linked_model_observations:
        model_observations(args.tree,args.fault_observations or args.linked_model_observations,args.output,
                           opcode_only=args.fault_fragment,linked=bool(args.linked_model_observations),
                           family=args.family or ('nop' if args.linked_model_observations else 'ud2'),entry=args.model_entry,
                           jobs=args.jobs,load_jobs=args.model_load_jobs)
        return
    if args.operation_family:
        operation_family(args.operation_family,args.output,args.family,args.proof_results,args.proof_linked_inputs,
                         args.additional_proof_results)
        return
    if args.formal_targets:
        formal_check(args.tree,args.formal_targets,args.output,args.jobs,
                     lean_threads=args.lean_threads,lean_async=args.lean_async,patches=args.formal_patches)
        return
    if args.segment_observations or args.lea_observations or args.lea_code_observations:
        operation_observations(args.tree, args.segment_observations or args.lea_observations or args.lea_code_observations,
                               args.output, family='lea-code' if args.lea_code_observations else
                               'lea' if args.lea_observations else 'mov-gs')
        return
    if args.operation_inputs:
        operation_inputs(args.tree, args.operation_inputs, args.output,
                         jobs=args.jobs, family=args.family)
        return
    if args.build_linker:
        if args.tree is None:
            parser.error('--build-linker requires --tree')
        build_linker(args.tree,args.jobs,dry_run=args.dry_run)
        return
    if args.archives is None:
        parser.error('installation requires --archives')
    entries = sources()
    if args.dry_run:
        print(json.dumps(dict(commit=COMMIT, prefix=str(PREFIX), sources=entries), indent=2))
        return
    args.archives.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as workers:
        installed = list(workers.map(lambda entry: install_one(entry, args.archives), entries))
    print(json.dumps(dict(commit=COMMIT, prefix=str(PREFIX), installed=installed), indent=2))


if __name__ == '__main__':
    main()
