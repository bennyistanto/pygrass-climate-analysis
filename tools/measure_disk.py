"""Disk space a GRASS database takes on NTFS (ledger C120): clusters of files and folder indexes, plus one
file-system record per file and folder (RECORD bytes; 1,024 is the NTFS default, reading it needs admin rights).
Small files sit inside their record and use no cluster. Windows only; reads only.

Usage: python tools/measure_disk.py <database folder> [mapset ...]   (default: every folder in it)
"""
import os,sys,ctypes,time
from pathlib import Path
from ctypes import wintypes
k=ctypes.WinDLL("kernel32",use_last_error=True)
class STD(ctypes.Structure):
    _fields_=[("alloc",ctypes.c_longlong),("eof",ctypes.c_longlong),("links",wintypes.DWORD),("dp",ctypes.c_byte),("d",ctypes.c_byte)]
k.CreateFileW.restype=wintypes.HANDLE
k.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
k.GetFileInformationByHandleEx.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]
k.CloseHandle.argtypes=[wintypes.HANDLE]
def info(p):
    h=k.CreateFileW(p,0x80,7,None,3,0x02000000,None); s=STD()
    assert k.GetFileInformationByHandleEx(h,1,ctypes.byref(s),ctypes.sizeof(s)),p
    k.CloseHandle(h); return s.alloc,s.eof
RECORD = 1024
ROOT = Path(sys.argv[1])
for m in sys.argv[2:] or sorted(p.name for p in ROOT.iterdir() if p.is_dir()):
    t=time.time(); nf=nd=res=0; size=cl=dcl=0
    for r,ds,fs in os.walk(ROOT / m):
        a,_=info(r); nd+=1; dcl+=a if a%4096==0 else 0
        for f in fs:
            a,e=info(os.path.join(r,f)); nf+=1; size+=e
            if a%4096 or a==0: res+=1
            else: cl+=a
    mft=(nf+nd)*RECORD
    print(f"{m}: files {nf} dirs {nd} size {size/1e6:.1f} MB | in-record files {res} ({res/max(nf,1):.0%}) | file clusters {cl/1e6:.1f} dir clusters {dcl/1e6:.1f} MFT records {mft/1e6:.1f} total {(cl+dcl+mft)/1e6:.1f} MB = {(cl+dcl+mft)/2**20:.0f} MiB | {time.time()-t:.0f} s",flush=True)
