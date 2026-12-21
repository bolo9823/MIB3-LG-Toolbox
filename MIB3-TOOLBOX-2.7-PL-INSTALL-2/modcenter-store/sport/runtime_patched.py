"""Independent one-boot launcher.

Owns its data directory and one marked block in the writable WLAN startup
script. The root filesystem (dm-verity) is never written. Every byte of the
startup script outside the own block is preserved, so other marked blocks
(tyre temperature) keep working and stay removable by their own installers.
"""
from __future__ import print_function
import os,sys,stat,platform,time,signal,fcntl,re,base64,errno
import safeio as b
import hmi_attach as a
BASE='/data/moi3-sport-page2'
HOOK='/lge/app_rw/wlan/wlan_startup.sh'
APP_RW='/lge/app_rw'
APP_DEVICE='/dev/mmcblk0p19'
SERVICE='/lib/systemd/system/wlanmgr.service'
SERVICE_SHA='c4d6df9a8c95d7b29e024a3a0a949b206677afe54f23a1c1117c2ee996c4c787'
SERVICE_LINK='/etc/systemd/system/multi-user.target.wants/wlanmgr.service'
WORKER='moi3-sport-page2-worker'
# Stable component identity permits in-place updates of existing Page2 installations.
RELEASE='sport-monitor-page2-1.0'
PRODUCT='Extended Sport Monitor'
VERSION='1.0.1'
BUILD='20261129-r3'
BEGIN=b'# BEGIN MOI3 sport page2 v1\n'
END=b'# END MOI3 sport page2 v1\n'
BLOCK=BEGIN+b'''(
    if [ -f /data/moi3-sport-page2/enabled ] && [ ! -L /data/moi3-sport-page2/enabled ]; then
        moi3_page2_enabled=
        IFS= read -r moi3_page2_enabled < /data/moi3-sport-page2/enabled || :
        if [ "$moi3_page2_enabled" = 1 ]; then
            /usr/bin/systemd-run --quiet --no-block --unit=moi3-sport-page2-worker --property=Type=simple /bin/sh -c 'exec /usr/bin/python2.7 -B "$1" run >/dev/null 2>&1' moi3-sport-page2 /data/moi3-sport-page2/runtime.py || :
        fi
    fi
) </dev/null >/dev/null 2>&1 &
'''+END
STOP=False
def stop(*unused):
    global STOP
    STOP=True
def boot():return b.read('/proc/sys/kernel/random/boot_id',128).decode('ascii').strip()
def private(path):
    b.no_links(path)
    if not os.path.exists(path):os.mkdir(path,0o700)
    meta=os.stat(path)
    if not stat.S_ISDIR(meta.st_mode) or meta.st_uid!=0 or stat.S_IMODE(meta.st_mode)!=0o700:raise ValueError('Private directory required: '+path)
def schedule():
    # Byte-for-byte the command of the startup block.
    return ['/usr/bin/systemd-run','--quiet','--no-block','--unit='+WORKER,'--property=Type=simple','/bin/sh','-c',
            'exec /usr/bin/python2.7 -B "$1" run >/dev/null 2>&1','moi3-sport-page2',BASE+'/runtime.py']
def split(raw):
    """Return the script without the own block and whether the block was present."""
    if not raw.startswith(b'#!') or b'\n' not in raw:raise ValueError('Startup script header required; no startup changes')
    if raw.count(BEGIN)!=raw.count(END) or raw.count(BEGIN)>1:raise ValueError('Malformed own startup block; no startup changes')
    if BEGIN not in raw:return raw,False
    start=raw.index(BEGIN);end=raw.index(END,start)+len(END)
    if raw[start:end]!=BLOCK:raise ValueError('Unknown own startup block version; no startup changes')
    return raw[:start]+raw[end:],True
def inspect():
    b.no_links(HOOK);raw=b.read(HOOK,65536);split(raw)
    return raw,b.metadata(HOOK)
def app_entry():
    entry=b.mount_entry(APP_RW)
    if os.path.realpath(entry[0])!=APP_DEVICE or entry[2]!='ext4':
        raise ValueError('Unsupported app_rw partition: source=%s fs=%s; no startup changes'%(entry[0],entry[2]))
    options=entry[3].split(',')
    if 'ro' not in options and 'rw' not in options:raise ValueError('Unknown app_rw mount state; no startup changes')
    return 'ro' in options
