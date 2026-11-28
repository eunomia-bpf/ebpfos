import json,os,subprocess,sys,time
from pathlib import Path
def identity(pid):
 s=Path('/proc/'+str(pid)+'/stat').read_text().rsplit(')',1)[1].split()
 return dict(pid=pid,start_ticks=int(s[19]),session=int(s[3]))
path=Path(sys.argv[1]);mode=sys.argv[2]
if mode=='nested':
 leaf=subprocess.Popen([sys.executable,'-c','import time;time.sleep(3600)'],start_new_session=True)
 path.write_text(json.dumps([identity(os.getpid()),identity(leaf.pid)]))
 time.sleep(3600)
else:
 nested=path.with_name(path.name+'.nested')
 child=subprocess.Popen([sys.executable,__file__,str(nested),'nested'],start_new_session=True)
 while not nested.exists():time.sleep(.02)
 path.write_text(json.dumps([identity(os.getpid()),*json.loads(nested.read_text())]))
 time.sleep(3600)
