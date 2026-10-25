"""Inspect two ordinary-call measurement interfaces; this is not a timing run."""
from pathlib import Path
import gzip,json,re,sys

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table


def main():
    state=json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text())
    raw=Path(state['raw'])
    session=json.loads((HERE/'session.json').read_text())
    image=Path(session['image']).parents[3]
    config=image/'.config'
    definition=image.parent/'selected-compiler-v2.def'
    config_text=config.read_text()
    definition_text=definition.read_text()
    module_line=next((line for line in config_text.splitlines()
                      if line.startswith(('CONFIG_MODULES=','# CONFIG_MODULES '))), 'CONFIG_MODULES absent')
    data=[dict(interface='external kernel-module call harness',available=int(module_line=='CONFIG_MODULES=y'),
               evidence=module_line,source=str(config),scope='configuration inspection only;no module build/load attempted')]
    for name in ['is_mergeable_anon_vma','can_vma_merge_left','can_vma_merge_right','ktime_get_raw_fast_ns']:
        lines=[line for line in definition_text.splitlines()if '"'+name+'"'in line]
        data.append(dict(interface='declared native boundary: '+name,available=int(bool(lines)),
                         evidence=';'.join(lines)if lines else'no exact name in this selected definition',
                         source=str(definition),scope='selected definition only;not a query of every kernel registration'))
    table(HERE,'cost-interfaces',data)
    (raw/'cost-interface-inputs.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(config=config_text,definition=definition_text,config_source=str(config),definition_source=str(definition))).encode(),mtime=0))
    (raw/'cost-interface-reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    print(json.dumps(dict(host_inspections=len(data),compiler_calls=0,KVM_calls=0,timings=0)),flush=True)


if __name__=='__main__':
    main()