class AppMount(object):
    def __enter__(self):
        self.readonly=app_entry()
        if self.readonly:
            try:
                result=b.command(['/bin/mount','-o','remount,rw',APP_RW])
                if result['code'] or result['timed_out'] or app_entry():raise ValueError('app_rw remount refused; no startup changes')
            except BaseException:
                self.restore()
                raise
        return self
    def restore(self):
        if self.readonly:
            result=b.command(['/bin/mount','-o','remount,ro',APP_RW])
            if result['code'] or result['timed_out'] or not app_entry():raise ValueError('app_rw readonly state not restored')
    def __exit__(self,*unused):self.restore()
def write_hook(raw,meta,new):
    if raw==new:return False
    probe=BASE+'/startup-check.sh'
    b.atomic(probe,new)
    try:
        result=b.command(['/bin/bash','-n',probe],5)
        if result['code'] or result['timed_out']:raise ValueError('Startup script syntax rejected; no startup changes')
        with AppMount():
            if inspect()!=(raw,meta):raise ValueError('Startup script changed concurrently; no startup changes')
            b.atomic(HOOK,new,meta)
            if b.read(HOOK,65536)!=new:raise ValueError('Startup script readback mismatch')
    finally:
        if os.path.isfile(probe) and not os.path.islink(probe):os.unlink(probe)
    return True
def arm():
    raw,meta=inspect();rest,present=split(raw)
    cut=rest.index(b'\n')+1
    return write_hook(raw,meta,rest[:cut]+BLOCK+rest[cut:])
def disarm():
    raw,meta=inspect();rest,present=split(raw)
    return write_hook(raw,meta,rest)
def verify_startup():
    b.no_links(SERVICE)
    if b.digest(SERVICE)!=SERVICE_SHA:raise ValueError('Unsupported WLAN service unit; no startup changes')
    if not os.path.islink(SERVICE_LINK) or os.path.realpath(SERVICE_LINK)!=SERVICE:raise ValueError('WLAN boot service is not enabled; no startup changes')
    app_entry();inspect()
def verify(source):
    profile=b.load(source+'/profile.json')
    if platform.system()!='Linux' or platform.machine() not in ('aarch64','arm64') or os.geteuid()!=0:raise ValueError('Root MOI3 ARM64 required')
    rows=[row for row in profile if b.digest('/etc/version')==row['system_version_sha256'] and b.digest('/vw/hmi/hmi_version')==row['version_sha256']]
    if len(rows)!=1:raise ValueError('Unsupported SW/HMI pairing')
    row=rows[0]
    for path,digest in row['system_files'].items():
        b.no_links(path)
        if b.digest(path)!=digest:raise ValueError('System profile mismatch: '+path)
    b.no_links(row['jar'])
    if b.digest(row['jar'])!=row['jar_sha256']:raise ValueError('Unsupported HMI JAR')
    data=b.mount_entry('/data')
    if data[2]!='ext4' or os.path.realpath(data[0])!='/dev/mmcblk0p20' or 'rw' not in data[3].split(','):raise ValueError('Unsupported data partition')
    verify_startup()
    return {'firmware':row['firmware'],'display':row['display']}
def worker_active():
    result=b.command(['/bin/systemctl','is-active',WORKER+'.service'],4)
    if result['timed_out'] or result['code'] not in (0,3,4):raise ValueError('Cannot inspect own worker')
    return result['output'].strip() in ('active','activating','deactivating','reloading')
def stop_worker():
    if worker_active():
        result=b.command(['/bin/systemctl','stop',WORKER+'.service'],12)
        if result['code'] or result['timed_out']:raise ValueError('Cannot stop own worker')
MODES=('oneboot','permanent')
LEGACY_USB_LOGS=('SPORT-PAGE2-INSTALL.json','SPORT-PAGE2-RUNTIME.json','SPORT-PAGE2-REMOVE.json','SPORT-PAGE2-PACKAGE-ERROR.json')
USB_LOGS=('EXTENDED-SPORT-MONITOR-INSTALL.json','EXTENDED-SPORT-MONITOR-RUNTIME.json','EXTENDED-SPORT-MONITOR-REMOVE.json','EXTENDED-SPORT-MONITOR-PACKAGE-ERROR.json')
def quiet(state):
    # Permanent mode keeps no journals at all: nothing on USB, nothing in /data beyond state.
    return state.get('mode')=='permanent'
def clean_diagnostics(usb):
    # Known files of this component only; never traverses a foreign tree.
    for path in [BASE+'/runtime.json']+[usb+'/'+name for name in USB_LOGS+LEGACY_USB_LOGS]:
        b.no_links(path)
        if os.path.isfile(path):os.unlink(path)
