"""Write and read bounded CSV result tables."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics,zipfile

def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def table(out,name,data,fields=None):
 if not data and not fields:return
 fields=fields or list(data[0]);stream=io.StringIO()
 writer=csv.DictWriter(stream,fields,lineterminator='\n');writer.writeheader()
 header=stream.getvalue().encode();chunks=[];current=bytearray(header)
 for row in data:
  stream.seek(0);stream.truncate();writer.writerow(row);encoded=stream.getvalue().encode()
  if len(header)+len(encoded)>1_000_000:raise ValueError('measurement CSV row exceeds 1 MB: '+name)
  if len(current)+len(encoded)>1_000_000:chunks.append(bytes(current));current=bytearray(header)
  current.extend(encoded)
 chunks.append(bytes(current))
 pages={}
 for index,chunk in enumerate(chunks,1):
  path=out/(name+(''if len(chunks)==1 else f'-{index:02d}')+'.csv')
  pages[path]=chunk
 previous=[path for path in out.iterdir()
           if re.fullmatch(re.escape(name)+r'(?:-\d+)?\.csv',path.name)]
 if previous and (set(previous)!=set(pages) or
                  any(path.read_bytes()!=pages[path] for path in previous)):
  # Keep the entire prior table, including overwritten and obsolete pages.
  # The ordinary reader sees only the new top-level pagination.
  index=1
  retained=out/(name+'-previous')/f'{index:03d}'
  while retained.exists():
   index+=1;retained=retained.parent/f'{index:03d}'
  retained.mkdir(parents=True)
  for path in previous:path.rename(retained/path.name)
 for path,chunk in pages.items():path.write_bytes(chunk)

def table_rows(out,name):
 """Read a plain extract or its numbered parts in their original row order."""
 csv.field_size_limit(max(csv.field_size_limit(),1_000_000))
 single=out/(name+'.csv')
 paths=[single]if single.exists()else sorted((p for p in out.iterdir()if re.fullmatch(re.escape(name)+r'-\d+\.csv',p.name)),key=lambda p:int(p.stem.rsplit('-',1)[1]))
 return [r for path in paths for r in csv.DictReader(io.StringIO(path.read_text()))]
