"""Commit explicit evidence paths and owned table rows without foreign hunks."""
from pathlib import Path
import json,os,shutil,subprocess,tempfile,time,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from tools.common import file_lock

def _git(root,*args,index=None,data=None):
 env=dict(os.environ)
 if index:env['GIT_INDEX_FILE']=str(index)
 p=subprocess.run(['git',*args],cwd=root,env=env,input=data,capture_output=True)
 if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode(errors='replace'))
 return p.stdout

def replace_row(data,prefix,row):
 lines=data.decode().splitlines(keepends=True);found=[i for i,l in enumerate(lines)if l.startswith(prefix)]
 for i in found:lines[i]=row.rstrip('\n')+'\n'
 if not found:lines.append(row.rstrip('\n')+'\n')
 return ''.join(lines).encode()

def commit_selected(root,paths,row_edits,message,*,patch_edits=None,preserved_patch_edits=None,removed_paths=()):
 """Use a cached private index; preserve foreign staged and working changes.

 paths are explicit ordinary pathspecs; row_edits maps shared paths to
 (owned prefix,new complete row), or a list of those pairs for one table.
 preserved_patch_edits supplies the separately reviewed index patch when
 owned changes are already staged beside an overlapping foreign change.
 removed_paths untracks retained local records without changing their bytes.
 No branch/worktree or worktree rewrite.
 """
 patch_edits=patch_edits or{};preserved_patch_edits=preserved_patch_edits or{}
 root=Path(root)
 gitdir=Path(_git(root,'rev-parse','--absolute-git-dir').decode().strip());lock=gitdir/'index.lock'
 while True:
  try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);break
  except FileExistsError:
   time.sleep(0.05)
 os.close(fd);temporary=[]
 try:
  parent=_git(root,'rev-parse','HEAD').decode().strip()
  for label in ['selected','preserved']:
   descriptor,name=tempfile.mkstemp(prefix='wk-'+label+'-',dir=gitdir);os.close(descriptor);p=Path(name);temporary.append(p);shutil.copy2(gitdir/'index',p)
  selected,preserved=temporary
  staged=_git(root,'diff','--cached','--no-renames','--name-only','-z',index=selected).split(b'\0');staged=[p.decode()for p in staged if p]
  if staged:_git(root,'restore','--staged','--source=HEAD','--',*staged,index=selected)
  paths=sorted(set(paths))
  if paths:_git(root,'add','--',*paths,index=selected)
  removed_paths=set(removed_paths)
  if removed_paths:
   for index in (selected,preserved):_git(root,'update-index','--force-remove','--',*sorted(removed_paths),index=index)
  def blob(path,data,index):
   oid=_git(root,'hash-object','-w','--stdin',data=data).decode().strip()
   _git(root,'update-index','--add','--cacheinfo','100644,'+oid+','+path,index=index)
  for path,edits in row_edits.items():
   if isinstance(edits[0],str):edits=[edits]
   old=_git(root,'show',parent+':'+path);kept=_git(root,'show',':'+path,index=preserved)
   for prefix,row in edits:
    old=replace_row(old,prefix,row);kept=replace_row(kept,prefix,row)
   blob(path,old,selected)
   # Rebase any staged foreign rows onto the newly committed owned row.
   blob(path,kept,preserved)
  for path,patch in patch_edits.items():
   # Standard Git three-way application preserves committed and staged
   # foreign paragraphs;conflicts remain only in these disposable indexes.
   for index in [selected,preserved]:
    actual=preserved_patch_edits.get(path,patch)if index==preserved else patch
    if actual:_git(root,'apply','--cached','--3way','-',index=index,data=actual)
  changed=_git(root,'diff','--cached','--no-renames','--name-only','-z',index=selected).split(b'\0');changed={p.decode()for p in changed if p}
  if not changed:return parent
  # Every index mutation above names an explicit path. A pathspec on commit
  # would reread the shared worktree and capture its foreign document rows.
  _git(root,'commit','-m',message,index=selected)
  commit=_git(root,'rev-parse','HEAD').decode().strip()
  # Pathspecs may name directories. Restore concrete index entries, not a
  # tree via --cacheinfo: Git expands that tree without adding a slash to
  # its prefix. Include deleted leaves from the committed diff as well.
  ordinary=_git(root,'ls-files','-z','--',*paths,index=selected).split(b'\0')if paths else[]
  ordinary={p.decode()for p in ordinary if p}|(changed-set(row_edits)-set(patch_edits)-removed_paths)
  for path in sorted(ordinary):
   # Ordinary paths belong wholly to this step; unrelated staged entries
   # remain in the preserved cached index,including their stat information.
   entry=_git(root,'ls-tree',commit,'--',path).decode().strip()
   if entry:
    mode,kind,tail=entry.split(' ',2);oid,name=tail.split('\t',1)
    _git(root,'update-index','--add','--cacheinfo',mode+','+oid+','+path,index=preserved)
   else:_git(root,'update-index','--force-remove','--',path,index=preserved)
  os.replace(preserved,gitdir/'index')
  return commit
 finally:
  for p in temporary:
   p.unlink(missing_ok=True);p.with_name(p.name+'.lock').unlink(missing_ok=True)
  lock.unlink(missing_ok=True)

