"""Project retained patches onto component proposal inputs, without building.

Only the changed files are retained as proposal data. The kernel checkout,
image and compiler are never modified; patch context failures remain records.
"""
from pathlib import Path
import subprocess

from tools.aot.outputs import publish


def project_files(originals, patch, folder, *, directions=('reverse', 'forward')):
    """Shared zero-fuzz projection used by real fixes and update streams."""
    folder,patch=Path(folder),Path(patch).resolve()
    baseline=folder/'baseline';baseline.mkdir(parents=True,exist_ok=True)
    files=list(originals)
    for name,original in originals.items():
        original=Path(original)
        if original.is_file():
            target=baseline/name;target.parent.mkdir(parents=True,exist_ok=True)
            publish(original,target)
    attempts,direction=[],None
    for mode in directions:
        argv=['patch','-p1','--batch','--fuzz=0','--no-backup-if-mismatch',
              '--reverse'if mode=='reverse'else'--forward','-i',str(patch)]
        probe=subprocess.run([*argv,'--dry-run'],cwd=baseline,capture_output=True,text=True)
        attempts.append(dict(direction=mode,returncode=probe.returncode,
                             stdout=probe.stdout,stderr=probe.stderr))
        if probe.returncode:continue
        direction=mode
        for version in ['old','new']:
            destination=folder/version;destination.mkdir(exist_ok=True)
            for name in files:
                original=baseline/name
                if original.is_file():
                    target=destination/name;target.parent.mkdir(parents=True,exist_ok=True)
                    publish(original,target)
        destination=folder/('old'if mode=='reverse'else'new')
        applied=subprocess.run(argv,cwd=destination,capture_output=True,text=True)
        attempts.append(dict(direction=mode,applied=True,returncode=applied.returncode,
                             stdout=applied.stdout,stderr=applied.stderr))
        if applied.returncode:direction=None
        break
    return dict(direction=direction,files=files,attempts=attempts,
                status='projected'if direction else'patch_did_not_apply')
