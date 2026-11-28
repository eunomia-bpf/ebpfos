"""Fetch the original pinned Bazel userspace artifact; build no image or kernel."""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
url='https://github.com/bazelbuild/bazel/releases/download/6.5.0/bazel-6.5.0-linux-x86_64';expected='a40ac69263440761199fcb8da47ad4e3f328cbe79ffbf4ecc14e5ba252857307';target=a.out/'bazel-6.5.0-linux-x86_64'
rc=0
if not target.exists():rc=subprocess.run(['curl','-fL','--retry','3','--connect-timeout','30','-o',str(target),url]).returncode
actual=hashlib.sha256(target.read_bytes()).hexdigest()if target.exists()else None
record=dict(source_commit='623fcce634',source_config='configs/benchmarks/workload-sources.mk',source_fetch_recipe='mk/workload.mk',version='6.5.0',url=url,path=str(target),bytes=target.stat().st_size if target.exists()else None,curl_returncode=rc,sha256=actual,expected_sha256=expected,original_pin_matches=actual==expected,image_or_kernel_build=False,executed=False)
if rc==0 and actual==expected:target.chmod(0o755)
(a.out/'fetch.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record));raise SystemExit(rc or int(actual!=expected))