def publish(root,paths,row_edits,note,*,pending_whole_files=(),patch_edits=None,coalesce_pending=False):
 priority=Path(root)/'.build/wk-whole-kernel/publication-owned.lock';priority.parent.mkdir(parents=True,exist_ok=True)
 with file_lock(priority):
  return _publish_reserved(root,paths,row_edits,note,pending_whole_files=pending_whole_files,patch_edits=patch_edits,coalesce_pending=coalesce_pending)

def _publish_reserved(root,paths,row_edits,note,*,pending_whole_files=(),patch_edits=None,coalesce_pending=False):
 """Publish selected changes after recovering any pending push."""
 from publication import locked,save,state_path,_push,contents
 root=Path(root);patch_edits=patch_edits or{}
 with locked(root)as phase:
  state=json.loads(phase.read_text());now=time.time()
  if state.get('committed'):_push(root,phase,state,now)
  selected=set(paths);rows=dict(row_edits);notes=[]
  if coalesce_pending:
   # Take the existing explicit queue in this same mutation phase. An owned
   # document step includes the queued census/headline tables.
   # Shared documents keep their selected hunks. Other queued paths use
   # their actual current contents without a snapshot-equality precondition.
   for name,expected in state.get('paths',{}).items():
    if name in selected or name in patch_edits or(name in rows and name not in pending_whole_files):continue
    selected.add(name);rows.pop(name,None)
   notes=list(state.get('notes',[]))
  selected=sorted(selected)
  subject=note.splitlines()[0]if note.startswith('WK: ')else'WK: publish task observations'
  commit=commit_selected(root,selected,rows,subject+'\n\n'+note+(''if not notes else'\n\n'+'\n'.join(notes)),patch_edits=patch_edits)
  expected={}
  for path in sorted(set(selected)|set(rows)|set(patch_edits)):
   present=_git(root,'ls-tree','--name-only',commit,'--',path)
   expected[path]=contents(_git(root,'show',commit+':'+path))if present else None
  for name in selected:state.setdefault('paths',{})[name]=expected[name]
  for name in set(rows)|set(patch_edits):
   # A formerly queued shared document must not later publish foreign rows.
   # Explicit whole-file owners (e.g.the WK census status) retain their
   # newer outside-line data as its actual current bytes.
   if name in pending_whole_files:state.setdefault('paths',{})[name]=contents((root/name).read_bytes())
   else:state.setdefault('paths',{}).pop(name,None)
  state['committed']=dict(commit=commit,paths=expected,notes=notes);state['last']=now;save(phase,state);return _push(root,phase,state,now)
