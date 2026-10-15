#!/usr/bin/env python3
"""Link a complete WK-admitted cohort; LLVM owns all IR transformations.

This prepares one component, never an independently activated subset. Inputs
are retained typed source units from WK; there is no symbol-specific setup.
"""
import argparse,csv,gzip,hashlib,io,json,os,subprocess
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['manifest','units','storage_pass','audit_tool','source_authority','btf','work','out']:
        p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    for name in ['driver','elf_plugin','field_tool']:
        p.add_argument('--'+name.replace('_','-'),type=Path)
    p.add_argument('--publication-pass',type=Path)
    p.add_argument('--entry-abi',type=Path)
    p.add_argument('--entry-sites',type=Path)
    for name in ['image-link','source-btf','field-relocator']:
        p.add_argument('--'+name,type=Path)
    a=p.parse_args();w=a.work.resolve();o=a.out.resolve()
    if any([a.image_link,a.source_btf,a.field_relocator]) and not all([a.image_link,a.source_btf,a.field_relocator]):
        p.error('image-link, source-btf and field-relocator are required together')
    if bool(a.entry_abi)!=bool(a.entry_sites) or (a.entry_abi and not a.driver):
        p.error('entry-abi and entry-sites require each other and the ELF driver')
    w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
    rows=json.loads(gzip.decompress(a.manifest.read_bytes()))
    if not rows or any(r['status']!='retained' for r in rows):
        raise ValueError('the complete selected source set must be retained')
    if len({r['function'] for r in rows})!=len(rows):
        raise ValueError('duplicate component member')
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()))
    commands=[]
    def command(label,args,accepted=(0,)):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env)
        record=dict(argv=args,rc=r.returncode)
        commands.append(record)
        (o/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(record).encode()+b'\n'+r.stdout+r.stderr))
        (o/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        if r.returncode not in accepted:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-1600:])
        return r.stdout
    bound=w/'bound-units';bound.mkdir(exist_ok=True);units=[]
    for row in rows:
        source=a.units/(str(row['id'])+'.bc')
        if hashlib.sha256(source.read_bytes()).hexdigest()!=row['ir_sha256']:
            raise ValueError('source differs: '+row['function'])
        if a.image_link:
            linked=bound/(str(row['id'])+'-image.bc')
            command('image-'+str(row['id']),[a.image_link.resolve(),source,a.source_btf.resolve(),a.btf.resolve(),linked])
            source=linked
        target=bound/(str(row['id'])+'.bc')
        # A shared live Linux allocation has one existing binding. The normal
        # compiler pass supplies that binding before ordinary static linking;
        # it refuses unbound state rather than creating independent copies.
        command('storage-'+str(row['id']),['opt-18','-load-pass-plugin='+str(a.storage_pass.resolve()),'-passes=ebpfos-native-kernel-globals,globaldce,verify',source,'-o',target])
        units.append(target)
    command('link',['llvm-link-18',*units,'-o',w/'component.bc'])
    library=w/'component.bc'
    if a.publication_pass:
        library=w/'component-contracts.bc'
        command('publication-contracts',['opt-18','-load-pass-plugin='+str(a.publication_pass.resolve()),
            '-passes=ebpfos-btf-publication-arguments,verify',w/'component.bc','-o',library])
    command('bindings',[a.audit_tool.resolve(),library,a.btf.resolve()])
    command('verify',['opt-18','-passes=verify',library,'-disable-output'])
    if any([a.driver,a.elf_plugin,a.field_tool]):
        if not all([a.driver,a.elf_plugin,a.field_tool]):
            p.error('driver, elf-plugin and field-tool are required together')
        entries=w/'entries';entries.write_text(''.join(r['function']+'\n' for r in rows))
        command('driver',[a.driver.resolve(),'--input',library,'--entry-list',entries,'--btf',a.btf.resolve(),'--out',w/'load-component.bc'])
        command('elf-prepare',['opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.elf_plugin.resolve()),'-passes=ebpfos-component-elf,verify',w/'load-component.bc','-o',w/'component-final.bc'])
        command('codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'component-final.bc','-o',w/'component.o'])
        command('fields',[a.field_tool.resolve(),'--input',w/'component-final.bc','--btf',a.btf.resolve(),'--table',w/'scalar.tsv','--report',w/'writes.tsv','--load-table',w/'fields.tsv'])
        # Retain the owning compiler's source authority. The physical native
        # ABI can omit unused formals, so rediscovery from its prototype alone
        # loses existing writes even though these retained bodies are equal.
        # This joins existing metadata; it infers no new permission or type.
        generated=(w/'fields.tsv').read_text()
        (o/'rediscovered-fields.tsv.gz').write_bytes(gzip.compress(generated.encode()))
        data=a.source_authority.read_bytes()
        text=gzip.decompress(data).decode() if a.source_authority.suffix=='.gz' else data.decode()
        if a.image_link:
            original=w/'original-fields.tsv';original.write_text(text)
            relocated=w/'source-fields.tsv'
            command('source-fields',[a.field_relocator.resolve(),a.source_btf.resolve(),a.btf.resolve(),original,
                relocated,w/'source-types.csv','--percpu-symbols'])
            text=relocated.read_text()
        selected={row['function'] for row in rows}
        columns=['function','btf_id','offset','size']
        supplied={tuple(row[key] for key in columns) for row in csv.DictReader(io.StringIO(text),delimiter='\t') if row['function'] in selected}
        supplied.update(tuple(row[key] for key in columns) for row in csv.DictReader(io.StringIO(generated),delimiter='\t'))
        with (w/'fields.tsv').open('w') as stream:
            writer=csv.writer(stream,delimiter='\t',lineterminator='\n');writer.writerow(columns);writer.writerows(sorted(supplied))
        (o/'fields.tsv.gz').write_bytes(gzip.compress((w/'fields.tsv').read_bytes()))

    if a.entry_abi:
        # Read-only native-entry planning keeps refused ABI/slot rows visible;
        # it creates no adapters and does not claim activation or admission.
        command('native-entry-abi',[a.entry_abi.resolve(),library,a.btf.resolve(),
            w/'entries',w/'native-abi.json'],accepted=(0,6))
        data=command('native-entry-sites',[a.entry_sites.resolve(),a.btf.resolve(),w/'native-abi.json'])
        (w/'entry-sites.json').write_bytes(data)
        (o/'native-abi.json.gz').write_bytes(gzip.compress((w/'native-abi.json').read_bytes()))
        (o/'entry-sites.json.gz').write_bytes(gzip.compress(data))

    (o/'selection.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
    print(json.dumps(dict(selected=len(rows),linked=len(rows),active_together=0,admitted=False)),flush=True)

if __name__=='__main__':main()
