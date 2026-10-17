#!/usr/bin/env python3
"""Read stopped-store operands from retained KVM logs without new loads."""
import argparse,csv,gzip,json,re,tarfile
from collections import Counter
from pathlib import Path

def registers(line):
    # Split only at printed register names: ranges themselves contain spaces.
    return dict(re.findall(r'\bR(\d+)=(.*?)(?=\s+R\d+=|\s+fp[-+\d]|$)',line))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    result=json.load(gzip.open(a.run/'result.json.gz'))
    selected=[r for r in result['root_rows']
              if r.get('own_body_verdict')=='rejected' and
              r.get('verifier_message','').startswith('pointer store:')]
    wanted={r['own_body_evidence']['load_id'] for r in selected};logs={}
    for archive in sorted((a.run/'kvm').glob('*.tar.gz')):
        with tarfile.open(archive)as z:
            for member in z:
                name=Path(member.name).name
                if member.isfile() and name.endswith('.verifier') and name[:-9].isdigit():
                    i=int(name[:-9])
                    if i in wanted:
                        text=z.extractfile(member).read().decode()
                        if i in logs:assert logs[i][0]==text
                        logs[i]=(text,str(archive),member.name)
    rows=[]
    for row in selected:
        own=row['own_body_evidence'];text,archive,member=logs[own['load_id']]
        lines=text.splitlines();pc=own['instruction']
        stop=max(i for i,line in enumerate(lines)
                 if re.match(r'^\s*'+str(pc)+r': \([0-9a-f]+\)',line))
        state={};instruction=lines[stop]
        for line in lines[:stop]:
            if line.startswith('Validating '):state={}
            state.update(registers(line))
        match=re.search(r'\(u\d+ \*\)\(r(\d+) [+-]\d+\)',instruction)
        destination=match[1]if match else ''
        source=re.search(r'\) = r(\d+)\s*$',instruction)
        source=source[1]if source else ''
        if 'atomic' in instruction:
            match=re.search(r'\(u\d+ \*\)\(r(\d+) [+-]\d+\)',instruction)
            destination=match[1]if match else destination
            match=re.search(r', r(\d+)\)\s*$',instruction)
            source=match[1]if match else source
        source_state=state.get(source,'')if source else 'immediate'
        kind=('function token'if source_state.startswith('func(')else
              'bounded memory'if source_state.startswith('mem(')else
              'scalar'if source_state.startswith('scalar(')else
              'immediate'if not source else'other or unprinted')
        rows.append(dict(function=row['function'],load_id=own['load_id'],instruction=pc,
            normalized_cause=row['normalized_cause'],diagnostic=own['message'],
            stopped_instruction=instruction.strip(),destination_register=destination,
            destination_state=state.get(destination,''),source_register=source,
            source_state=source_state,source_kind=kind,archive=archive,member=member))
    if rows:
        with(a.out/'functions.csv').open('w')as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(rows)
    groups=Counter((r['normalized_cause'],r['source_kind'])for r in rows)
    with(a.out/'breakdown.csv').open('w')as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['normalized_cause','source_kind','functions'])
        writer.writerows((cause,kind,count)for(cause,kind),count in sorted(groups.items(),key=lambda v:(v[0][0],-v[1],v[0][1])))
    for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000
    print(json.dumps(dict(stops=len(rows),compiler_calls=0,KVM_calls=0)))

if __name__=='__main__':main()
