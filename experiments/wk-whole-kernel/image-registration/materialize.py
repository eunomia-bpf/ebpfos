#!/usr/bin/env python3
"""Restore archived checked inputs for the ordinary cold loader to verify again."""
import argparse,csv,gzip,json,zipfile
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    locations={r['function']:r for r in csv.DictReader(Path(__file__).with_name('retained-artifacts.csv').open())}
    snapshot=json.loads(gzip.decompress((a.raw/'current-functions.json.gz').read_bytes()))
    with zipfile.ZipFile(a.raw/'replay-inputs.zip')as archive:
        for row in snapshot:
            destination=a.out/row['function'];destination.mkdir(exist_ok=True)
            for kind in ['object','fields','ir']:
                member=locations[row['function']][kind+'_member']
                target=destination/Path(member).name;target.write_bytes(archive.read(member))
                if kind!='ir':row[kind]=str(target.resolve())
    (a.out/'functions.json').write_text(json.dumps(snapshot)+'\n')
    print(json.dumps(dict(functions=len(snapshot),snapshot=str((a.out/'functions.json').resolve()),KVM_calls=0)))


if __name__=='__main__':main()