def report(state,status,detail=None):
    if quiet(state):return
    value={'release':RELEASE,'product':PRODUCT,'version':VERSION,'build':BUILD,'status':status,'boot_id':boot(),'detail':detail}
    b.atomic(BASE+'/runtime.json',b.jbytes(value))
    usb=state.get('usb')
    if usb:
        try:b.prepare_usb(usb);b.atomic(usb+'/EXTENDED-SPORT-MONITOR-RUNTIME.json',b.jbytes(value))
        except (IOError,OSError,ValueError,RuntimeError):pass
def install(source,usb,mode='oneboot'):
    if mode not in MODES:raise ValueError('Mode')
    profile=verify(source);b.prepare_usb(usb);private(BASE)
    lock=os.open(BASE+'/install.lock',os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if os.path.isfile(BASE+'/state.json'):
            old=b.load(BASE+'/state.json')
            if old.get('active_boot')==boot() and not old.get('disabled'):raise ValueError('Extended Sport Monitor already used in this boot; fully restart first')
        index=b.load(source+'/payload.json')
        payload={}
        for name,digest in index.items():
            if not re.match(r'^[A-Za-z0-9][A-Za-z0-9_.-]+$',name):raise ValueError('Bad payload path')
            raw=b.read(source+'/'+name,8*1024*1024)
            if b.sha(raw)!=digest:raise ValueError('Payload checksum mismatch')
            payload[name]=raw
        b.atomic(BASE+'/enabled',b'0\n');stop_worker()
        if mode=='permanent':clean_diagnostics(usb)
        state={'release':RELEASE,'product':PRODUCT,'version':VERSION,'build':BUILD,'mode':mode,'install_boot':boot(),'active_boot':None,'disabled':True,'profile':profile}
        if mode=='oneboot':state['usb']=usb
        b.atomic(BASE+'/state.json',b.jbytes(state))
        for name,raw in payload.items():b.atomic(BASE+'/'+name,raw)
        b.atomic(BASE+'/payload.json',b.jbytes(index))
        changed=arm()
        state['disabled']=False;b.atomic(BASE+'/state.json',b.jbytes(state))
        b.atomic(BASE+'/enabled',b'1\n')
        # Same command as the next-boot block. This boot is the installation
        # boot, so the worker exits without touching the HMI.
        scheduled=b.command(schedule(),5)
        if scheduled['code'] or scheduled['timed_out']:
            b.atomic(BASE+'/enabled',b'0\n');state['disabled']=True;b.atomic(BASE+'/state.json',b.jbytes(state))
            raise ValueError('Worker scheduling rejected: '+scheduled['output'][:200])
        result={'success':True,'release':RELEASE,'product':PRODUCT,'version':VERSION,'build':BUILD,'mode':mode,'starts':'next_full_boot','profile':profile,'root_modified':False,
                'startup':HOOK,'startup_block_added':changed,'other_startup_bytes_preserved':True,'app_rw_mount_restored':True,
                'worker_schedule_accepted':True,'hmi_attach_confirmed':False}
        if mode=='oneboot':b.atomic(usb+'/EXTENDED-SPORT-MONITOR-INSTALL.json',b.jbytes(result))
        return result
    finally:os.close(lock)
def permitted(state,current):
    if state.get('release')!=RELEASE or state.get('disabled') or state.get('install_boot')==current:return False
    if state.get('mode','oneboot')=='permanent':return True
    if state.get('active_boot') is None:state['active_boot']=current
    return state['active_boot']==current
def system_stopping():
    try:
        result=b.command(['/bin/systemctl','is-system-running'],2)
        return not result['timed_out'] and result['output'].strip()=='stopping'
    except Exception:return False
def run():
    private(BASE)
    state=b.load(BASE+'/state.json');current=boot()
    if not permitted(state,current):
        # Expired or disabled: stop the startup block from launching the worker again.
        if state.get('install_boot')!=current:b.atomic(BASE+'/enabled',b'0\n')
        return
    permanent=state.get('mode')=='permanent'
    # OneBoot: durable claim before any attach. A later full boot cannot reactivate it.
    if not permanent:b.atomic(BASE+'/state.json',b.jbytes(state))
    lock=os.open(BASE+'/worker.lock',os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except IOError:os.close(lock);return
    who=None;directory=None;last=None;failed=False;T_START=time.time()
    try:
        index=b.load(BASE+'/payload.json')
        for name,digest in index.items():
            if not re.match(r'^[A-Za-z0-9][A-Za-z0-9_.-]+$',name):raise ValueError('Bad payload path')
            b.no_links(BASE+'/'+name)
            if b.digest(BASE+'/'+name)!=digest:raise ValueError('Installed payload checksum mismatch')
        end=b.now()+300
        while not STOP and b.now()<end:
            candidates,unused=a.discover()
            if len(candidates)==1:
                candidate=candidates[0]
                ready=b.command(['/bin/systemctl','show','vw-hmi.service','--property=ActiveState','--property=SubState'],3)
                if not ready['code'] and 'ActiveState=active' in ready['output'] and 'SubState=running' in ready['output']:
                    # Let the Sport activation agent (attaches 2 s after ready) go first.
                    time.sleep(5)
                    if a.current(candidate):who=candidate;break
            time.sleep(1)
        if who is None:raise ValueError('HMI readiness timeout; no attach')
        directory='/tmp/moi3-sport-page2-%d-%s'%(who['pid'],who['stamp'])
        if os.path.lexists(directory):raise ValueError('Already attempted for this HMI; no repeat')
        os.mkdir(directory,0o700);os.chown(directory,who['uid'],who['gid'])
        if who['label']:b.XAttrs().put(directory,{'security.SMACK64':base64.b64encode(who['label'].encode('ascii')).decode('ascii')})
        a.secure_file(b,directory+'/page2.jar',b.read(BASE+'/page2.jar'),who)
        if permanent:a.secure_file(b,directory+'/quiet',b'',who)
        report(state,'attaching')
        # The Sport activation agent attaches to the same JVM about two seconds after HMI is
        # ready. Its trigger file /tmp/.attach_pid<pid> is created exclusively; while it exists
        # nothing has been sent by us, so waiting for it and trying again is safe.
        for attempt in range(15):
            try:
                a.attach(who,directory+'/page2.jar',directory,1);break
            except OSError as error:
                if error.errno!=errno.EEXIST or attempt==14 or STOP or not a.current(who):raise
                time.sleep(1)
        if b.read(directory+'/agent.ready',32)!=b'PAGE2\n':raise ValueError('Page2 agent not accepted')
        while not STOP and a.current(who):
            if os.path.isfile(directory+'/agent.failed'):raise ValueError(b.read(directory+'/agent.failed',4096).decode('utf8','replace'))
            if os.path.isfile(directory+'/page2.status'):
                value=b.read(directory+'/page2.status',4096).decode('utf8','replace').strip()
                if value!=last:report(state,value);last=value
                if '_failed' in value:break
            time.sleep(1)
        # HMI process gone without a system shutdown: treat as a crash.
        # Bolo9823 (with the author's permission): switching the ignition off also makes the HMI disappear without systemd
        # reaching 'stopping'. Only a disappearance soon after the worker started counts as a crash (boot-loop protection).
        if not STOP and who and not a.current(who) and not system_stopping() and time.time()-T_START<240:failed=True
        if last and '_failed' in last:failed=True
    except Exception as error:
        failed=True
        try:report(state,'failed; no_retry',str(error)[:300])
        except Exception:pass
    finally:
        # OneBoot always ends here. Permanent stays enabled across normal shutdowns and is
        # disabled until reinstall after any failure or HMI crash (like Sport 1.0).
        # No reattach and no automatic HMI restart in either mode.
        if not permanent or failed:
            try:
                state['disabled']=True;b.atomic(BASE+'/state.json',b.jbytes(state))
                b.atomic(BASE+'/enabled',b'0\n')
            except Exception:pass
        if who and directory and a.current(who):
            try:a.secure_file(b,directory+'/cancel',b'stop\n',who)
            except Exception:pass
        os.close(lock)
def remove(usb=None):
    raw,meta=inspect();rest,present=split(raw)
    b.no_links(BASE);was_permanent=False
    if os.path.isdir(BASE):
        b.atomic(BASE+'/enabled',b'0\n')
        if os.path.isfile(BASE+'/state.json'):
            state=b.load(BASE+'/state.json');was_permanent=quiet(state)
            state['disabled']=True;b.atomic(BASE+'/state.json',b.jbytes(state))
    if was_permanent:usb=None   # no new reports after the clean permanent mode
    stop_worker()
    if present:
        private(BASE);write_hook(raw,meta,rest)
    result={'success':True,'release':RELEASE,'product':PRODUCT,'version':VERSION,'build':BUILD,'mode':'remove','startup':HOOK,'startup_block_removed':present,
            'other_startup_bytes_preserved':True,'root_modified':False,'reboot_required':True}
    if usb:
        try:b.prepare_usb(usb);b.atomic(usb+'/EXTENDED-SPORT-MONITOR-REMOVE.json',b.jbytes(result))
        except (IOError,OSError,ValueError,RuntimeError):pass
    return result
if __name__=='__main__':
    os.umask(0o077)
    for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,stop)
    if sys.argv[1:] == ['run']:
        # Always exit 0: a failed transient unit would block the next schedule.
        try:run()
        except Exception:pass
