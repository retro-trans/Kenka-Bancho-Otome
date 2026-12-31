"""Test the shipped lookup function against a local copy of just the live gate table.
The emulator API is read-only. Both test writes go to Python-owned arrays.
"""
from qa_vita import profile, v, check
from ctypes import (CFUNCTYPE, c_void_p, c_uint32, c_uint64, c_bool, CDLL,
                    Structure, POINTER, memmove, string_at, byref)
from struct import pack, unpack

def snapshot(addr,n):
    return b''.join(bytes.fromhex(v.debug('memory',address=x,count=min(4096,addr+n-x))['hex'])
                    for x in range(addr,addr+n,4096))

read=CFUNCTYPE(c_bool,c_void_p,c_void_p,c_uint32,c_uint32)
write=CFUNCTYPE(c_bool,c_void_p,c_uint32,c_void_p,c_uint32)
reserve=CFUNCTYPE(c_uint32,c_void_p,c_uint32)
class Guest(Structure):
    _fields_=[('mem',c_void_p),('read',read),('write',write),('alloc',reserve),('frame',c_uint64),
              ('translation',c_uint32),('last_match',c_uint32)]

def replay(table,valid):
    address=0x8cbfda40
    base=0x8d1c0f88
    desc=pack('<5I',base,base,base+31259,base+31259+363,base+31259+4670)
    blocks={address-8:desc,base+31259:table}
    changes=[]
    @read
    def get(_,dst,src,n):
        data=bytearray(n)
        for a,b in blocks.items():
            if src<=a and a+len(b)<=src+n:
                data[a-src:a-src+len(b)]=b
        memmove(dst,bytes(data),n)
        return True
    @write
    def put(_,a,p,n):
        changes.append(a)
        blocks[a]=string_at(p,n)
        return True
    dll=CDLL(str(profile/'KboText.dll'))
    dll.kbo_english.argtypes=[POINTER(Guest)]
    dll.kbo_english.restype=None
    g=Guest(None,get,put,reserve(lambda m,n:0x80030000),3,0,0)
    dll.kbo_english(byref(g))
    if valid:
        assert changes==[0x80050000,address]
        assert b'So this is Shishiku Academy' in blocks[changes[0]]
    else:
        assert not changes
    print('OK',valid,[hex(a) for a in changes])

if __name__=='__main__':
    import sys,os,tempfile
    assert check()['paused']
    origin,base=unpack('<II',snapshot(int(sys.argv[1],16)-8,8))
    assert origin==base and 0x8cf00000<=base<=0x8d7b0000
    data=snapshot(base+31259,4670)
    assert data[:3]==bytes.fromhex('0db40e')
    print('Gate table',len(data),'bytes, test descriptor 0x8cbfda40')
    if '--run' in sys.argv:
        old=os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            try:
                os.chdir(folder)
                replay(data,True)
                replay(data[:-1]+b'x',False)
            finally:os.chdir(old)
