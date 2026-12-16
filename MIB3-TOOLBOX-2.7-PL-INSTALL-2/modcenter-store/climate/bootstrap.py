from __future__ import print_function
import hashlib,json,os,shutil,stat,sys,tempfile,zipfile
def contents(path):
    if os.path.islink(path) or os.path.getsize(path)>8*1024*1024:raise ValueError('Package size/type')
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or len(names)>40:raise ValueError('Package inventory')
        if z.getinfo('.package.json').file_size>65536:raise ValueError('Package index size')
        index=json.loads(z.read('.package.json').decode('ascii'))
        if index.get('release') not in ('hmi-climate-1.0.6',) or index.get('schema')!=1:raise ValueError('Package version')
        hashes=index['files']
        if set(names)!=set(hashes)|set(('.package.json','__main__.py')):raise ValueError('Package inventory')
        result={};total=0
        for name,h in hashes.items():
            if not name.startswith('App/') or name.count('/')!=1 or '\\' in name or name[4:].startswith('.'):raise ValueError('Package path')
            info=z.getinfo(name);total+=info.file_size
            if info.file_size>4*1024*1024 or total>8*1024*1024 or (info.external_attr>>16 and not stat.S_ISREG(info.external_attr>>16)):raise ValueError('Package entry')
            raw=z.read(name)
            if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('Package checksum')
            result[name]=raw
        return result,index['release']
def main():
    if len(sys.argv)!=4 or sys.argv[2] not in ('oneboot','permanent','remove') or os.geteuid()!=0:raise ValueError('Install arguments')
    package,mode,usb=sys.argv[1:]
    files,release=contents(package);root=tempfile.mkdtemp(prefix='moi3-climate-install-',dir='/run');os.chmod(root,0o700)
    try:
        os.mkdir(root+'/App',0o700)
        for name,raw in files.items():
            fd=os.open(root+'/'+name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'wb') as f:f.write(raw)
        sys.path.insert(0,root+'/App')
        import config,install
        if config.RELEASE!=release:raise ValueError('Payload release differs')
        install.main(mode,os.path.abspath(usb),root+'/App')
    finally:shutil.rmtree(root)
if __name__=='__main__':
    os.umask(0o077)
    try:main()
    except BaseException as error:
        try:
            if len(sys.argv)==4:
                root=os.path.abspath(sys.argv[3])
                if root.startswith('/tmp/USB/'):
                    fd=os.open(root+'/CLIMATE-PACKAGE-ERROR.json',os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
                    with os.fdopen(fd,'wb') as f:f.write((json.dumps(dict(success=False,error=str(error)[:300]))+'\n').encode('ascii'))
        except BaseException:pass
        sys.exit(1)

