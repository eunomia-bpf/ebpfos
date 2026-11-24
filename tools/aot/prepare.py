"""Prepare an AOT export batch from the retained whole-image source inputs."""
import argparse
import csv
from collections import defaultdict
import gzip
import json
from pathlib import Path


def plan_inputs(lines):
    """Object and frame-input names, in plan order; '-' carries no file."""
    for line in lines:
        fields = line.split('\t')
        for name in (fields[0], fields[4]):
            if name != '-':
                yield name


def pool_labels(pools, indices=None, *, source_files=None):
    """Bind object-key sidecars to a plan, or rebase prepared entry labels."""
    if isinstance(indices, dict):
        files, pools = pools, indices
        source = source_files if source_files is not None else files
        objects = {str(Path(source.get(name, name)).resolve()): path
                   for name, path in pools.items() if not name.startswith('entry-')}
        entries = {}
        for index, line in enumerate(Path(source['image.tsv']).read_text().splitlines()):
            row = line.split('\t')
            path = pools.get(f'entry-{index}')
            if path is not None:
                entries[(str(Path(source[row[0]]).resolve()), *row[1:3])] = path
        result = {}
        same_plan = source_files is None or source_files is files
        for index, line in enumerate(Path(files['image.tsv']).read_text().splitlines()):
            row = line.split('\t')
            obj = str(Path(files[row[0]]).resolve())
            path = pools.get(f'entry-{index}') if same_plan else entries.get((obj, *row[1:3]))
            if path is None:
                path = objects.get(obj)
            if path is not None:
                result[f'entry-{index}'] = path
        return result
    if indices is None:
        return dict(pools)
    return {f'entry-{local}': pools[f'entry-{source}']
            for local, source in enumerate(indices) if f'entry-{source}' in pools}


