"""Compile source-derived static spans beside the original image allocations.

This supplies enumeration data, never ownership or a program-tier decision.
Dynamic allocation, indirect lifetime calls and conditional storage remain in
the returned source obligations for the layout admission step.
"""
import json
from pathlib import Path
import subprocess

from runtime.link.layout_flow import derive
from runtime.link.layout_sources import documents as source_documents


def prepare(original_ir, documents, *, work, tool=None):
    from runtime.link.component_version import ROOT
    work=Path(work).resolve();work.mkdir(parents=True, exist_ok=True)
    expanded=[]
    for value in documents:
        document=json.loads(Path(value).read_text()) if isinstance(value, (str, Path)) else value
        expanded.extend(source_documents(document, document['types']) if 'units' in document else [document])
    derived=derive(expanded)
    storage=[];records={};functions={}
    for document in expanded:
        flow=document.get('source_flow')
        if not flow:
            raise ValueError('source population compilation requires source flow in every unit')
        storage.extend(flow['storage'])
        for record in flow['records']:
            previous=records.setdefault(record['id'], record)
            if previous!=record:
                raise ValueError('inconsistent configured source record: '+record['id'])
        for function in flow['functions']:
            functions[function['id']]=function
    source=work/'source.json'
    source.write_text(json.dumps(dict(source_flow=dict(schema=1, storage=storage,
        records=list(records.values()), functions=list(functions.values()))), indent=2)+'\n')
    if tool is None:
        tool=work/'static-roots'
        subprocess.run(['python3', ROOT/'tools/compiler.py', 'migrate',
                        'build-static-roots', tool], check=True)
    output=work/'populations.bc';report=work/'populations.json'
    output.unlink(missing_ok=True);report.unlink(missing_ok=True)
    subprocess.run([Path(tool).resolve(), Path(original_ir).resolve(), source, output, report], check=True)
    receipt=json.loads(report.read_text())
    for record in derived['records']:
        record['static_spans']=[row for row in receipt['populations'] if row['type']==record['id']]
        record['storage_obligations']=[row for row in receipt['obligations'] if row['type']==record['id']]
    result=dict(ir=str(output), report=str(report), records=derived['records'],
        scope='compiler-bound static spans and source lifetime sites; complete live populations, ownership and quiescence require layout admission')
    (work/'source-populations.json').write_text(json.dumps(result, indent=2)+'\n')
    return result
