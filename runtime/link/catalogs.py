"""Transport catalogs and named commands; admission remains in the live loader."""
import gzip,json
from pathlib import Path

def catalog_path(value,base=Path('.')):
    if not isinstance(value,dict):return (base/value).resolve()
    index=(base/value['index']).resolve();payload=index.read_bytes()
    rows=json.loads(gzip.decompress(payload)if index.suffix=='.gz'else payload)
    choices=[row for row in rows if row['version']==value['version']]
    if len(choices)!=1:raise ValueError('catalogue version unavailable or ambiguous: '+value['version'])
    return (index.parent/choices[0]['catalog']).resolve()

def component_names(catalogs):
    """One named selection covers every member of each offered version.

    Keep refused rows: only the live loader decides eligibility. Matching
    membership prevents a policy experiment from silently testing different
    components or omitting additional exports from a multi-function catalogue.
    """
    previous=None
    for path in catalogs:
        path=catalog_path(path);payload=path.read_bytes()
        rows=json.loads(gzip.decompress(payload)if path.suffix=='.gz'else payload)
        if not isinstance(rows,list)or not rows:raise ValueError('empty component catalogue')
        names=[]
        for row in rows:
            name=row.get('function')if isinstance(row,dict)else None
            if not isinstance(name,str)or not name:raise ValueError('component member needs a function name')
            if name in names:raise ValueError('duplicate component member: '+name)
            names.append(name)
        names=sorted(names)
        if previous is not None and names!=previous:raise ValueError('component versions have different function sets')
        previous=names
    if previous is None:raise ValueError('no component catalogues')
    return previous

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
        initial=stage_catalog(catalog_path(job['catalog'],base))
        command_file=resolve(job['commands']);commands=[]
        for line in command_file.read_text().splitlines():
            if not line.strip():continue
            command=json.loads(line)
            if isinstance(command.get('catalog'),(str,dict)):
                host=catalog_path(command['catalog'],command_file.parent)
                # Preserve missing/non-file requests for the live protocol's
                # ordinary error reply, including explicitly tested refusals.
                if host.is_file():command['catalog']=stage_catalog(host)
            commands.append(command)
        target=work/f'commands-{i}.jsonl';target.write_text(''.join(json.dumps(c)+'\n'for c in commands));files[target.name]=target
        job['_guest_catalog']=initial
