"""Load-only offset controls in a KVM guest; no tested program is executed."""
from pathlib import Path
import importlib.util,gzip,json,sys,hashlib
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-pointer-store-offsets-20261014';R=ROOT/'results/u-pointer-store-offsets-20261014'
s=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.BUILD=B/'guests';m.BUILD.mkdir(exist_ok=True);m.RAW=R
arm=sys.argv[1];image=Path(sys.argv[2]);out=m.guest(arm,image,'mkdir -p /sys\nmount -t sysfs sysfs /sys\ncd /output\n/control > verdicts.txt 2>&1\necho $? > verdicts.rc',[(B/'control','control')]);print(out.get('verdicts.txt',b'').decode());assert out['verdicts.rc'].strip()==b'0'
(R/(arm+'-identity.json.gz')).write_bytes(gzip.compress(json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source_sha256=hashlib.sha256((ROOT/'tests/typed-kernel-memory/pointer_store_offsets.cpp').read_bytes()).hexdigest())).encode()))