def prepare(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    entries = json.loads((source/'entries.json').read_text())
    rows = [line.split('\t') for line in (source/'image.tsv').read_text().splitlines()]
    output.mkdir(parents=True, exist_ok=True)
    files, plan, pools = {}, [], {}
    for index, (entry, row) in enumerate(zip(entries, rows)):
        obj, program, function, _, frames, *binding = row
        # The plan's staged object is the frozen load input. Its producer can
        # be re-emitted or retired after preparation without changing it.
        staged = source/obj
        object_path = staged if staged.is_file() else Path(entry['object'])
        paths = {obj: str(object_path.resolve())}
        if frames != '-':
            paths[frames] = str(source/frames)
        for name, path in paths.items():
            files[name] = path
        # The production loader tries verification before its trusted path.
        plan.append('\t'.join((obj, program, function, 'auto', frames, *binding)))
        if entry.get('constant_pool'):
            pools[f'entry-{index}'] = entry['constant_pool']
    authority = source/'field-authority.tsv'
    if authority.is_file():
        files[authority.name] = str(authority)
    (output/'image.tsv').write_text(''.join(row+'\n' for row in plan))
    files['image.tsv'] = str(output/'image.tsv')
    (output/'files.json').write_text(json.dumps(files, indent=2)+'\n')
    (output/'pools.json').write_text(json.dumps(pools, indent=2)+'\n')
    return len(plan)


def combine(sources, output):
    """Join independent prepared components using the existing image packager.

    Preserve each producer's staged object, including retained versions, rather
    than following an object path its producer may since have re-emitted.
    No component source is compiled or rewritten here.
    """
    from runtime.link.image import prepare as prepare_image
    from tools.aot.frames import frames
    output = Path(output).resolve()
    package = output/'package'
    package.mkdir(parents=True, exist_ok=True)
    entries = []
    for source in map(lambda path: Path(path).resolve(),sources):
        original = json.loads((source/'entries.json').read_text())
        plan = [line.split('\t') for line in (source/'image.tsv').read_text().splitlines()]
        for entry,row in zip(original,plan):
            staged = source/row[0]
            record = dict(entry,object=str(staged if staged.is_file() else Path(entry['object']).resolve()))
            authority = source/'field-authority.tsv'
            if authority.is_file():
                record['field_authority'] = str(authority)
            entries.append(record)
    (package/'entries.json').write_text(json.dumps(entries,indent=2)+'\n')
    prepare_image(entries,package,frame_reader=frames)
    return prepare(package,output)


def combine_load_files(requests, output, *, dry_run=False):
    """Join retained loader maps as data; never re-emit an object or its BTF.

    A request selects target functions from one existing map and carries its
    experiment labels. Different field-authority files keep separate plans,
    because the unchanged loader reads one such sidecar per invocation.
    """
    groups = {}
    for request in requests:
        files = json.loads(Path(request['files']).read_text())
        groups.setdefault(files.get('field-authority.tsv'),[]).append((request,files))
    plans = []
    output = Path(output).resolve()
    for number,(authority,sources) in enumerate(groups.items()):
        folder = output/('plan-%03d' % number)
        files = {'field-authority.tsv':authority} if authority else {}
        lines,origins = [],[]
        for part,(request,mapping) in enumerate(sources):
            for source_entry,line in enumerate(Path(mapping['image.tsv']).read_text().splitlines()):
                row = line.split('\t')
                if row[2] not in request['functions']:
                    continue
                original = row.copy()
                for column in (0,4):
                    if row[column] != '-':
                        key = 'part-%04d/' % part + row[column]
                        files[key] = mapping[row[column]]
                        row[column] = key
                origins.append(dict({key:value for key,value in request.items() if key != 'functions'},
                    entry=len(lines),object=row[0],program=row[1],function=row[2],
                    source_object=original[0],source_entry=source_entry))
                lines.append('\t'.join(row))
        files['image.tsv'] = str(folder/'image.tsv')
        if not dry_run:
            folder.mkdir(parents=True,exist_ok=True)
            (folder/'image.tsv').write_text(''.join(line+'\n' for line in lines))
            (folder/'files.json').write_text(json.dumps(files,indent=2)+'\n')
            (folder/'origins.json').write_text(json.dumps(origins,indent=2)+'\n')
        plans.append(dict(files=str(folder/'files.json'),origins=str(folder/'origins.json'),
                          entries=len(lines),source_maps=len(sources),compile=False))
    return plans


def census_tiers(files_path, census_path, output, *, dry_run=False, supplemental=()):
    """Relabel an existing runtime plan from normal-load census rows as data.

    This does not admit programs: the explicitly selected loader mode runs the
    stock verifier again. Unknown/refused rows retain trusted requests and
    their census status, rather than being counted as verified.
    """
    files=json.loads(Path(files_path).read_text())
    census_path=Path(census_path)
    by_entry=defaultdict(list)
    for source in (census_path,*map(Path,supplemental)):
        verdicts=json.loads(gzip.decompress(source.read_bytes())
                           if source.suffix=='.gz' else source.read_text())
        current=defaultdict(list)
        for verdict in verdicts:
            current[verdict['object'],verdict['program'],verdict['function']].append(
                dict(verdict,census_source=str(source.resolve())))
        for key,values in current.items():
            prior=by_entry.get(key,[])
            if prior and all(row['status']in('verified','rejected')for row in prior):continue
            by_entry[key]=values
    plan=[line.split('\t') for line in Path(files['image.tsv']).read_text().splitlines()]
    groups=defaultdict(list)
    for row in plan:groups[tuple(row[:2])].append(row)
    tiers={}
    for key,aliases in groups.items():
        matches=[by_entry.get(tuple(row[:3]),[]) for row in aliases]
        tiers[key]='verified' if all(group and all(v['status']=='verified' for v in group)
                                    for group in matches) else 'trusted'
    records=[]
    for row in plan:
        observed=by_entry.get(tuple(row[:3]),[])
        row[3]=tiers[tuple(row[:2])]
        records.append(dict(object=row[0],program=row[1],function=row[2],requested_tier=row[3],
            census_status=';'.join(sorted({v['status'] for v in observed})) or 'absent',
            census_class=';'.join(sorted({v.get('first_error_class') or '' for v in observed})),
            census_source=';'.join(sorted({v['census_source']for v in observed})),
            cause=';'.join((v.get('first_diagnostic') or '')[:200] for v in observed)))
    output=Path(output).resolve()
    result=dict(source_files=str(Path(files_path).resolve()),census=str(census_path.resolve()),
        supplemental_censuses=[str(Path(path).resolve())for path in supplemental],
        entries=len(plan),programs=len(tiers),verified_requests=sum(v=='verified' for v in tiers.values()),
        trusted_requests=sum(v=='trusted' for v in tiers.values()),files=str(output/'files.json'),
        compile=False,guest=False,scope='plan requests only; kernel execution_tier must be observed after normal verification')
    if not dry_run:
        output.mkdir(parents=True,exist_ok=True)
        (output/'image.tsv').write_text(''.join('\t'.join(row)+'\n' for row in plan))
        files['image.tsv']=str(output/'image.tsv')
        for name in ('entries.json','catalog.json','catalog.json.gz'):
            metadata=Path(files_path).resolve().parent/name
            if metadata.is_file():files.setdefault(name,str(metadata))
        (output/'files.json').write_text(json.dumps(files,indent=2)+'\n')
        (output/'tier-requests.json').write_text(json.dumps(result,indent=2)+'\n')
        with (output/'tier-requests.csv').open('w',newline='')as stream:
            writer=csv.DictWriter(stream,list(records[0]) if records else ['object','program','function','requested_tier'])
            writer.writeheader();writer.writerows(records)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs=parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--source', type=Path, action='append')
    inputs.add_argument('--requests',type=Path,help='retained loader-map/function selections as JSON data')
    inputs.add_argument('--files',type=Path,help='existing runtime file map, for data-only census tier requests')
    parser.add_argument('--census',type=Path,help='normal-load diagnostics.json for --files; explicit experiment only')
    parser.add_argument('--supplemental-census',type=Path,action='append',default=[],
        help='unknown-only replay diagnostics; retain prior verified/rejected rows and exact result source')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args()
    if args.files:
        if not args.census:parser.error('--files needs --census')
        print(json.dumps(census_tiers(args.files,args.census,args.output,dry_run=args.dry_run,
                                     supplemental=args.supplemental_census)))
        return
    if args.requests:
        print(json.dumps(dict(plans=combine_load_files(json.loads(args.requests.read_text()),args.output,
                                                      dry_run=args.dry_run),compile=False,guest=False)))
        return
    if args.dry_run:
        print(json.dumps(dict(sources=list(map(str,args.source)),output=str(args.output),compile=False,guest=False)))
        return
    count = (prepare(args.source[0],args.output) if len(args.source)==1 else
             combine(args.source,args.output))
    print(json.dumps(dict(entries=count)))


if __name__ == '__main__':
    main()
