"""Read ordered objects and retain numeric text IDs from the game's loaded script tables."""
import struct
from pathlib import Path
from kbo import WORK
store=WORK/'source/loaded'
def array(d,i):
 w=d[i]-12;assert 0<w<=4,(i,d[i]);n=int.from_bytes(d[i+1:i+1+w],'little')
 i+=1+w;b=d[i]-12;i+=1;assert 0<b<=4,(i,n,b)
 return [int.from_bytes(d[j:j+b],'little') for j in range(i,i+n*b,b)],i+n*b
def keys(d):
 x,i=array(d,0);y,i=array(d,i);z,i=array(d,i)
 def name(ptr):
  t=[];a=y[ptr]
  while a:
   b=y[a];t.append(a-x[b]);a=b
  return bytes(reversed(t)).decode('utf-8','replace')
 return [name(q) for q in z],i

class Text(str):
    def __new__(cls,value,idx):
        obj=str.__new__(cls,value)
        obj.idx=idx
        return obj

class Script:
    def __init__(self,f):
        self.file=f
        self.name,pos,head,size,_=f.stem.rsplit('_',4)
        self.pos,self.head,self.size=map(int,(pos,head,size))
        d=self.d=f.read_bytes()[:self.pos+self.size]
        self.keys,root=keys(d)
        values,start=array(d,self.pos)
        assert start==self.pos+self.head
        self.strings=[Text(d[start+p:d.index(0,start+p)].decode('utf-8','replace'),j) for j,p in enumerate(values)]
        self.root=self.object(root)
    def object(self,p):
        d=self.d
        t=d[p];p+=1
        if t<5:return [None,None,False,True,0][t]
        if t<=12:return int.from_bytes(d[p:p+t-4],'little',signed=True)
        if t<=20:return array(d,p-1)[0]
        if t<=24:return self.strings[int.from_bytes(d[p:p+t-20],'little')]
        if t<=28:return ('asset',int.from_bytes(d[p:p+t-24],'little'))
        if t==29:return 0.0
        if t==30:return struct.unpack_from('<f',d,p)[0]
        if t==31:return struct.unpack_from('<d',d,p)[0]
        if t==32:
            indices,z=array(d,p)
            return [self.object(z+offset) for offset in indices]
        if t==33:
            ids,a=array(d,p)
            offsets,z=array(d,a)
            return {self.keys[i]:self.object(z+o) for i,o in zip(ids,offsets,strict=True)}
        raise ValueError((p,t))
def load(n):
    return Script(next(store.glob('scenario%03d_*.bin'%n)))
