"""Verified, bounded Python 2.7 loader for the USB Oil Diagnostic carrier."""
from __future__ import print_function
import os,sys,stat,json,hashlib,zipfile,tempfile,shutil
RELEASE='sport-monitor-page2-1.0'

def contents(path):
    if os.path.islink(path) or os.path.getsize(path)>24*1024*1024:raise ValueError('Package type/size')
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or len(names)>32:raise ValueError('Package inventory')
        if z.getinfo('.package.json').file_size>65536:raise ValueError('Index size')
        index=json.loads(z.read('.package.json').decode('ascii'))
        if index.get('release')!=RELEASE or index.get('schema')!=1:raise ValueError('Package version')
        hashes=index['files'];result={};total=0
        if set(names)!=set(hashes)|set(('.package.json',)):raise ValueError('Extra/missing package files')
        for name,digest in hashes.items():
            if not name.startswith('App/') or name.count('/')!=1 or '\\' in name or name[4:].startswith('.'):raise ValueError('Package path')
            info=z.getinfo(name);total+=info.file_size
            if info.file_size>8*1024*1024 or total>24*1024*1024 or not stat.S_ISREG(info.external_attr>>16):raise ValueError('Entry bounds/type')
            raw=z.read(name)
            if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Package checksum')
            result[name]=raw
        return result

def main():
    if len(sys.argv)!=4 or sys.argv[2] not in ('oneboot','permanent','remove') or os.geteuid()!=0:raise ValueError('Install arguments')
    package,mode,usb=sys.argv[1:];files=contents(package)
    root=tempfile.mkdtemp(prefix='moi3-page2-install-',dir='/run')
    try:
        os.mkdir(root+'/App',0o700)
        for name,raw in files.items():
            fd=os.open(root+'/'+name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'wb') as f:f.write(raw)
        sys.path.insert(0,root+'/App')
        import runtime
        if runtime.RELEASE!=RELEASE:raise ValueError('Runtime version')
        runtime.remove(os.path.abspath(usb)) if mode=='remove' else runtime.install(root+'/App',os.path.abspath(usb),mode)
        return 0
    finally:shutil.rmtree(root)

if __name__=='__main__':
    os.umask(0o077)
    try:code=main()
    except BaseException as error:
        code=1
        try:
            if len(sys.argv)==4 and sys.argv[2]!='permanent' and sys.argv[3].startswith('/tmp/USB/'):
                fd=os.open(sys.argv[3]+'/EXTENDED-SPORT-MONITOR-PACKAGE-ERROR.json',os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
                with os.fdopen(fd,'wb') as f:f.write((json.dumps(dict(success=False,error=str(error)[:300]))+'\n').encode('ascii'))
        except BaseException:pass
    sys.exit(code)

