import os, struct, mmap, tempfile, time, json
from pathlib import Path
HEADER=struct.Struct('<8sQQQ')
ROW=struct.Struct('<QQQqB7x')
MAGIC=b'DLOCA001'

def scan(roots, target, metadata=None, cancelled=lambda:False, progress=lambda n:None):
    target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
    start=time.monotonic(); count=0; errors=0
    with tempfile.TemporaryFile() as rows, tempfile.TemporaryFile() as strings:
        stack=[(os.fspath(root),os.fspath(root)) for root in roots]
        while stack:
            if cancelled(): raise InterruptedError('Scan abgebrochen')
            directory,label=stack.pop()
            try:
                with os.scandir(directory) as entries:
                    for e in entries:
                        if cancelled(): raise InterruptedError('Scan abgebrochen')
                        try:
                            s=e.stat(follow_symlinks=False); d=e.is_dir(follow_symlinks=False)
                        except OSError: errors+=1; continue
                        path=os.path.join(label,e.name); raw=os.fsencode(path); offset=strings.tell(); strings.write(raw)
                        rows.write(ROW.pack(offset,len(raw),s.st_size,s.st_mtime_ns,d)); count+=1
                        if d: stack.append((e.path,path))
                        if count%4096==0: progress(count)
            except InterruptedError: raise
            except OSError: errors+=1
        if cancelled(): raise InterruptedError('Scan abgebrochen')
        import shutil
        meta=json.dumps(dict(metadata or {}, roots=list(map(os.fspath,roots)), errors=errors, scanned=time.time()),ensure_ascii=True).encode()
        fd,tmp=tempfile.mkstemp(dir=target.parent)
        try:
            with os.fdopen(fd,'wb') as out:
                out.write(HEADER.pack(MAGIC,count,len(meta),HEADER.size+len(meta)+count*ROW.size)); out.write(meta)
                for src in (rows,strings): src.seek(0); shutil.copyfileobj(src,out,1024*1024)
                out.flush(); os.fsync(out.fileno())
            if cancelled(): raise InterruptedError('Scan abgebrochen')
            os.replace(tmp,target)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    return count,errors,time.monotonic()-start

class Catalog:
    def __init__(self,path):
        self.file=open(path,'rb')
        try:
            self.map=mmap.mmap(self.file.fileno(),0,access=mmap.ACCESS_READ)
            magic,self.count,n,self.pool=HEADER.unpack_from(self.map)
            self.base=HEADER.size+n
            if magic!=MAGIC or self.pool!=self.base+self.count*ROW.size or self.pool>len(self.map): raise ValueError('Ungültiger Katalog')
            self.metadata=json.loads(self.map[HEADER.size:self.base])
        except Exception:
            if hasattr(self,'map'): self.map.close()
            self.file.close(); raise
    def row(self,i):
        if not 0<=i<self.count: raise IndexError(i)
        off,n,size,mtime,d=ROW.unpack_from(self.map,self.base+i*ROW.size)
        if self.pool+off+n>len(self.map): raise ValueError('Ungültiger Pfad')
        return os.fsdecode(self.map[self.pool+off:self.pool+off+n]),size,mtime,bool(d)
    def search(self,query):
        q=query.casefold()
        for i in range(self.count):
            r=self.row(i)
            if q in r[0].casefold(): yield r
    def close(self): self.map.close(); self.file.close()
    def __enter__(self): return self
    def __exit__(self,*args): self.close()
