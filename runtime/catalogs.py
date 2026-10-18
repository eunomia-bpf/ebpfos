"""Transport catalogs and named commands; admission remains in the live loader."""
import gzip,json
from pathlib import Path

def stage_sessions(sessions,base,work,files):
    def resolve(value,parent=base):return (parent/value).resolve()
    for i,job in enumerate(sessions):
        catalogs={}
        def stage_catalog(host):
            if host in catalogs:return catalogs[host]
            number=len(catalogs);name=f'catalog-{i}-{number}.json';catalogs[host]='/'+name
            payload=host.read_bytes();rows=json.loads(gzip.decompress(payload)if host.suffix=='.gz'else payload)
            staged=[]
            for j,row in enumerate(rows):
                row=dict(row)
                for key in ['object','fields']:
                    if key not in row:continue
                    artifact=Path(row[key]);parent=resolve(job[key+'-base'])if key+'-base'in job else host.parent
                    source=artifact if artifact.is_file()else parent/str(artifact).lstrip('/')
                    guest=f'candidate-{i}-{number}-{j}-{key}';files[guest]=source;row[key]='/'+guest
                staged.append(row)
            target=work/name;target.write_text(json.dumps(staged));files[name]=target
            return '/'+name
        initial=stage_catalog(resolve(job['catalog']))
        command_file=resolve(job['commands']);commands=[]
        for line in command_file.read_text().splitlines():
            if not line.strip():continue
            command=json.loads(line)
            if isinstance(command.get('catalog'),str):
                host=resolve(command['catalog'],command_file.parent)
                # Preserve missing/non-file requests for the live protocol's
                # ordinary error reply, including explicitly tested refusals.
                if host.is_file():command['catalog']=stage_catalog(host)
            commands.append(command)
        target=work/f'commands-{i}.jsonl';target.write_text(''.join(json.dumps(c)+'\n'for c in commands));files[target.name]=target
        job['_guest_catalog']=initial
