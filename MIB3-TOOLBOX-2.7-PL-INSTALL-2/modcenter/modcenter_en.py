# -*- coding: utf-8 -*-
# MOI3 Mod Center 2.8 - GEM control panel for the MOI3 mods (VW MIB3 LG / MOI3). Python 2.7 on the unit.
#  * boot hook (with boot counter -> safe mode after 4 unfinished boots in a row)
#  * loads a small agent into the HMI that fixes GEM "script" buttons in memory (GEM runs them as
#    "cmd /c ..." on non-QNX systems); nothing on disk is changed for that
#  * daemon: executes requests from the GEM buttons (GPS bridge / climate on-off, logs, reboot) and
#    keeps readable status views (/data/moi3-modcenter/view)
# Modes: install USB | run (boot daemon) | remove USB
# Free software (MIT License). Not for sale.
from __future__ import print_function
import os,sys,re,time,json,stat,socket,signal,struct,shutil,imp,glob,hashlib,zipfile,tempfile,subprocess
VERSION='2.23.3'
LANG='en'   # 'en' in the English build
BASE='/data/moi3-modcenter'
AGENT_DIR=BASE+'/agent'
REQ=BASE+'/req'
VIEW=BASE+'/view'
ESD='/vw/ESD/MIB3_Toolbox.esd'
OLD_ESDS=('/vw/ESD/MOI3_Mody.esd',)
GNSS='/data/moi3-gnss'
CLIMATE='/data/moi3-hmi-climate'
SPORT='/data/moi3-sport-page2'
TYRE='/data/moi3-hmi-tyretemp'
SLDIR=BASE+'/smartlink'
STORE=BASE+'/pkgs'
# Mod packages kept on the unit; installed/removed with each mod's OWN unchanged installer.
BOOT_PKGS={
 'tyre_install':   ('tyre/TyreTemp.pkg','6e4175c32fe0526d3db067ef60fe0cfe55e2a2fe77b081c02a496cd1b82eecba','permanent','tyre/bootstrap.py'),
 'tyre_remove':    ('tyre/TyreTemp.pkg','6e4175c32fe0526d3db067ef60fe0cfe55e2a2fe77b081c02a496cd1b82eecba','remove','tyre/bootstrap.py'),
 'climate_install':('climate/Climate.pkg','c7fffe7d7119db466abd2c0530379e42a98a0fdc66408014169c9efb737af23a','permanent','climate/bootstrap.py'),
 'climate_remove': ('climate/remove.pkg', '66c68caa61c41579b89f36d7f4052e96a3d27c4e221e23e6d48be793be96f962','remove','climate/bootstrap.py'),
 'sport_install':  ('sport/ExtendedSportMonitor.pkg','6236068e62f376c9c1603a0047e514acd5451f2802c39eb56db3dfdf890a7d18','permanent','sport/bootstrap.py'),
 'sport_remove':   ('sport/ExtendedSportMonitor.pkg','6236068e62f376c9c1603a0047e514acd5451f2802c39eb56db3dfdf890a7d18','remove','sport/bootstrap.py')}
SL_PKGS={'install':('install.pkg','c66559523ced609abe1c3865348004274042e75c1dd764b5dd5e4732603325d6'),
         'full':('full.pkg','1a4b8f0eeabd2d2aa6fb3275af3dafc3493e652d9390ea73d2aff64ff81ac75f'),
         'remove':('remove.pkg','b2109a054d7c24e77997e6162888162393d013ed46844952d23e2e48b34bc040')}
DURATION=0
COLORS={'color_purple': '8C3CFF custom', 'color_magenta': 'C83CFF custom', 'color_pink': 'FF082A', 'color_red': 'FF0003', 'color_orange': 'FF5804', 'color_yellow': 'FFC600', 'color_lime': '95FF03', 'color_green': '13FF31', 'color_sky': '20FFC8', 'color_lavender': '1A47FF', 'color_white': 'FFFFFF custom', 'color_factory': 'factory'}
HERE=os.path.dirname(os.path.abspath(__file__))
br=imp.load_source('moi3_modcenter_lib',os.path.join(HERE,'bridge.py'))
BEGIN=b'# BEGIN MOI3-MODCENTER\n'
END=b'# END MOI3-MODCENTER\n'
BLOCK=BEGIN+b'''if [ -f /data/moi3-modcenter/modcenter.py ] && [ ! -L /data/moi3-modcenter ]; then
    moi3_n=0
    if [ -f /data/moi3-modcenter/bootcount ]; then read -r moi3_n < /data/moi3-modcenter/bootcount || moi3_n=0; fi
    case "$moi3_n" in ''|*[!0-9]*) moi3_n=0;; esac
    moi3_n=$((moi3_n+1))
    echo "$moi3_n" > /data/moi3-modcenter/bootcount 2>/dev/null || :
    if [ "$moi3_n" -ge 4 ] && [ ! -f /data/moi3-modcenter/safemode ]; then
        echo "boot $moi3_n" > /data/moi3-modcenter/safemode 2>/dev/null || :
        if [ -f /data/moi3-hmi-climate/enabled ]; then echo 0 > /data/moi3-hmi-climate/enabled 2>/dev/null || :; fi
        if [ -f /data/moi3-sport-page2/enabled ]; then echo 0 > /data/moi3-sport-page2/enabled 2>/dev/null || :; fi
        if [ -f /data/moi3-hmi-tyretemp/enabled ]; then echo 0 > /data/moi3-hmi-tyretemp/enabled 2>/dev/null || :; fi
        rm -f /data/moi3-gnss/enabled 2>/dev/null || :
    fi
    /usr/bin/systemd-run --quiet --no-block --unit=moi3-modcenter --property=Type=simple /usr/bin/python2.7 -B /data/moi3-modcenter/modcenter.py run >/dev/null 2>&1 || :
fi
'''+END
# Blocks written by earlier Mod Center versions (replaced on update, removed on uninstall).
_TY=b'''        if [ -f /data/moi3-hmi-tyretemp/enabled ]; then echo 0 > /data/moi3-hmi-tyretemp/enabled 2>/dev/null || :; fi\n''';_SP=b'''        if [ -f /data/moi3-sport-page2/enabled ]; then echo 0 > /data/moi3-sport-page2/enabled 2>/dev/null || :; fi\n'''
OLD_BLOCKS=[BLOCK.replace(_TY,b''),BLOCK.replace(_TY,b'').replace(_SP,b'')]   # 1.1-2.0.x, 1.0
HOOKS=[c[0] for c in br.CANDIDATES]
SCRIPTS=('offroad_on.sh','offroad_off.sh','info_offroad.sh','fast_check.sh','fast_install.sh','fast_on.sh','fast_off.sh','fast_restore.sh','aa_region.sh','aa_read.sh','info_aa.sh','color_purple.sh','color_magenta.sh','color_pink.sh','color_red.sh','color_orange.sh','color_yellow.sh','color_lime.sh','color_green.sh','color_sky.sh','color_lavender.sh','color_white.sh','color_factory.sh','color_info.sh','info_color.sh','status.sh','gps.sh','gps_live.sh','gps_on.sh','gps_off.sh','climate_on.sh','climate_off.sh','sport_on.sh','sport_off.sh','smartlink_on.sh','smartlink_full.sh','smartlink_off.sh','climate_update.sh','climate_remove.sh','menu_hmi_on.sh','menu_hmi_off.sh','smartlink_update.sh','gps_install.sh','gps_remove.sh','gps_test_nospeed.sh','gps_test_off.sh','tyre_on.sh','tyre_off.sh','info_tyre.sh','info_gps.sh','info_climate.sh','info_sport.sh','info_smartlink.sh','logs.sh','screenshot.sh','carscan.sh','carscan_save.sh','welcome_diag.sh','welcome_play.sh','safe_off.sh','reboot.sh','do_reboot.sh')

def log(msg):
    try:
        p=BASE+'/modcenter.log'
        if os.path.isfile(p) and os.path.getsize(p)>256*1024:os.rename(p,p+'.1')
        with open(p,'a') as f:f.write('%s %s\n'%(time.strftime('%Y-%m-%d %H:%M:%S'),msg))
    except Exception:pass
def strip_block(raw):
    if raw.count(BEGIN)==0 and raw.count(END)==0:return raw
    for known in [BLOCK]+OLD_BLOCKS:
        if raw.count(known)==1 and raw.count(BEGIN)==1 and raw.count(END)==1:return raw.replace(known,b'')
    # Block from any other Mod Center version: remove every complete BEGIN..END pair whose body is ours.
    if raw.count(BEGIN)!=raw.count(END) or raw.count(BEGIN)>3:
        raise ValueError('foreign/duplicated MOI3-MODCENTER block - not touching')
    out=raw
    while BEGIN in out:
        a=out.index(BEGIN);b=out.find(END,a)
        if b<0 or out.find(BEGIN,a+1,b)>=0:
            raise ValueError('foreign/duplicated MOI3-MODCENTER block - not touching')
        body=out[a:b]
        if b'/data/moi3-modcenter/modcenter.py' not in body or len(body)>4000:
            raise ValueError('foreign/duplicated MOI3-MODCENTER block - not touching')
        out=out[:a]+out[b+len(END):]
    return out
def with_block(raw):
    base=strip_block(raw)
    if base.startswith(b'#!'):
        i=base.index(b'\n')+1;return base[:i]+BLOCK+base[i:]
    return BLOCK+base
# ---------------------------------------------------------------- HMI discovery / attach (same method as the climate mod)
def proc_stamp(pid):
    raw=br.rd('/proc/%d/stat'%pid,8192).decode('ascii','replace')
    return raw[raw.rfind(')')+2:].split()[19]
def find_hmi():
    for name in os.listdir('/proc'):
        if not name.isdigit():continue
        pid=int(name)
        try:
            cmd=br.rd('/proc/%d/cmdline'%pid,65536)
            if b'de.vw.mib.MIBMain' not in cmd.split(b'\0'):continue
            if os.path.basename(os.readlink('/proc/%d/exe'%pid))!='java':continue
            st=br.txt('/proc/%d/status'%pid,65536)
            caught=re.search(r'^SigCgt:\s+([0-9a-fA-F]+)',st,re.M)
            if not caught or not int(caught.group(1),16)&(1<<(signal.SIGQUIT-1)):continue
            uid=int(re.search(r'^Uid:\s+\d+\s+(\d+)',st,re.M).group(1));gid=int(re.search(r'^Gid:\s+\d+\s+(\d+)',st,re.M).group(1))
            try:label=br.rd('/proc/%d/attr/current'%pid,256).strip().decode('ascii')
            except Exception:label=None
            if label and not re.match(r'^[A-Za-z0-9_.:-]{1,128}$',label):label=None
            return dict(pid=pid,stamp=proc_stamp(pid),uid=uid,gid=gid,label=label)
        except Exception:continue
    return None
def alive(who):
    try:return proc_stamp(who['pid'])==who['stamp']
    except Exception:return False
def own(path,who,mode):
    os.chown(path,who['uid'],who['gid']);os.chmod(path,mode)
    if who['label']:br.setx(path,{b'security.SMACK64':who['label'].encode('ascii')})
def attach(who,jar,directory,seconds):
    pid=who['pid'];trigger='/tmp/.attach_pid%d'%pid;sockpath='/tmp/.java_pid%d'%pid;owned=None
    def ready():
        try:
            s=os.lstat(sockpath);return stat.S_ISSOCK(s.st_mode) and s.st_uid==who['uid']
        except OSError:return False
    try:
        if not ready():
            fd=os.open(trigger,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            try:os.fchown(fd,who['uid'],who['gid']);owned=os.fstat(fd).st_ino
            finally:os.close(fd)
            if who['label']:br.setx(trigger,{b'security.SMACK64':who['label'].encode('ascii')})
            if not alive(who):raise ValueError('HMI changed before signal')
            os.kill(pid,signal.SIGQUIT)
            until=time.time()+6
            while time.time()<until and alive(who) and not ready():time.sleep(.05)
        if not alive(who) or not ready():raise ValueError('HotSpot attach socket unavailable')
        s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.settimeout(8)
        euid,egid=os.geteuid(),os.getegid()
        try:
            os.setegid(who['gid']);os.seteuid(who['uid'])
            s.connect(sockpath)
            peer=struct.unpack('3i',s.getsockopt(socket.SOL_SOCKET,17,12))
            if peer[0]!=pid or peer[1]!=who['uid']:raise ValueError('attach peer differs')
            s.sendall(('1\0load\0instrument\0false\0'+jar+'='+jar+'|'+directory+'|'+str(seconds)+'|gemfix\0').encode('ascii'));raw=b''
            while len(raw)<8192:
                part=s.recv(4096)
                if not part:break
                raw+=part
        finally:os.seteuid(euid);os.setegid(egid);s.close()
        lines=raw.decode('ascii','replace').splitlines()
        if len(lines)<2 or lines[0]!='0' or lines[1] not in ('0','return code: 0'):raise ValueError('agent attach reply %r'%lines[:4])
        return lines
    finally:
        if owned is not None:
            try:
                st=os.lstat(trigger)
                if st.st_ino==owned and stat.S_ISREG(st.st_mode):os.unlink(trigger)
            except OSError:pass
# ---------------------------------------------------------------- boot worker (runs once)
# ---------------------------------------------------------------- readable views for the GEM scripts
def label(path,lab):
    try:br.setx(path,{b'security.SMACK64':lab})
    except Exception as e:pass
def put_view(name,text):
    tmp=VIEW+'/.'+name+'.tmp'
    with open(tmp,'w') as f:f.write(text if text.endswith('\n') else text+'\n')
    os.chmod(tmp,0o644);label(tmp,b'_');os.rename(tmp,VIEW+'/'+name)
def rdtxt(p,limit=65536):
    try:
        if not os.path.isfile(p):return ''
        with open(p,'rb') as f:return f.read(limit).decode('utf-8','replace')
    except Exception:return ''
def jload(p):
    try:return json.loads(rdtxt(p))
    except Exception:return None
def yn(b):return 'YES' if b else 'NO'
def unit_active(unit):
    c,o=br.run(['/bin/systemctl','is-active',unit],5)
    return (o if isinstance(o,str) else o.decode('ascii','replace')).strip()=='active'
SYS={'GP':'GPS','GL':'GLO','GA':'GAL','GB':'BDS','BD':'BDS','GN':'GNS','GQ':'QZS'}
def gps_live():
    lv=jload('/run/moi3-gnss/live.json')
    if lv and time.time()-lv.get('t',0)>15:lv=dict(stale=True)
    return lv
def fixname(lv):
    if not lv.get('valid'):return 'no fix'
    return {3:'3D',2:'2D'}.get(lv.get('mode'),'fix')
def fmt_acc(lv):
    h=lv.get('hacc')
    if h is not None:return '+-%.1f m'%h
    if lv.get('hdop') is not None:return 'HDOP %.1f'%lv['hdop']
    return '-'
def gps_line(lv):
    t=time.strftime('%H:%M:%S')
    if not os.path.isfile(GNSS+'/bridge.py'):return t+'  GPS bridge is not installed'
    if not lv:return t+'  no data from the GPS bridge (switched off?)'
    if lv.get('stale'):return t+'  GPS bridge is not responding'
    if not lv.get('receiver'):return t+'  u-blox receiver not connected'
    sats=lv.get('sats') or []
    strong=len([s for s in sats if (s.get('snr') or 0)>0])
    sp=lv.get('speed_kmh')
    return '%s  %-9s uses %d sats, sees %d (with signal %d)  %s  %s'%(t,fixname(lv),lv.get('used') or 0,len(sats),strong,fmt_acc(lv),'' if sp is None else '%d km/h'%sp)
def gps_view(lv):
    out=['GPS on USB - what the receiver sees   (%s)'%time.strftime('%H:%M:%S')]
    if not os.path.isfile(GNSS+'/bridge.py'):return '\n'.join(out+['GPS bridge is not installed.'])
    if not os.path.isfile(GNSS+'/enabled'):out.append('GPS bridge is OFF (GPS on USB button: ON).')
    if not lv:return '\n'.join(out+['No data - the bridge is not running or is still starting.'])
    if lv.get('stale'):return '\n'.join(out+['GPS bridge is not responding (data older than 15 s).'])
    if not lv.get('receiver'):return '\n'.join(out+['u-blox receiver not connected (check USB / hub).'])
    out.append('Fix: %s   satellites in solution: %d   accuracy: %s'%(fixname(lv),lv.get('used') or 0,fmt_acc(lv)))
    if lv.get('lat') is not None and lv.get('lon') is not None:
        out.append('Position: %.5f %s  %.5f %s   alt. %s m'%(abs(lv['lat']),'N' if lv['lat']>=0 else 'S',abs(lv['lon']),'E' if lv['lon']>=0 else 'W','-' if lv.get('alt') is None else '%.0f'%lv['alt']))
    out.append('Speed: %s   course: %s   HDOP: %s'%('-' if lv.get('speed_kmh') is None else '%d km/h'%lv['speed_kmh'],'-' if lv.get('course') is None else '%.0f'%lv['course'],'-' if lv.get('hdop') is None else '%.1f'%lv['hdop']))
    out.append('To navigation: %s (%s positions sent)%s'%(yn(lv.get('sending')),lv.get('sent',0),'' if lv.get('locked') else ' - waiting for a reliable fix'))
    if lv.get('tune'):out.append('TEST SETTINGS: %s'%json.dumps(lv.get('tune')))
    sats=sorted(lv.get('sats') or [],key=lambda s:-(s.get('snr') or 0))
    out.append('')
    out.append('SYS  PRN  ELEW  AZYM  SYGNAL')
    for s in sats[:24]:
        snr=s.get('snr')
        bar='#'*int((snr or 0)/4)
        out.append('%-4s %3d  %4s  %4s  %s %-12s %s'%(SYS.get(s.get('sys'),s.get('sys')),s.get('prn',0),'-' if s.get('el') is None else '%d'%s['el'],'-' if s.get('az') is None else '%03d'%s['az'],
                   ' --' if snr is None else '%2ddB'%snr,bar,'<- used' if s.get('used') else ''))
    if not sats:out.append('(the receiver does not see any satellite yet)')
    return '\n'.join(out)
def gemfix_state():
    t=rdtxt(AGENT_DIR+'/gemfix.log')
    if 'PATCHED' in t or 'REDEFINED' in t:return 'OK'
    if 'differs' in t:return 'different GEM.jar - script buttons do not work'
    if 'transformer installed' in t:return 'ready (active once GEM is opened)'
    return 'not loaded'
def smartlink_procs():
    cp=aa=False
    for n in os.listdir('/proc'):
        if not n.isdigit():continue
        try:
            with open('/proc/%s/cmdline'%n,'rb') as f:c=f.read(4096).replace(b'\0',b' ')
        except Exception:continue
        if b'/data/smartlink/' not in c and b'/run/smartlink/' not in c:continue
        if b'androidauto' in c or b'AndroidAuto' in c:aa=True
        else:cp=True
    return cp,aa
TB={'climate':'3.8','sport':'1.0.1','tyre':'1.0.6','smartlink':'1.0.2','gps':'1.2.1'}   # versions shipped in this Toolbox
def vtuple(v):
    try:return tuple(int(x) for x in re.findall(r'\d+',v))
    except Exception:return ()
def tb_note(kind,v):
    have,ship=vtuple(v),vtuple(TB[kind])
    if not have or not ship:return v
    if have<ship:return '%s - DOSTEPNA AKTUALIZACJA do %s (przycisk AKTUALIZUJ)'%(v,TB[kind]) if kind in ('climate','smartlink') else '%s - UPDATE AVAILABLE to %s (REMOVE, then INSTALL)'%(v,TB[kind]) if kind!='gps' else '%s - UPDATE AVAILABLE to %s (Install_and_tests > INSTALL)'%(v,TB[kind])
    if have>ship:return '%s (newer than in the Toolbox: %s)'%(v,TB[kind])
    return v+' (up to date)'
def sport_version():
    m=re.search(r"^VERSION='([^']+)'",rdtxt(SPORT+'/runtime.py',65536),re.M)
    if m:return tb_note('sport',m.group(1))
    return '? (cannot be read)'
def tyre_version():
    rel=(jload(TYRE+'/state.json') or {}).get('release','')
    m=re.match(r'^hmi-tyretemp-(.+)$',rel or '')
    return tb_note('tyre',m.group(1)) if m else '? (cannot be read)'
SL_FP={'846a57c4a4c2a956163f8e70fed21c917e6dd396c215dc095eea6602d05394fd':('1.0.2','LITE'),
       '0d5de1ac197ca131432b980370df0324f83bca4245fb3201204cc16cf2ae19d2':('1.0.2','full'),
       '5ba4aba87bc3dce88e26276d7ca53b0e88f77d0151fc98b0ca80c27a30cf5872':('1.0.1','LITE')}
def smartlink_version():
    try:
        with open('/data/smartlink/carplay/carplay_settings.py','rb') as f:h=hashlib.sha256(f.read()).hexdigest()
    except Exception:return '?'
    v=SL_FP.get(h)
    return '%s %s'%(tb_note('smartlink',v[0]),v[1]) if v else 'unknown (not 1.0.1/1.0.2)'
CLIMATE_JARS={'f663826accfe910e2fe5f8aba5be7aa90446161fb16492232d250852eaa0daa7':'3.8','22060480cb7a5cbafd69244bd38633373297f0c1d657fc1dd3519384668ff33f':'3.7','58636866715e7bbcebc5b125b8b43df0256b14059d16faa090719abd0f0f00c7':'3.6',
 '99eb2ee644f7015effaacb7c1f3185d7fccfd2c4bc98fa104b80a6a4de789a27':'3.5','1efcedadee672a215e067a7de32e65c1d08143ead856b0be49c7565f61e4137d':'3.4',
 '8b5c384fbbd84954e5d094a778e0cc338f8ada341145fc6b9c9c8659d47bea8f':'3.3','1676b6da8c7162f87875dd381268ff2e6e003dbe5035c4baf0c6cb23d5231ff5':'3.2',
 'f123985bab231c29d8ca0b6d5baae5ea8b4fd2c0629e576491d8996a09b0d621':'3.1','22fb139e74c944900dd6545ad6bfe43ca2df7990e15a24c85236a11a231f88fc':'3.0',
 '929dbe89e2b2cde58e09bed29e082cad4e0e921a76b13481cb2763112c972c67':'1.0'}
def climate_version():
    try:
        with open(CLIMATE+'/app/climate.jar','rb') as f:h=hashlib.sha256(f.read()).hexdigest()
    except Exception:return '?'
    v=CLIMATE_JARS.get(h)
    return tb_note('climate',v) if v else 'unknown (not a Toolbox version; the Toolbox has %s)'%TB['climate']
CNAMES={'color_purple':'purple','color_magenta':'magenta','color_pink':'pink (VW)','color_red':'red (VW)','color_orange':'orange (VW)',
        'color_yellow':'yellow (VW)','color_lime':'lime (VW)','color_green':'green (VW)','color_sky':'sky blue (VW)','color_lavender':'lavender (VW)','color_white':'white'}
def status_view():
    out=['MIB3 Toolbox - installed version: %s'%VERSION,'As of: %s'%time.strftime('%Y-%m-%d %H:%M:%S')]
    safe=os.path.isfile(BASE+'/safemode')
    out.append('Safe mode: %s'%('YES - mods disabled after several failed starts' if safe else 'NO'))
    out.append('GEM fix: %s'%gemfix_state())
    out.append('')
    out.append('--- GPS on USB')
    if os.path.isfile(GNSS+'/bridge.py'):
        ver=re.search(r"VERSION='([^']+)'",rdtxt(GNSS+'/bridge.py',4096));lv=gps_live()
        out.append('Bridge %s   enabled: %s   running: %s'%(tb_note('gps',ver.group(1)) if ver else '?',yn(os.path.isfile(GNSS+'/enabled')),yn(unit_active('moi3-gnss-bridge'))))
        out.append(gps_line(lv)[10:])
    else:out.append('not installed (GPS_on_USB -> INSTALL)')
    out.append('')
    out.append("--- Climate (dual zone, seats, pop-ups; based on James111223's mod)")
    if os.path.isfile(CLIMATE+'/app/climate.jar'):
        en=rdtxt(CLIMATE+'/enabled',8).strip()=='1'
        st=jload('/run/moi3-hmi-climate/status.json') or {}
        out.append('Version: %s'%climate_version())
        out.append('Enabled: %s   state: %s'%(yn(en),st.get('status','-')))
    else:out.append('not installed (Climate -> INSTALL)')
    out.append('')
    out.append('--- Extended Sport Monitor (autor strony: James111223; wczytuje Toolbox)')
    if os.path.isfile(sport_jar()):
        out.append('Strona: 1.0.1   Wlaczony: %s   stan: %s'%(yn(sport_flag()),(rdtxt(SPORT_RUN+'/page2.status').strip() or '-')))
    else:out.append('page2.jar is missing in the Toolbox (install the Toolbox again)')
    out.append('')
    out.append('--- Tyre temperature (TPMS, author James111223)')
    if os.path.isfile(nm_jar('tyre')):
        out.append('Wersja: %s   Wlaczony: %s'%(TB['tyre'],yn(nm_flag('tyre'))))
    else:out.append('tyretemp.jar is missing in the Toolbox (install the Toolbox again)')
    out.append('')
    out.append('--- Menu Toolbox w HMI (Ustawienia systemu): %s'%('OFF' if os.path.isfile(BASE+'/menu_disabled') else 'ON (starts by itself ~40 s after the HMI)'))
    out.append('--- CarPlay / Android Auto (SmartLink, author James111223)')
    if os.path.isdir('/data/smartlink'):
        cp,aa=smartlink_procs()
        out.append('Installed: YES, version %s'%smartlink_version())
        out.append('CarPlay (multitouch, contacts): %s'%('running' if cp else 'not running / waiting for a phone'))
        out.append('Android Auto (full screen):     %s'%('running' if aa else 'not running / waiting for a phone'))
        out.append('Settings: App-Connect menu in the radio.')
    elif os.path.isfile(SLDIR+'/install.pkg'):out.append('not installed (CarPlay_AA -> INSTALL LITE or FULL, USB stick needed)')
    else:out.append('not installed')
    out.append('')
    out.append('--- Offroad tab (prototype)')
    out.append(offroad_state())
    out.append('')
    out.append('--- Screen colour')
    cc=rdtxt(BASE+'/color.txt').strip()
    out.append('Saved: %s'%(([CNAMES.get(k,k) for k,v in COLORS.items() if v==cc] or [cc])[0] if cc else 'factory blue'))
    out.append('')
    out.append('--- Wireless Android Auto (region)')
    out.append('Activated: %s'%(time.strftime('%Y-%m-%d %H:%M',time.localtime(os.path.getmtime(BASE+'/aa_region_after.txt'))) if os.path.isfile(BASE+'/aa_region_after.txt') else 'NO (from the Toolbox)'))
    last=rdtxt(VIEW+'/last.txt').strip()
    if last:out+=['','--- Last command',last]
    return '\n'.join(out)
# ---------------------------------------------------------------- requests from the GEM buttons
def start_bridge():
    if unit_active('moi3-gnss-bridge'):return 'already running'
    c,o=br.run(['/usr/bin/systemd-run','--quiet','--no-block','--unit=moi3-gnss-bridge','--property=Type=simple','/usr/bin/python2.7','-B',GNSS+'/bridge.py','run'],10)
    return 'uruchomiony' if c==0 else 'start failed: %s'%o
def usb_target():
    for l in rdtxt('/proc/mounts').splitlines():
        p=l.split()
        if len(p)>3 and p[2] in ('vfat','exfat','texfat','ntfs','fuseblk','msdos') and (p[1].startswith('/tmp/USB/') or p[1].startswith('/media/') or p[1].startswith('/run/media/')) and 'rw' in p[3].split(','):
            return p[1]
    return None
def collect_logs():
    usb=usb_target()
    if not usb:return 'No USB stick found (FAT32/exFAT). Insert a stick and try again.'
    out=os.path.join(usb,'MOI3-LOGS-'+time.strftime('%Y%m%d-%H%M%S'));os.mkdir(out)
    n=0
    files=[BASE+'/reboot.log',GNSS+'/bridge.log',GNSS+'/bridge.log.1',GNSS+'/status.json',GNSS+'/aid.json','/run/moi3-gnss/live.json',
           '/run/moi3-hmi-climate/status.json',CLIMATE+'/state.json',CLIMATE+'/enabled',
           BASE+'/modcenter.log',BASE+'/modcenter.log.1',AGENT_DIR+'/gemfix.log',AGENT_DIR+'/color.log',AGENT_DIR+'/offroad.log',AGENT_DIR+'/carscan_summary.txt',AGENT_DIR+'/carscan.log',BASE+'/aa_region_before.txt',BASE+'/aa_region_after.txt',BASE+'/bootcount',BASE+'/safemode']
    files+=[BASE+'/lang_active',AGENT_DIR+'/language.txt',SPORT+'/runtime.json',SPORT+'/state.json',SPORT+'/enabled']+glob.glob(SPORT+'/*.log')
    files+=glob.glob('/tmp/moi3-sport-page2-*/*')+[x for x in glob.glob(SPORT_RUN+'/*') if not x.endswith('.jar')]+[x for x in glob.glob(nm_run('tyre')+'/*') if not x.endswith('.jar')]+['/lge/app_rw/wlan/wlan_startup.sh']
    files+=[TYRE+'/state.json',TYRE+'/enabled','/run/moi3-hmi-tyretemp/status.json']+glob.glob(TYRE+'/*.log')
    files+=glob.glob('/data/smartlink/*/*.json')+glob.glob('/run/smartlink/*/*.json')+glob.glob('/run/smartlink/*/*.log')+glob.glob('/data/smartlink/*/*.log')
    files+=glob.glob(CLIMATE+'/*.log')
    files+=[AGENT_DIR+'/menu.log',AGENT_DIR+'/ui_state.txt',AGENT_DIR+'/explore.txt',BASE+'/fast_check.txt',FASTDIR+'/boot.log',FASTDIR+'/early.ok',FASTDIR+'/tries']
    for f in files:
        try:
            if os.path.isfile(f) and not os.path.islink(f) and os.path.getsize(f)<4*1024*1024:
                shutil.copyfile(f,os.path.join(out,f.strip('/').replace('/','_')));n+=1
        except Exception as e:log('log copy %s: %r'%(f,e))
    for name,text in (('status.txt',status_view()),('gps.txt',gps_view(gps_live()))):
        with open(os.path.join(out,name),'w') as fh:fh.write(text+'\n')
    c,o=br.run(['/bin/sh','-c','journalctl -b --no-pager -n 20000 -o short-monotonic 2>&1 | grep -iE "MOI3|CLIMATE|SMARTLINK|GNSS|page2|sport|reboot|shutdown|Exception" | tail -n 2000'],25)
    with open(os.path.join(out,'journal.txt'),'w') as fh:fh.write(o if isinstance(o,str) else o.decode('utf-8','replace'))
    c,o=br.run(['/bin/sh','-c','echo "== disp_sysinfo.sh"; cat /lge/app_ro/bin/disp_sysinfo.sh 2>&1 | head -n 150; echo; echo "== partycje / pamiec"; cat /proc/mtd 2>&1; head -n 30 /proc/partitions 2>&1; ls -l /dev/i2c* /dev/mtd* /dev/eeprom* 2>&1 | head -n 20; ls /sys/bus/i2c/devices 2>&1 | head -n 10; ls /sys/bus/nvmem/devices 2>&1 | head -n 10; echo; echo "== kto wypisuje part number (tylko /lge/app_ro/bin)"; grep -l "part number" /lge/app_ro/bin/* 2>/dev/null | head -n 20'],25)
    with open(os.path.join(out,'numer_czesci.txt'),'w') as fh:fh.write(o if isinstance(o,str) else o.decode('utf-8','replace'))
    c,o=br.run(['/bin/sh','-c','echo "== uptime / load"; cat /proc/uptime /proc/loadavg; echo; echo "== free"; (free -m 2>&1 || head -n 8 /proc/meminfo); echo; echo "== top (2 probki co 3 s - druga jest wazna)"; (top -b -n 2 2>&1 | head -n 60); echo; echo "== ps (pid ppid vsz rss pcpu)"; (ps -o pid,ppid,vsz,rss,pcpu,args 2>&1 | head -n 80)'],30)
    with open(os.path.join(out,'zasoby.txt'),'w') as fh:fh.write(o if isinstance(o,str) else o.decode('utf-8','replace'))
    c,o=br.run(['/bin/sh','-c','echo "== mount /vw"; grep -E " /vw | / " /proc/mounts 2>&1; echo; echo "== ls /vw/hmi"; ls -laZ /vw/hmi 2>&1 || ls -la /vw/hmi 2>&1; echo; echo "== sha256 + wersja"; sha256sum /vw/hmi/runHMI.sh /vw/hmi/hmiroot.sh /vw/hmiroot.sh 2>&1; ls -la /vw/hmiplus 2>&1 | head -n 5; ls /vw/hmi/jar 2>&1; echo; echo "== /vw/hmi/runHMI.sh (tylko odczyt)"; cat /vw/hmi/runHMI.sh 2>&1; echo; echo "== systemd vw-hmi.service"; cat /lib/systemd/system/vw-hmi.service 2>&1; echo; echo "== java"; ls -la /usr/lib/jvm /usr/java 2>&1 | head -n 10'],25)
    with open(os.path.join(out,'start_hmi.txt'),'w') as fh:fh.write(o if isinstance(o,str) else o.decode('utf-8','replace'))
    os.system('sync')
    return 'Saved %d files to %s'%(n+6,out)
SHOT={'busy':False}
def shot_run():
    """screenshot of the radio screen: the HMI's own screenshot service (DSIDisplayManagement) is asked by the colour agent; the PNG is then looked for and copied to the USB stick"""
    try:
        usb=usb_target()
        t0=time.time();br.wfile(BASE+'/shot.mark','x')
        time.sleep(0.2);os.utime(BASE+'/shot.mark',(t0,t0))
        name='MOI3_'+time.strftime('%Y%m%d-%H%M%S')+'.png'
        rep_=color_request('shot '+name,15)
        log('screenshot request %s -> %r'%(name,rep_))
        time.sleep(4)
        c,o=br.run(['/bin/sh','-c','find /media /mnt /data /tmp /run /var/tmp /home -xdev -type f \\( -iname "*.png" -o -iname "*screenshot*" \\) -newer %s 2>/dev/null | head -n 20'%(BASE+'/shot.mark')],25)
        o=o if isinstance(o,str) else o.decode('utf-8','replace')
        found=[x.strip() for x in o.splitlines() if x.strip() and not x.startswith(BASE)]
        log('screenshot found %r'%found)
        got=0
        if usb:
            out=os.path.join(usb,'MOI3-SCREENSHOTS')
            if not os.path.isdir(out):os.mkdir(out)
            for f in found:
                if f.startswith(usb):    # the radio itself saved it on the stick (root) -> tidy it into the folder
                    try:
                        if os.path.dirname(f)!=out:shutil.move(f,os.path.join(out,os.path.basename(f)))
                        got+=1
                    except Exception as e:log('screenshot move %s: %r'%(f,e))
                    continue
                try:shutil.copyfile(f,os.path.join(out,os.path.basename(f)));got+=1
                except Exception as e:log('screenshot copy %s: %r'%(f,e))
            os.system('sync')
        if got:m='Screenshot saved (%d file) - USB stick: MOI3-SCREENSHOTS'%got
        elif not usb:m='Screenshot: no USB stick (FAT32/exFAT)'
        else:m='Screenshot: the radio did not save a file - send the logs'
        UI_MSG['t']=time.time();UI_MSG['m']=m
        log('screenshot result: '+m+' | '+str(rep_).replace('\n',' ')[:120])
    except Exception as e:log('screenshot: %r'%e)
    SHOT['busy']=False
def screenshot_start(delay=15):
    if SHOT['busy']:return 'A screenshot is already in progress.'
    if not usb_target():return 'No USB stick found (FAT32/exFAT). Insert a stick and try again.'
    SHOT['busy']=True
    import threading
    t=threading.Timer(delay,shot_run);t.daemon=True;t.start()
    return 'Screenshot in %d s. Go now to the screen you want to capture (leave the engineering menu). Result: USB stick, folder MOI3-SCREENSHOTS (.png file).'%delay
def reboot_later(sec=5):
    """Restart through a separate systemd unit (survives the shutdown of this daemon); logged to reboot.log."""
    os.system('sync')
    c,o=br.run(['/usr/bin/systemd-run','--quiet','--no-block','--unit=moi3-reboot-%d'%int(time.time()),'--property=Type=simple','/bin/sh',BASE+'/do_reboot.sh',str(sec)],10)
    log('reboot helper started rc=%s %s'%(c,(o or '').strip()[:200]))
def usb_install_root():
    """SmartLink's installer accepts only the real USB mount /tmp/USB/PORT1|2/PART1 (as in its USB package)."""
    for l in rdtxt('/proc/mounts').splitlines():
        p=l.split()
        if len(p)>3 and re.match(r'^/tmp/USB/PORT[12]/PART1$',p[1]) and re.match(r'^/dev/(?:block/)?sd[a-z]+[0-9]*$',p[0]) and 'rw' in p[3].split(','):return p[1]
    return None
def smartlink_run(kind,usb=None):
    """Runs SmartLink's OWN unchanged installer/remover (engine.py / remove.py) from the stored, checksum-verified
    package - the same programs its USB packages run, with all their checks. Returns (ok, message)."""
    name,want=SL_PKGS[kind];pkg=SLDIR+'/'+name
    if not os.path.isfile(pkg):return False,'The stored SmartLink package (%s) is missing - install the Toolbox again.'%name
    with open(pkg,'rb') as f:raw=f.read()
    if hashlib.sha256(raw).hexdigest()!=want:return False,'The stored SmartLink package is damaged.'
    out=SLDIR+'/result'
    if os.path.isdir(out):shutil.rmtree(out)
    os.mkdir(out,0o700)
    root=tempfile.mkdtemp(prefix='smartlink-modcenter-',dir='/run');os.chmod(root,0o700)
    try:
        import io
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            index=json.loads(z.read('manifest.json'))
            files=index['files']
            if set(z.namelist())!=set(files)|set(('manifest.json',)):return False,'SmartLink package: content mismatch.'
            for n,h in files.items():
                if '\\' in n or n.startswith('/') or any(p in ('','..','.') for p in n.split('/')):return False,'SmartLink package: bad path.'
                data=z.read(n)
                if hashlib.sha256(data).hexdigest()!=h:return False,'SmartLink package: bad checksum.'
                p=root+'/'+n
                if not os.path.isdir(os.path.dirname(p)):os.makedirs(os.path.dirname(p),0o700)
                fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
                with os.fdopen(fd,'wb') as f:f.write(data)
        argv=['/usr/bin/python2.7','-B',root+'/remove.py',root,out] if kind=='remove' else ['/usr/bin/python2.7','-B',root+'/engine.py',root,usb,'vw','install']
        started=time.time()
        p=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,preexec_fn=lambda:os.umask(0o077))
        o=p.communicate()[0];rc=p.returncode
        log('smartlink %s rc=%s out=%r'%(kind,rc,o[-2000:]))
        msg=''
        for n in ('SmartLink-Error.txt','SmartLink-Removed.txt'):
            for d_ in (out,usb):
                if d_ and os.path.isfile(d_+'/'+n) and os.path.getmtime(d_+'/'+n)>=started-1:msg+=rdtxt(d_+'/'+n).replace(u'\ufeff','').strip()+'\n'
        return rc==0,(msg or ('rc=%s'%rc)).strip()
    finally:shutil.rmtree(root,ignore_errors=True)
def run_bootstrap(key):
    """Climate / Sport Monitor: their own bootstrap installer (the code from their USB packages, unchanged)
    with their own package; they require the real USB stick mount, like in their USB packages."""
    rel,want,mode,boot=BOOT_PKGS[key];pkg=STORE+'/'+rel;boot=STORE+'/'+boot
    if not (os.path.isfile(pkg) and os.path.isfile(boot)):return False,'The stored package is missing - install the Toolbox again.'
    with open(pkg,'rb') as f:
        if hashlib.sha256(f.read()).hexdigest()!=want:return False,'The stored package is damaged.'
    usb=usb_install_root()
    if not usb:return False,"A USB stick (FAT32) is needed in the radio's USB port - insert any stick and press again."
    started=time.time()
    p=subprocess.Popen(['/usr/bin/python2.7','-B',boot,pkg,mode,usb],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,preexec_fn=lambda:os.umask(0o077))
    o=p.communicate()[0];rc=p.returncode
    log('%s rc=%s out=%r'%(key,rc,o[-1500:]))
    msg=''
    for n in ('HMI-CLIMATE-INSTALL.json','CLIMATE-PACKAGE-ERROR.json','EXTENDED-SPORT-MONITOR-INSTALL.json','EXTENDED-SPORT-MONITOR-REMOVE.json','EXTENDED-SPORT-MONITOR-PACKAGE-ERROR.json','HMI-TYRETEMP-INSTALL.json','TYRETEMP-PACKAGE-ERROR.json'):
        f=usb+'/'+n
        if os.path.isfile(f) and os.path.getmtime(f)>=started-1:
            j=jload(f) or {}
            if j.get('error') or j.get('success') is False:msg+='%s: %s\n'%(n,j.get('error') or j.get('detail') or 'blad')
    if '9.2-inch' in msg or '9.2-inch' in (o.decode('utf-8','replace') if isinstance(o,bytes) else (o or '')):
        msg='This mod works only on the 9.2" screen - it will not be installed on the 8" screen.'
    return rc==0,(msg or 'rc=%s'%rc).strip()
def gnss_tool(mode):
    src=STORE+'/gnss/bridge.py'
    if not os.path.isfile(src):return False,'The stored GPS bridge is missing - install the Toolbox again.'
    tmp=tempfile.mkdtemp(prefix='moi3-gnss-',dir='/run')
    try:
        os.mkdir(tmp+'/gnss-bridge');shutil.copyfile(src,tmp+'/gnss-bridge/bridge.py')
        c,o=br.run(['/usr/bin/python2.7','-B',src,mode,tmp],60)
        rep=rdtxt(tmp+'/GNSS-BRIDGE-%s.txt'%mode.upper())
        log('gnss %s rc=%s %s'%(mode,c,rep.strip()[-500:]))
        ok=c==0 and 'RESULT=OK' in rep
        return ok,([l for l in rep.splitlines() if l.startswith('RESULT=')] or ['rc=%s'%c])[0]
    finally:shutil.rmtree(tmp,ignore_errors=True)
# ---------------------------------------------------------------- screen colour (TEST)
CSTATE={'who':None,'key':None}
def live_dir(mod):
    pat,jar={'sport':('/tmp/moi3-sport-page2-*','page2.jar'),'tyre':('/tmp/moi3-tyretemp-*','tyretemp.jar')}[mod]
    ds=[d for d in glob.glob(pat) if os.path.isdir(d) and os.path.isfile(d+'/'+jar)]
    ds.sort(key=lambda d:os.stat(d).st_mtime)
    return ds[-1] if ds else None
def live_toggle(mod,on):
    """Switch a James mod on/off inside the running HMI (its own "cancel" file stops it; sportpage2/tyretemp start() runs it again). Returns True when done live."""
    d=live_dir(mod)
    if not d:return False
    try:
        if not on:
            br.wfile(d+'/cancel','stop\n',0o644);log('live %s off %s'%(mod,d));return True
        try:os.unlink(d+'/cancel')
        except OSError:pass
        r=color_request('modstart %s %s'%(mod,d));log('live %s on %s -> %r'%(mod,d,r[:120]))
        return r.strip()=='OK'
    except Exception as e:
        log('live %s FAILED %r'%(mod,e));return False
def hasany(s,*keys):
    return any(k in s for k in keys)
def bad_reply(res):   # error replies of the colour agent / daemon (Polish and English wording)
    return hasany(res,'ERROR','ERROR','No response','No response','Cannot see','Cannot see')
def color_request(cmd,wait=12):
    who=CSTATE['who']
    if who is None or not alive(who):
        who=find_hmi();CSTATE['who']=who
    if not who:return 'Cannot see the radio HMI - try again in a moment.'
    key=(who['pid'],who['stamp'])
    if not os.path.isdir(AGENT_DIR):
        os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    res=AGENT_DIR+'/color.res'
    try:os.unlink(res)
    except OSError:pass
    br.wfile(AGENT_DIR+'/color.req',cmd);own(AGENT_DIR+'/color.req',who,0o600)
    if CSTATE['key']!=key:
        jar=AGENT_DIR+'/color.jar';shutil.copyfile(BASE+'/color.jar',jar);own(jar,who,0o600)
        rep_=attach(who,jar,AGENT_DIR,DURATION);log('color attach reply %r'%rep_)
        if rep_ and str(rep_[0])=='0':CSTATE['key']=key
    until=time.time()+wait
    while time.time()<until:
        if os.path.exists(res):
            time.sleep(0.1);return rdtxt(res)
        time.sleep(0.2)
    return 'No response from the radio (colour).\n'+color_info()
FAST_STOCK_SHA='6244ac95d6f1648ed41ba90532903276dbe0f388591e83da85f4476b0e9ccd77'
FAST_LAUNCH='$JVM $VMOPTIONS -Xbootclasspath/a:$BOOTCLASSPATH de.vw.mib.MIBMain'
FAST_BEGIN='# MOI3-BOOT BEGIN (MIB3 Toolbox, Bolo9823)'
FAST_END='# MOI3-BOOT END'
FAST_BLOCK=FAST_BEGIN+"""
MOI3B=/data/moi3-modcenter/boot
if [ -r $MOI3B/boot.jar ] && [ ! -e $MOI3B/DISABLED ]; then
  MOI3T=$(cat $MOI3B/tries 2>/dev/null)
  [ -z "$MOI3T" ] && MOI3T=0
  if [ "$MOI3T" -lt 3 ] 2>/dev/null; then
    echo $((MOI3T+1)) > $MOI3B/tries 2>/dev/null && VMOPTIONS="$VMOPTIONS -javaagent:$MOI3B/boot.jar"
  fi
fi
"""+FAST_END+"\n"
FASTDIR=BASE+'/boot'
UI_ACTIONS=('offroad_on','offroad_off','sport_on','sport_off','tyre_on','tyre_off','climate_on','climate_off','reboot','logs','screenshot','smartlink_on','smartlink_full','smartlink_off')+tuple(sorted(COLORS))
UI_MSG={'t':0,'m':''}
def sl_short():
    try:
        if not os.path.isdir('/data/smartlink') or not os.listdir('/data/smartlink'):return 'not installed'
        with open('/data/smartlink/carplay/carplay_settings.py','rb') as f:h=hashlib.sha256(f.read()).hexdigest()
        v=SL_FP.get(h)
        return '%s %s'%(v[1],v[0]) if v else 'installed'
    except Exception:return 'installed'
def gps_short():
    """one-word GPS-on-USB state for the in-HMI menu"""
    try:
        if not os.path.isfile(GNSS+'/bridge.py'):return 'not installed'
        if not os.path.isfile(GNSS+'/enabled'):return 'zainstalowany, wyłączony'
        return 'zainstalowany, działa' if unit_active('moi3-gnss-bridge') else 'zainstalowany, nie działa'
    except Exception:return '?'
def ui_state_text():
    sp=sport_flag()
    ty=nm_flag('tyre')
    m=UI_MSG['m'] if time.time()-UI_MSG['t']<8 else ''
    cc=rdtxt(BASE+'/color.txt').strip()
    ck=([k for k,v in COLORS.items() if v==cc] or ['color_factory'])[0] if cc else 'color_factory'
    cl=rdtxt(CLIMATE+'/enabled').strip()=='1' and os.path.isfile(CLIMATE+'/app/climate.jar')
    return 'offroad=%d\nsport=%d\ntyre=%d\nclimate=%d\ncolor=%s\ncarplay=%s\ngps=%s\nmsg=%s\n'%(os.path.isfile(BASE+'/offroad_enabled'),sp,ty,cl,ck,sl_short(),gps_short(),m.replace('\n',' ')[:60])
def ui_bridge(force=False):
    """In-HMI menu (moi3dev.Menu) <-> daemon: the HMI writes AGENT_DIR/ui.req (one whitelisted action); state goes back in ui_state.txt."""
    if not os.path.isdir(AGENT_DIR):return
    req=AGENT_DIR+'/ui.req'
    if os.path.isfile(req):
        act=rdtxt(req).strip()
        try:os.unlink(req)
        except OSError:pass
        if act in UI_ACTIONS:
            miss=None
            if act=='sport_on' and not os.path.isfile(sport_jar()):miss='Sport Monitor'
            if act=='tyre_on' and not os.path.isfile(nm_jar('tyre')):miss='Tyre temperature'
            if act=='climate_on' and not os.path.isfile(CLIMATE+'/app/climate.jar'):miss='Climate'
            if miss:   # installing needs a pendrive and a radio restart - never started from the in-HMI menu
                log('ui request %s -> %s not installed'%(act,miss))
                UI_MSG['t']=time.time();UI_MSG['m']='not installed - switch ON in GEM (Mods)'
                try:br.wfile(AGENT_DIR+'/ui_state.txt',ui_state_text(),0o644)
                except Exception:pass
                return
            try:res=handle(act)
            except Exception as e:res='Error: %r'%e
            log('ui request %s -> %s'%(act,res.splitlines()[0][:120]))
            low=res.lower()
            short='done'
            if hasany(low,'od razu','w ciagu sekundy','immediately','within a second'):short='change takes effect now'
            elif 'restart' in low:short='change after a radio restart'
            if hasany(low,'nie jest zainstalowan','nie ma czego','is not installed','nothing to'):short='not installed - install in GEM'
            elif hasany(low,'blad','odmowil','pendrive','error','refused','usb stick'):short='failed - details in GEM'
            if act.startswith('smartlink_'):
                if hasany(res,'INSTALLED','REMOVED','INSTALLED','REMOVED') and not hasany(res,' NIE ',' NOT '):short='radio restart in 5 s'
                elif hasany(low,'wymaga pendrive','needs a usb stick'):short='insert a USB stick and tap again'
                elif hasany(low,'juz jest zainstalowany','najpierw zrestartowac','already installed','restart the radio first'):short='remove first and restart the radio'
                elif hasany(low,'nie jest zainstalowany','is not installed'):short='not installed'
                else:short='failed - details in GEM'
            if act=='screenshot':short='screenshot in 15 s - go to the screen' if res.startswith('Zrzut ekranu za') else ('insert a USB stick and tap again' if hasany(res,'Nie znaleziono pendrive','No USB stick') else 'screenshot already in progress')
            if res.startswith(('Zapisano','Saved')):short='saved to the USB stick'
            elif res.startswith(('Nie znaleziono pendrive','No USB stick found')):short='insert a USB stick and tap again'
            UI_MSG['t']=time.time();UI_MSG['m']=short
            force=True
        else:log('ui request rejected: %r'%act[:40])
    if force:
        try:br.wfile(AGENT_DIR+'/ui_state.txt',ui_state_text(),0o644)
        except Exception as e:log('ui_state: %r'%e)
def early_agents(who):
    try:
        t=rdtxt(FASTDIR+'/early.ok').strip()
        m=re.match(r'^pid=(\d+) agents=(\S*)',t)
        if m and int(m.group(1))==who['pid'] and 'gemfix' in m.group(2).split(','):return m.group(2)
    except Exception:pass
    return ''
def fast_sha(path):
    with open(path,'rb') as f:return hashlib.sha256(f.read()).hexdigest()
def fast_write_vw(data):
    """Overwrites /vw/hmi/runHMI.sh in place (keeps inode, owner and SMACK labels), verifies it and puts /vw back to read-only."""
    path='/vw/hmi/runHMI.sh'
    c,o=br.run(['/bin/sh','-c','mount -o remount,rw /vw 2>&1'],20)
    if c!=0:raise ValueError('remount rw failed: %r'%o)
    try:
        fd=os.open(path,os.O_WRONLY)
        try:
            os.ftruncate(fd,0);n=os.write(fd,data)
            if n!=len(data):raise ValueError('incomplete write')
            os.fsync(fd)
        finally:os.close(fd)
        if hashlib.sha256(open(path,'rb').read()).hexdigest()!=hashlib.sha256(data).hexdigest():raise ValueError('write verification failed')
    finally:
        os.system('sync');br.run(['/bin/sh','-c','mount -o remount,ro /vw 2>&1'],20)
def fast_state():
    try:raw=open('/vw/hmi/runHMI.sh','rb').read()
    except Exception:return 'unknown'
    if FAST_BEGIN.encode('ascii') in raw:return 'wstawiony'
    return 'fabryczny' if hashlib.sha256(raw).hexdigest()==FAST_STOCK_SHA else 'inny'
def fast_install():
    who=CSTATE['who']
    if who is None or not alive(who):
        who=find_hmi();CSTATE['who']=who
    if not who:return 'Cannot see the radio HMI - try again in a moment.'
    st=fast_state()
    if st=='inny':return 'STOP: runHMI.sh on the radio differs from the known factory one (SHA). Nothing changed - send the logs.'
    if not os.path.isfile(BASE+'/boot.jar'):return 'boot.jar is missing from the package.'
    if not os.path.isdir(AGENT_DIR):
        os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    os.chmod(BASE,0o711)
    if who['label']:br.setx(BASE,{b'security.SMACK64':who['label'].encode('ascii')})
    if not os.path.isdir(FASTDIR):os.mkdir(FASTDIR,0o755)
    own(FASTDIR,who,0o755)
    for j in ('boot.jar','gemfix.jar','offroad.jar'):
        shutil.copyfile(BASE+'/'+j,FASTDIR+'/'+j);own(FASTDIR+'/'+j,who,0o644)
    for f in ('boot.log','early.ok'):
        try:os.unlink(FASTDIR+'/'+f)
        except OSError:pass
    br.wfile(FASTDIR+'/tries','0\n',0o666);own(FASTDIR+'/tries',who,0o666)
    try:os.unlink(FASTDIR+'/DISABLED')
    except OSError:pass
    stock=FASTDIR+'/runHMI.sh.stock'
    cur=open('/vw/hmi/runHMI.sh','rb').read()
    if st=='fabryczny':
        if hashlib.sha256(cur).hexdigest()!=FAST_STOCK_SHA:return 'STOP: the SHA of runHMI.sh does not match.'
        shutil.copyfile('/vw/hmi/runHMI.sh',stock);os.chmod(stock,0o644)
        text=cur.decode('utf-8')
        if text.count(FAST_LAUNCH)!=1 or not text.rstrip().endswith(FAST_LAUNCH):return 'STOP: the last line of runHMI.sh looks different than expected. Nothing changed.'
        i=text.rindex(FAST_LAUNCH)
        new=(text[:i]+FAST_BLOCK+text[i:]).encode('utf-8')
        fast_write_vw(new)
        log('fast_install: runHMI.sh patched (stock copy %s)'%stock)
    else:
        log('fast_install: runHMI.sh already patched - only files refreshed')
    return 'Fast start INSTALLED (HMI start script + factory copy in boot/).\nRestart the radio. After the start: GEM -> Tools -> Save logs (boot.log, early.ok).\nIf something is wrong: "Fast start - OFF" or "RESTORE factory HMI start".'
def fast_flag(on):
    d=FASTDIR+'/DISABLED'
    if on:
        try:os.unlink(d)
        except OSError:pass
        try:br.wfile(FASTDIR+'/tries','0\n',0o666)
        except Exception:pass
        return 'Fast start ON from the next radio start.'
    if os.path.isdir(FASTDIR):br.wfile(d,'1\n',0o644)
    return 'Fast start OFF from the next radio start (the script on /vw stays but loads nothing). Mods go back to the normal loading ~15 s after the start.'
def fast_restore():
    stock=FASTDIR+'/runHMI.sh.stock'
    if not os.path.isfile(stock):return 'No factory copy - nothing to restore.'
    data=open(stock,'rb').read()
    if hashlib.sha256(data).hexdigest()!=FAST_STOCK_SHA:return 'STOP: the factory copy has a different SHA than the known factory one - not restoring it.'
    if fast_state()=='fabryczny':return 'The HMI start script is already the factory one.'
    fast_write_vw(data)
    try:br.wfile(FASTDIR+'/DISABLED','1\n',0o644)
    except Exception:pass
    log('fast_restore: stock runHMI.sh written back')
    return 'PRZYWROCONO fabryczny skrypt startowy HMI (SHA zgodny z fabrycznym).'
def fast_check():
    """Read-mostly test for the "early start" (HMI+-style) idea: can /vw be made writable and written, and is the stock runHMI.sh unchanged?
    Nothing is replaced. The test file is removed again and /vw goes back to read-only."""
    L=[]
    def sh(cmd,t=20):
        c,o=br.run(['/bin/sh','-c',cmd],t)
        o=o if isinstance(o,str) else o.decode('utf-8','replace')
        L.append('$ '+cmd);L.append(o.strip());return c
    sh('grep " /vw " /proc/mounts')
    sh('sha256sum /vw/hmi/runHMI.sh; wc -c /vw/hmi/runHMI.sh')
    sh('ls -la /data/moi3-modcenter | head -n 20; df /data /vw 2>&1 | head -n 5')
    sh('grep -c "de.vw.mib.MIBMain" /vw/hmi/runHMI.sh; tail -n 3 /vw/hmi/runHMI.sh')
    sh('grep -n "runHMI" /vw/hmiroot.sh 2>&1 | head -n 8')
    sh('which java; ls /lge/hmi 2>&1 | head -n 5; ps | grep -i "[j]ava" | head -n 3')
    c=sh('mount -o remount,rw /vw 2>&1; echo rc=$?; grep " /vw " /proc/mounts')
    sh('echo test > /vw/hmi/.moi3_write_test 2>&1; echo rc=$?; ls -la /vw/hmi/.moi3_write_test 2>&1; rm -f /vw/hmi/.moi3_write_test; echo removed=$?')
    sh('mount -o remount,ro /vw 2>&1; echo rc=$?; grep " /vw " /proc/mounts')
    sh('dmesg 2>/dev/null | tail -n 8')
    txt='\n'.join(L)+'\n'
    try:br.wfile(BASE+'/fast_check.txt',txt,0o644)
    except Exception as e:log('fast_check save: %r'%e)
    log('fast_check done')
    short=[x for x in L if x.startswith('rc=') or ' /vw ' in x]
    return 'Fast start test saved (fast_check.txt in the logs).\n'+'\n'.join(short[:8])
def dev_run(force_cls=None):
    'HMI-menu development: runs the jar <USB stick>/moi3dev/dev.jar (class from moi3dev/class.txt, default moi3dev.Explore)\n    in the HMI without a radio restart; without a jar on the stick the built-in read-only explorer (devexplore.jar) is used.'
    who=CSTATE['who']
    if who is None or not alive(who):
        who=find_hmi();CSTATE['who']=who
    if not who:return 'Cannot see the radio HMI - try again in a moment.'
    if not os.path.isdir(AGENT_DIR):
        os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    src=BASE+'/devexplore.jar';cls=force_cls or 'moi3dev.Explore';usb=usb_install_root();used='wbudowany eksplorator'
    if usb and not force_cls:
        j=usb+'/moi3dev/dev.jar'
        if os.path.isfile(j):
            src=j;used='USB stick: moi3dev/dev.jar'
            c=rdtxt(usb+'/moi3dev/class.txt').strip()
            if re.match(r'^[A-Za-z0-9_.]+$',c or ''):cls=c
    dst=AGENT_DIR+'/dev.jar'
    shutil.copyfile(src,dst);own(dst,who,0o600)
    r=color_request('devrun '+dst+' '+cls)
    log('dev_run %s %s -> %r'%(used,cls,r[:300]))
    return 'Dev (%s, %s):\n%s'%(used,cls,r)
def color_info():
    t=rdtxt(AGENT_DIR+'/color.log') or '(none - the colour has not been changed since the restart)'
    saved=rdtxt(BASE+'/color.txt').strip() or 'fabryczny'
    return 'Saved colour: '+saved+'\nScreen colour - last entries:\n'+'\n'.join(t.strip().splitlines()[-8:])
# ---------------------------------------------------------------- wireless Android Auto region (patch by another author)
AA_KSEND=['/lge/app_ro/bin/ksend','-s','0x0000000000200000','-d','0x1000000000000000','-b',
          '0x01 0x90 0x04 0x0f 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00']
def sysinfo():
    c,o=br.run(['/bin/sh','/lge/app_ro/bin/disp_sysinfo.sh'],25);return o or ''
def aa_snapshot(folder,tag):
    """Read-only: what the radio itself reports (same scripts as the author's USB package) + ksend help."""
    out={}
    for name,argv in (('sysinfo',['/bin/sh','/lge/app_ro/bin/disp_sysinfo.sh']),('version',['/bin/sh','/lge/app_ro/bin/get_version_info.sh'])):
        c,o=br.run(argv,25);out[name]=o or '';br.wfile(os.path.join(folder,'%s_%s.txt'%(tag,name)),o or '(none, rc=%s)'%c,0o644)
    return out
def aa_folder(kind):
    usb=usb_target()
    if not usb:return None
    f=os.path.join(usb,'MIB3-TOOLBOX-AA-REGION',time.strftime('%Y%m%d-%H%M%S')+'-'+kind)
    os.makedirs(f);return f
def aa_read():
    f=aa_folder('ODCZYT')
    if not f:return 'Insert a USB stick (FAT32) and press again.'
    aa_snapshot(f,'teraz')
    c,o=br.run([AA_KSEND[0],'-h'],5);br.wfile(os.path.join(f,'ksend_help.txt'),o or '',0o644)
    os.system('sync')
    return 'Saved (nothing changed):\n%s'%f
def aa_region():
    if not os.path.isfile(AA_KSEND[0]):return 'ksend is missing in this radio - nothing was done.'
    f=aa_folder('AKTYWACJA')
    if not f:return 'Insert a USB stick (FAT32) - the radio state is backed up to it before the change. Nothing was changed.'
    before=aa_snapshot(f,'1_przed')
    br.wfile(BASE+'/aa_region_before.txt',before['sysinfo']+'\n'+before['version'])
    try:
        os.system('sync');chk=open(os.path.join(f,'1_przed_sysinfo.txt')).read()
        if chk!=(before['sysinfo'] or chk):raise IOError('verify')
    except Exception as e:return 'Could not save the backup to the USB stick (%r). Nothing was changed.'%e
    c,o=br.run(AA_KSEND,15);o=(o or '').strip()
    log('aa_region ksend rc=%s out=%r'%(c,o[:500]))
    br.wfile(os.path.join(f,'2_ksend.txt'),'command: %s\nrc: %s\nresponse:\n%s\n'%(' '.join(AA_KSEND),c,o),0o644)
    os.system('sync');time.sleep(1)
    after=aa_snapshot(f,'3_po')
    br.wfile(BASE+'/aa_region_after.txt',after['sysinfo']+'\n'+after['version'])
    b=set((before['sysinfo']+before['version']).splitlines())
    diff=[l.strip() for l in (after['sysinfo']+after['version']).splitlines() if l not in b and l.strip()][:8]
    br.wfile(os.path.join(f,'4_roznice.txt'),'\n'.join(diff) or 'no visible differences',0o644);os.system('sync')
    if c!=0:return 'ksend failed (%s) - not restarting.\nBackup: %s\n%s'%(c,f,o[-300:])
    reboot_later(8)
    return ('Region changed (ksend OK). Backup on the USB stick:\n%s\nRadio restart in 8 s...\nChanges: %s')%(f,'; '.join(diff) or 'none visible')
# ---------------------------------------------------------------- car data scanner (read-only, for the offroad page)
SCAN_SECONDS=600
def carscan_start():
    who=CSTATE['who']
    if who is None or not alive(who):who=find_hmi();CSTATE['who']=who
    if not who:return 'Cannot see the radio HMI - try again in a moment.'
    t=rdtxt(AGENT_DIR+'/carscan.log')
    lines=[l for l in t.splitlines() if 'scan start' in l or 'scan end' in l]
    if lines and 'scan start' in lines[-1] and CSTATE.get('scan')==(who['pid'],who['stamp']):return 'A scan is already running. Result: "Save scans to USB" button.'
    if not os.path.isdir(AGENT_DIR):os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    jar=AGENT_DIR+'/carscan.jar';shutil.copyfile(BASE+'/carscan.jar',jar);own(jar,who,0o600)
    log('carscan attach reply %r'%attach(who,jar,AGENT_DIR,SCAN_SECONDS));CSTATE['scan']=(who['pid'],who['stamp'])
    return 'Car data scan START (10 minutes, read-only - nothing is sent to the car).\nMeanwhile: start the engine, turn the steering wheel, switch the lights, engage reverse, drive a bit. Then "Save scans to USB".'
def uiscan_start():
    who=CSTATE['who']
    if who is None or not alive(who):who=find_hmi();CSTATE['who']=who
    if not who:return 'Cannot see the radio HMI - try again in a moment.'
    if not os.path.isdir(AGENT_DIR):os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    for f in glob.glob(AGENT_DIR+'/uiscan_*.txt'):
        try:os.unlink(f)
        except OSError:pass
    jar=AGENT_DIR+'/uiscan.jar';shutil.copyfile(BASE+'/uiscan.jar',jar);own(jar,who,0o600)
    log('uiscan attach reply %r'%attach(who,jar,AGENT_DIR,300))
    return 'Screen scanner START (5 minutes, read-only).\nLeave GEM and go through the screens: Vehicle > Driving data,\ntabs Selection / Sport (both pages with the arrows) / Settings,\nthen a few other screens. Finally "Save scans to USB".'
def carscan_save():
    files=[f for f in ('carscan_summary.txt','carscan_timeline.txt','carscan.log','uiscan.log') if os.path.isfile(AGENT_DIR+'/'+f)]
    files+=sorted(os.path.basename(p) for p in glob.glob(AGENT_DIR+'/uiscan_*.txt'))
    if not files:return 'No result - run the scanner first.'
    usb=usb_target()
    if not usb:return 'Insert a USB stick (FAT32) and press again.'
    dst=os.path.join(usb,'MIB3-TOOLBOX-CARSCAN',time.strftime('%Y%m%d-%H%M%S'));os.makedirs(dst)
    for f in files:shutil.copyfile(AGENT_DIR+'/'+f,os.path.join(dst,f))
    os.system('sync')
    head=rdtxt(AGENT_DIR+'/carscan_summary.txt').splitlines()[:3]
    return 'Saved to the USB stick:\n%s\n%s'%(dst,'\n'.join(head))
# ---------------------------------------------------------------- welcome sound: read-only diagnosis + play test
WAVDIR='/lge/app_ro/audiomgnt/wavefiles'
WELCOME_WAV='20180614_SEAT_MIB_ASW_1_0.wav'
def wav_info(path):
    try:
        import struct
        d=open(path,'rb').read(4096)
        if d[:4]!=b'RIFF' or d[8:12]!=b'WAVE':return 'nie WAV'
        i=12;ch=rate=bits=0;dl=None
        while i+8<=len(d):
            cid=d[i:i+4];sz=struct.unpack('<I',d[i+4:i+8])[0]
            if cid==b'fmt ':
                fmt,ch,rate,br_,ba,bits=struct.unpack('<HHIIHH',d[i+8:i+24])
            if cid==b'data':dl=sz;break
            i+=8+sz+(sz&1)
        if dl is None:dl=os.path.getsize(path)-44
        sec=float(dl)/(rate*ch*(bits//8)) if rate and ch and bits else 0
        return '%d ch, %d Hz, %d bit, %.2f s'%(ch,rate,bits,sec)
    except Exception as e:return 'blad: %r'%e
def welcome_report():
    L_=[]
    L_.append('MIB3 Toolbox - diagnoza dzwieku powitalnego  '+time.strftime('%Y-%m-%d %H:%M:%S'))
    L_.append('')
    L_.append('== pliki dzwiekowe w '+WAVDIR)
    try:
        for f in sorted(os.listdir(WAVDIR)):
            fp=os.path.join(WAVDIR,f)
            L_.append('%-60s %8d B  %s'%(f,os.path.getsize(fp),wav_info(fp)))
    except Exception as e:L_.append('brak katalogu: %r'%e)
    L_.append('')
    L_.append('plik "powitalny" (SEAT ASW): %s'%('JEST' if os.path.isfile(os.path.join(WAVDIR,WELCOME_WAV)) else 'BRAK'))
    L_.append('')
    L_.append('== tablice audio - wiersze ze startem/powitaniem')
    for x in sorted(glob.glob('/lge/app_ro/audiomgnt/audiotable/*.xml')):
        L_.append('-- '+x)
        try:
            n=0
            for i,l in enumerate(open(x,'rb').read().decode('utf-8','replace').splitlines()):
                if re.search(r'welcome|startup|start.?up|power.?on|power.?up|ASW|SEAT_MIB|boot|greet|hello',l,re.I):
                    L_.append('%5d: %s'%(i+1,l.strip()[:200]));n+=1
                    if n>=40:L_.append('   ... (obciete)');break
            if n==0:L_.append('   (nic nie pasuje)')
        except Exception as e:L_.append('   blad: %r'%e)
    L_.append('')
    L_.append('== napisy w programach audio pasujace do powitania / plikow wav')
    for b in ('/lge/app_ro/audiomgnt/audiomgnt','/lge/app_ro/audiomgnt/waveplayer'):
        L_.append('-- '+b)
        try:
            data=open(b,'rb').read()
            seen=[];
            for m in re.finditer(br'[ -~]{5,200}',data):
                t=m.group(0).decode('ascii','replace')
                if re.search(r'welcome|startup|start.?up|power.?on|ASW|SEAT_MIB|\.wav|greet',t,re.I) and t not in seen:
                    seen.append(t)
                    if len(seen)>=60:break
            L_.extend('   '+t for t in seen) if seen else L_.append('   (nic nie pasuje)')
        except Exception as e:L_.append('   blad: %r'%e)
    L_.append('')
    c,o=br.run(['/bin/sh','-c','echo "== uslugi"; systemctl --no-pager -n 3 status audiomgnts waveplayer 2>&1 | head -n 20; echo; echo "== karty ALSA"; cat /proc/asound/cards 2>&1; aplay -l 2>&1 | head -n 12; echo; echo "== pliki z welcome/startsound w /lge i /data"; find /lge /data -xdev \\( -iname "*welcome*" -o -iname "*startsound*" -o -iname "*startup*snd*" \\) 2>/dev/null | grep -v "/startscreen/" | head -n 20'],25)
    L_.append(o if isinstance(o,str) else o.decode('utf-8','replace'))
    return '\n'.join(L_)
def welcome_diag():
    try:rep=welcome_report()
    except Exception as e:return 'Diagnosis failed: %r'%e
    usb=usb_target()
    if not usb:return 'Insert a USB stick (FAT32/exFAT) and press again - the result is longer than the screen.'
    out=os.path.join(usb,'MOI3-WELCOME-'+time.strftime('%Y%m%d-%H%M%S'));os.mkdir(out)
    br.wfile(os.path.join(out,'welcome_diag.txt'),rep+'\n',0o644);os.system('sync')
    has=os.path.isfile(os.path.join(WAVDIR,WELCOME_WAV))
    log('welcome diag saved %s'%out)
    return 'Diagnosis saved to the USB stick:\n%s\nSEAT welcome file in the radio: %s.\nSend me the file welcome_diag.txt.'%(out,'jest' if has else 'brak')
def welcome_play():
    fp=os.path.join(WAVDIR,WELCOME_WAV)
    if not os.path.isfile(fp):return 'File %s is not in the radio - nothing to play.'%WELCOME_WAV
    res=[]
    for dev in (None,'plughw:0,0'):
        cmd=['/usr/bin/aplay','-q']+(['-D',dev] if dev else [])+[fp]
        t0=time.time();c,o=br.run(cmd,15);dt=time.time()-t0
        o=(o if isinstance(o,str) else o.decode('utf-8','replace')).strip().replace('\n',' ')[:120]
        res.append('%s: kod %s, %.1f s %s'%(dev or 'domyslne',c,dt,o))
        log('welcome play %s'%res[-1])
        if c==0:break
    return 'Proba odtworzenia pliku powitalnego (aplay):\n'+'\n'.join(res)+"\nDid you hear a sound? Code 0 = played without error, but the radio's audio routing may mute it."
def car_color(kind):
    if kind=='probe':return color_request('carprobe')
    cc=rdtxt(BASE+'/color.txt').strip()
    rgb=cc.split()[0] if cc else '0356FF'
    return color_request('car '+rgb)
# ---------------------------------------------------------------- Offroad tab (prototype)
def offroad_attach(who):
    if not os.path.isdir(AGENT_DIR):os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    jar=AGENT_DIR+'/offroad.jar';shutil.copyfile(BASE+'/offroad.jar',jar);own(jar,who,0o600)
    log('offroad attach reply %r'%attach(who,jar,AGENT_DIR,0));CSTATE['offroad']=(who['pid'],who['stamp'])
def offroad_action(on):
    if not on:
        try:os.unlink(BASE+'/offroad_enabled')
        except OSError:pass
        return 'Offroad tab OFF - it disappears within a second (Car > Driving data).\nIt is a separate mod - Sport Monitor is not changed.'
    br.wfile(BASE+'/offroad_enabled','1\n')
    who=CSTATE['who']
    if who is None or not alive(who):who=find_hmi();CSTATE['who']=who
    if not who:return 'Offroad tab ON - it appears after a radio restart.'
    if CSTATE.get('offroad')==(who['pid'],who['stamp']):return 'Offroad tab ON - it appears within a second (Car > Driving data, bottom bar).\nIt is a separate mod - Sport Monitor is not changed.'
    offroad_attach(who)
    return 'Offroad tab ON (prototype).\nLeave GEM: Vehicle > Driving data - the bottom bar should show an "Offroad"\nbutton next to "Sport". Test result: Tools > Save logs.'
def offroad_icon(step):
    try:cur=int(rdtxt(BASE+'/offroad_icon.txt').strip())
    except Exception:cur=1059
    cur=max(1,cur+step)
    br.wfile(BASE+'/offroad_icon.txt','%d\n'%cur,0o644)
    return 'Offroad tab icon: no. %d\nThe change shows in Driving data after about 1 s (the tab must be on).\nSaved across restarts. Look for an icon that suits offroad and note its number.'%cur
def offroad_state():
    if not os.path.isfile(BASE+'/offroad_enabled'):return 'off'
    t=rdtxt(AGENT_DIR+'/offroad.log').strip().splitlines()
    return 'on'+(' - '+t[-1][13:][:60] if t else ' (not loaded yet)')
def handle(action):
    if action in ('offroad_on','offroad_off'):return offroad_action(action=='offroad_on')
    if action in ('offroad_icon_next','offroad_icon_prev'):return offroad_icon(1 if action=='offroad_icon_next' else -1)
    if action=='car_probe':return car_color('probe')
    if action=='dev_run':return dev_run()
    if action=='fast_check':return fast_check()
    if action=='menu_hmi_on':
        try:os.unlink(BASE+'/menu_disabled')
        except OSError:pass
        br.wfile(BASE+'/menu_auto','1\n',0o644)
        return 'Toolbox menu in the HMI ON (System settings > MIB3 Toolbox). '+dev_run('moi3dev.Menu')+'\nIt appears by itself after every radio start.'
    if action=='menu_hmi_off':
        br.wfile(BASE+'/menu_disabled','1\n',0o644)
        try:os.unlink(BASE+'/menu_auto')
        except OSError:pass
        return 'Toolbox menu in the HMI OFF - it disappears after a radio restart (Restart radio button) and does not start any more. You can switch it on again here.'
    if action=='menu_test':
        br.wfile(BASE+'/menu_auto','1\n',0o644)
        return dev_run('moi3dev.Menu')+'\nOtworz: Ustawienia systemu (ekran z lista) - na dole listy powinny byc 3 wiersze "Toolbox: ...".'
    if action=='fast_install':return fast_install()
    if action=='fast_on':return fast_flag(True)
    if action=='fast_off':return fast_flag(False)
    if action=='fast_restore':return fast_restore()
    if action=='amb_probe':return color_request('ambprobe')
    if action=='amb_menu':return color_request('ambmenu')
    if action=='amb_off':return color_request('amboff')
    if action=='car_send':return car_color('send')
    if action=='carscan':return carscan_start()
    if action=='uiscan':return uiscan_start()
    if action=='carscan_save':return carscan_save()
    if action=='welcome_diag':return welcome_diag()
    if action=='welcome_play':return welcome_play()
    if action=='aa_region':return aa_region()
    if action=='aa_read':return aa_read()
    if action=='color_info':return color_info()
    if action in COLORS:
        res=color_request(COLORS[action])
        if not bad_reply(res):
            if action=='color_factory':
                try:os.unlink(BASE+'/color.txt')
                except OSError:pass
                res+='\nSaved: factory (no change after restart).'
            else:
                br.wfile(BASE+'/color.txt',COLORS[action]+'\n');res+='\nSaved - the colour comes back by itself after every radio start.'
        return res
    if action=='gps_on':
        if not os.path.isfile(GNSS+'/bridge.py'):return handle('gps_install')
        br.wfile(GNSS+'/enabled','1\n');br.wfile(GNSS+'/send','1\n')
        return 'GPS on USB ON - bridge %s.'%start_bridge()
    if action=='gps_off':
        try:os.unlink(GNSS+'/enabled')
        except OSError:pass
        br.run(['/bin/systemctl','stop','moi3-gnss-bridge'],15)
        return 'GPS on USB OFF. Navigation gets a position again only after switching it on.'
    if action in ('climate_on','climate_off'):
        on=action=='climate_on'
        if not os.path.isfile(CLIMATE+'/app/climate.jar'):return handle('climate_install') if on else 'Climate is not installed - nothing to switch off.'
        with open(CLIMATE+'/enabled','w') as f:f.write('1\n' if on else '0\n')
        return 'Climate %s - takes effect after a radio restart (Restart radio button).'%('ON' if on else 'OFF')
    if action in ('sport_on','sport_off','sport_install','sport_remove'):
        return nm_action('sport',action in ('sport_on','sport_install'))
    if action in ('tyre_on','tyre_off','tyre_install','tyre_remove'):
        return nm_action('tyre',action in ('tyre_on','tyre_install'))
    if action=='climate_update':
        if not os.path.isfile(CLIMATE+'/app/climate.jar'):return 'Climate is not installed - use INSTALL.'
        with open(CLIMATE+'/app/climate.jar','rb') as f:h=hashlib.sha256(f.read()).hexdigest()
        if CLIMATE_JARS.get(h)==TB['climate']:return 'Climate is already up to date (%s).'%TB['climate']
        was=rdtxt(CLIMATE+'/enabled').strip()
        ok,msg=run_bootstrap('climate_install')
        if not ok:return 'Climate was NOT updated - nothing changed (version %s).\n%s\nYou can also: REMOVE, restart the radio, INSTALL.'%(climate_version(),msg)
        if was=='0':
            with open(CLIMATE+'/enabled','w') as f:f.write('0\n')
        reboot_later();return 'Climate UPDATED to %s. Radio restart in 5 s...'%TB['climate']
    if action=='smartlink_update':
        if not os.path.isdir('/data/smartlink') or not os.listdir('/data/smartlink'):return 'CarPlay/AA (SmartLink) is not installed - use INSTALL.'
        try:
            with open('/data/smartlink/carplay/carplay_settings.py','rb') as f:v=SL_FP.get(hashlib.sha256(f.read()).hexdigest())
        except Exception:v=None
        if not v:return 'Cannot recognise the installed CarPlay/AA version - REMOVE, restart the radio, INSTALL LITE or FULL.'
        if v[0]==TB['smartlink']:return 'CarPlay/AA is already up to date (%s %s).'%(v[1],v[0])
        if not usb_install_root():return "The update needs a USB stick (FAT32) in the radio's USB port - insert a stick and press UPDATE again."
        ok,msg=smartlink_run('remove')
        if not ok:return 'CarPlay/AA was NOT updated - nothing changed.\n'+msg
        br.wfile(BASE+'/sl_update','FULL\n' if v[1]!='LITE' else 'LITE\n')
        reboot_later();return 'CarPlay/AA: old version removed. Radio restart in 5 s - after the start (with the USB stick in the port) the new %s version installs by itself and the radio restarts once more.'%v[1]
    if action=='smartlink_off':
        if not os.path.isdir('/data/smartlink'):return 'CarPlay/AA (SmartLink) is not installed.'
        ok,msg=smartlink_run('remove')
        if ok:reboot_later();return 'CarPlay/AA REMOVED (factory CarPlay files restored). Radio restart in 5 s (if it does not happen - Restart radio button or hold the power button).'
        return 'CarPlay/AA was NOT removed - nothing was changed.\n'+msg
    if action in ('smartlink_on','smartlink_full'):
        variant='LITE' if action=='smartlink_on' else 'FULL'
        if os.path.isdir('/data/smartlink') and os.listdir('/data/smartlink'):
            return ('CarPlay/AA is already installed (%s).\nTo change the version: REMOVE first, then Restart radio, then INSTALL %s.'%(smartlink_version(),variant))
        if os.path.isdir('/run/smartlink') and os.listdir('/run/smartlink'):return 'After removal, restart the radio first (Restart radio button), then INSTALL.'
        usb=usb_install_root()
        if not usb:return "The installation needs a USB stick (FAT32) in the radio's USB port - insert any stick and press INSTALL again."
        ok,msg=smartlink_run('install' if action=='smartlink_on' else 'full',usb)
        if ok:reboot_later();return 'CarPlay/AA %s INSTALLED. Radio restart in 5 s (if it does not happen - hold the power button).'%variant
        return 'CarPlay/AA %s was NOT installed - nothing was changed.\n'%variant+msg
    if action=='gps_install':
        br.run(['/bin/systemctl','stop','moi3-gnss-bridge'],15)
        ok,msg=gnss_tool('install')
        if not ok:return 'GPS bridge was NOT installed: '+msg
        return 'GPS bridge INSTALLED (package version) and enabled - bridge %s.'%start_bridge()
    if action=='gps_remove':
        if not os.path.isdir(GNSS):return 'GPS bridge is not installed.'
        br.run(['/bin/systemctl','stop','moi3-gnss-bridge'],15)
        ok,msg=gnss_tool('remove')
        return ('GPS bridge REMOVED. Navigation returns to factory state after a restart.' if ok else 'GPS bridge was NOT removed: '+msg)
    if action in BOOT_PKGS:
        mod=action.split('_')[0]
        name={'climate':'Climate','sport':'Sport Monitor','tyre':'Tyre temperature'}[mod]
        installing=action.endswith('install')
        base={'climate':CLIMATE+'/app/climate.jar','sport':SPORT+'/enabled','tyre':TYRE+'/enabled'}[mod]
        present=os.path.exists(base)
        if mod=='sport' and present and (jload(SPORT+'/state.json') or {}).get('disabled'):present=False   # its remover only disables it and keeps the folder
        if installing and present:return 'Mod "%s" is already installed.'%name
        if not installing and not present:return 'Mod "%s" is not installed (or already removed - restart the radio after removing).'%name
        ok,msg=run_bootstrap(action)
        if ok:reboot_later();return 'Mod "%s" %s. Radio restart in 5 s...'%(name,'INSTALLED' if installing else 'REMOVED')
        return 'Mod "%s": the installer refused, nothing was changed.\n%s\n(details: Save mod logs to USB)'%(name,msg)
    if action in ('gps_test_nospeed','gps_test_off'):
        if not os.path.isdir(GNSS):return 'GPS bridge is not installed.'
        if action=='gps_test_off':
            try:os.unlink(GNSS+'/tune.json')
            except OSError:pass
            return 'GPS: test settings OFF (normal operation). Works immediately.'
        br.wfile(GNSS+'/tune.json',json.dumps(dict(zero_speed=True)))
        return 'GPS TEST: navigation gets position and heading but NO GPS speed. Works immediately (bridge 1.2.1+). Check while driving whether the map still runs ahead of the car.'
    if action=='logs':return collect_logs()
    if action=='screenshot':return screenshot_start()
    if action=='safe_off':
        for p in (BASE+'/safemode',):
            try:os.unlink(p)
            except OSError:pass
        br.wfile(BASE+'/bootcount','0\n')
        return 'Safe mode off. Switch the mods on with their buttons (GPS / Climate / Sport Monitor / Tyre temperature) and restart the radio.'
    if action=='reboot':
        reboot_later(3)
        return 'Radio restart in 3 seconds...'
    return 'Unknown command: %s'%action
ACTIONS=tuple(COLORS)+('color_info','aa_region','aa_read','carscan','carscan_save','welcome_diag','welcome_play','car_probe','car_send','amb_probe','dev_run','menu_test','fast_check','fast_install','fast_on','fast_off','fast_restore','amb_menu','amb_off','uiscan','offroad_on','offroad_off','offroad_icon_next','offroad_icon_prev')+('tyre_on','tyre_off','tyre_install','tyre_remove','gps_test_nospeed','gps_test_off','gps_install','gps_remove','climate_install','climate_remove','sport_install','sport_remove','gps_on','gps_off','climate_on','climate_off','sport_on','sport_off','smartlink_on','smartlink_full','smartlink_off','climate_update','smartlink_update','menu_hmi_on','menu_hmi_off','logs','screenshot','safe_off','reboot')
def lang_radio():
    t=rdtxt(AGENT_DIR+'/language.txt').strip().lower()
    if not t:return None
    return 'pl' if t.startswith('pl') else 'en'
def lang_active():
    v=rdtxt(BASE+'/lang_active').strip()
    return v if v in ('pl','en') else None
def lang_apply(want):
    """Radio language changed (or became known): GEM screen + markers for the other components."""
    try:
        src=BASE+'/esd_'+want
        if os.path.isfile(src):esd_install(src,[])
        if want=='en':br.wfile(BASE+'/lang.en','en\n',0o644)
        else:
            try:os.unlink(BASE+'/lang.en')
            except OSError:pass
        br.wfile(BASE+'/lang_active',want+'\n',0o644)
        log('language: %s (radio: %s)'%(want,rdtxt(AGENT_DIR+'/language.txt').strip()))
        return True
    except Exception as e:
        log('language switch FAILED: %r'%e);return False
def lang_reexec(want):
    """Restart this daemon as the Polish / English variant (only before the agents are attached; the state is kept in files)."""
    f=BASE+('/modcenter_en.py' if want=='en' else '/modcenter.py')
    if want==LANG or os.environ.get('MOI3_LANG_EXEC') or not os.path.isfile(f):return
    log('daemon -> %s variant'%want)
    env=dict(os.environ);env['MOI3_LANG_EXEC']='1'
    os.execve(sys.executable,[sys.executable,'-B',f,'run'],env)
def prepare_dirs():
    for d,lab in ((REQ,b'*'),(VIEW,b'*')):
        if os.path.islink(d):raise ValueError('symlink '+d)
        if not os.path.isdir(d):os.mkdir(d)
        os.chmod(d,0o777 if d==REQ else 0o755);label(d,lab)
    for n in os.listdir(REQ):
        try:os.unlink(os.path.join(REQ,n))
        except OSError:pass
def gemfix_attach(who):
    if os.path.isdir(AGENT_DIR):    # clean up old files - but keep what the colour agent (already running in this HMI) uses: its log, request/answer and the language it reports
        for n in os.listdir(AGENT_DIR):
            if n in ('color.log','color.jar','color.req','color.res','language.txt'):continue
            fp=os.path.join(AGENT_DIR,n)
            if os.path.isdir(fp) and not os.path.islink(fp):shutil.rmtree(fp,ignore_errors=True)
            else:
                try:os.unlink(fp)
                except OSError:pass
    else:os.mkdir(AGENT_DIR,0o700)
    own(AGENT_DIR,who,0o700)
    os.chmod(BASE,0o711)
    if who['label']:br.setx(BASE,{b'security.SMACK64':who['label'].encode('ascii')})
    jar=AGENT_DIR+'/gemfix.jar';shutil.copyfile(BASE+'/gemfix.jar',jar);own(jar,who,0o600)
    log('gemfix attach reply %r'%attach(who,jar,AGENT_DIR,DURATION))
# ---------------------------------------------------------------- Sport Monitor loaded by the Toolbox (page2.jar by James111223; his Python worker is no longer used)
NMOD={'sport':{'jar':'page2.jar','name':'Sport Monitor','on':'ON','off':'OFF','old':SPORT},
      'tyre':{'jar':'tyretemp.jar','name':'Tyre temperature','on':'ON','off':'OFF','old':TYRE}}
SPORT_HMI=(   # (jar, sha256) of the HMI builds page2.jar was made for: author's profile.json (8 and 9.2 inch, SW 0883 / 0890)
 ('/vw/hmi/jar/MIBHMI-STD-H40.272.304-bin.jar','00e901a83b5b222e1db68f4bb541c0a16a1e563c8b0b9d13039e0a50eb956a07'),
 ('/vw/hmi/jar/MIBHMI-STD-H40.272.304-bin.jar','c429dc556c4616430bf9ac1f1fc3d6a48a0d19803d2a134a417eaae7e6b9632f'),
 ('/vw/hmi/jar/MIBHMI-STD-H40.272.324-bin.jar','01483a36933a08e2495a1fb198b1e5f93372e27743b6e93024f682c2d3f946d5'),
 ('/vw/hmi/jar/MIBHMI-STD-H40.272.324-bin.jar','f814050f1f53fe37e0fe375027d1d2e42ebc2a19cdd4f765b8aaaecead026ee9'))
TYRE_HMI=('ad0d9cbaf63f23332bc7d3c84b813f4b946a1a8c258bb665244614a347c5a426','2fff083ec5d8d683d129b9f60b40365fc0a54104116e5dce5cb2223108514201',
          '917a9a6f8b40602290a23570f7993cb3d7047805cc106662697ed6b932556e90','3666822e77da43fd1c1006a91323d1f042c2d8f3237956a8250b5877c8df82c3')   # /vw/hmi/hmi_version of the supported builds (author's profiles.json)
NM_CHK={'sport':None,'tyre':None}
NM_STOP={'sport':0,'tyre':0}
def nm_jar(m):return STORE+'/%s/%s'%(m,NMOD[m]['jar'])
def nm_run(m):return AGENT_DIR+'/'+m
def nm_flagfile(m):return BASE+'/%s_native'%m
def sha_file(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        while True:
            b=f.read(1<<20)
            if not b:break
            h.update(b)
    return h.hexdigest()
def nm_hmi_ok(m):
    if NM_CHK[m] is None:
        ok=False;seen=''
        try:
            if m=='sport':
                for jar in sorted(set(j for j,_ in SPORT_HMI)):
                    if os.path.isfile(jar):
                        seen=sha_file(jar)
                        if (jar,seen) in SPORT_HMI:ok=True
            else:
                seen=sha_file('/vw/hmi/hmi_version');ok=seen in TYRE_HMI
        except Exception as e:log('%s hmi check: %r'%(m,e))
        NM_CHK[m]=ok
        log('%s: HMI %s %s'%(m,'OK' if ok else 'DIFFERENT - the mod will not be started',seen))
    return NM_CHK[m]
def nm_flag(m):
    v=rdtxt(nm_flagfile(m)).strip()
    if v in ('0','1'):return v=='1'
    old=NMOD[m]['old']
    if m=='sport' and (jload(old+'/state.json') or {}).get('disabled'):return False
    return rdtxt(old+'/enabled').strip()=='1'
def nm_set_flag(m,on):
    br.wfile(nm_flagfile(m),'1\n' if on else '0\n',0o600)
    old=NMOD[m]['old']
    if os.path.isfile(old+'/enabled'):   # the old worker must not start a second copy at the next boot
        try:
            with open(old+'/enabled','w') as f:f.write('0\n')
        except Exception as e:log('%s old enabled: %r'%(m,e))
def nm_migrate():
    """First start of this Toolbox: take over from the old installation (keep it switched on if it was)."""
    for m in ('sport','tyre'):
        try:
            if rdtxt(nm_flagfile(m)).strip() in ('0','1'):continue
            if os.path.isdir(NMOD[m]['old']):
                on=nm_flag(m);nm_set_flag(m,on);log('%s: taken over from the old installation, enabled=%s'%(m,on))
        except Exception as e:log('%s migrate: %r'%(m,e))
def nm_start(m):
    """(ok,msg). ok=True: the mod runs in the HMI now."""
    jn=NMOD[m]['jar'];run=nm_run(m)
    if not os.path.isfile(nm_jar(m)):return False,'%s is missing in the Toolbox (install the Toolbox again)'%jn
    if not nm_hmi_ok(m):return False,'a different HMI version than the one this mod was made for'
    d=live_dir(m)
    if d and not os.path.exists(d+'/cancel'):return True,'running (started by the old process)'
    who=CSTATE['who']
    if who is None or not alive(who):
        who=find_hmi();CSTATE['who']=who
    if not who:return False,'cannot see the radio HMI'
    if not os.path.isdir(AGENT_DIR):os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    if not os.path.isdir(run):os.mkdir(run,0o700)
    own(run,who,0o700)
    jar=run+'/'+jn
    with open(nm_jar(m),'rb') as f:data=f.read()
    if not os.path.isfile(jar) or os.path.getsize(jar)!=len(data):
        tmp=run+'/.jar.tmp'   # new inode: a jar already open in the running HMI is never overwritten
        with open(tmp,'wb') as f:f.write(data)
        os.rename(tmp,jar)
    own(jar,who,0o600)
    wait=NM_STOP[m]+2.5-time.time()
    if wait>0:time.sleep(wait)   # let a just-stopped mod finish its cleanup
    try:os.unlink(run+'/cancel')
    except OSError:pass
    r=color_request('modstart %s %s'%(m,run)).strip()
    log('%s native start -> %r'%(m,r[:120]))
    if r=='OK':return True,'ok'
    if 'bad mod' in r:return False,'restart'   # color.jar in this HMI is the old one
    return False,r[:80]
def nm_stop(m):
    NM_STOP[m]=time.time()
    for d in (nm_run(m),live_dir(m)):
        if d and os.path.isdir(d):
            try:br.wfile(d+'/cancel','stop\n',0o644)
            except Exception as e:log('%s cancel %s: %r'%(m,d,e))
    log('%s native stop'%m)
def nm_action(m,on):
    n=NMOD[m]
    if on and not os.path.isfile(nm_jar(m)):return 'Error: %s - file %s is missing in the Toolbox (install the Toolbox again).'%(n['name'],n['jar'])
    nm_set_flag(m,on)
    if not on:
        nm_stop(m)
        return '%s %s IMMEDIATELY (no radio restart).'%(n['name'],n['off'])
    ok,msg=nm_start(m)
    extra=' Karta pojawi sie w ciagu 1-2 s po wejsciu w widok Sport.' if m=='sport' else ''
    if ok:return '%s %s IMMEDIATELY (no radio restart).%s'%(n['name'],n['on'],extra)
    if msg=='restart':return '%s %s - it takes effect after a radio restart (the HMI memory still holds the old agent).'%(n['name'],n['on'])
    return 'Blad: %s - %s.'%(n['name'],msg)
# short names used elsewhere
def sport_jar():return nm_jar('sport')
def sport_flag():return nm_flag('sport')
SPORT_RUN=nm_run('sport')
SPORT_RT_OLD='425486e153122edf314ddc4c3a0403343f59741fdcda64f75c3962a2990cb1a4'
def sport_heal():
    """Sport Monitor 1.0.1 worker disabled itself for good after every ignition-off (HMI vanished = "crash").
    Patched runtime.py (author's permission; only a vanish within 240 s of the worker start counts as a crash) replaces the old one in place."""
    try:
        rt=SPORT+'/runtime.py';src=STORE+'/sport/runtime_patched.py'
        if not (os.path.isfile(rt) and os.path.isfile(src)):return
        with open(rt,'rb') as f:old=hashlib.sha256(f.read()).hexdigest()
        if old!=SPORT_RT_OLD:return
        with open(src,'rb') as f:data=f.read()
        new=hashlib.sha256(data).hexdigest()
        st=os.stat(rt);mode=stat.S_IMODE(st.st_mode)
        pj=jload(SPORT+'/payload.json') or {}
        pjst=os.stat(SPORT+'/payload.json');pm=stat.S_IMODE(pjst.st_mode)
        pj['runtime.py']=new
        br.wfile(rt,data,mode);os.chown(rt,st.st_uid,st.st_gid)
        br.wfile(SPORT+'/payload.json',json.dumps(pj,indent=2,sort_keys=True)+'\n',pm);os.chown(SPORT+'/payload.json',pjst.st_uid,pjst.st_gid)
        log('sport runtime.py patched (ignition-off no longer disables the mod)')
    except Exception as e:log('sport heal failed: %r'%e)
def color_restore(tag):
    """Puts the remembered screen colour back. True = done (or nothing to do)."""
    cc=rdtxt(BASE+'/color.txt').strip()
    if not cc or cc not in COLORS.values() or os.path.isfile(BASE+'/safemode'):return True
    try:
        res=color_request(cc)
        log('color restore (%s) %s -> %r'%(tag,cc,res[:160]))
        return not bad_reply(res)
    except Exception as e:
        log('color restore (%s) FAILED: %r'%(tag,e));return False
COLOR_FACTORY_SCREEN='#1E64FF'
def color_early():
    """Right after the HMI JVM is up (~3 s): attach the colour agent and send the remembered colour; True = the radio now shows a non-factory colour."""
    cc=rdtxt(BASE+'/color.txt').strip()
    if os.path.isfile(BASE+'/safemode'):return True
    if not cc or cc not in COLORS.values():
        if lang_active():return True
        try:color_request('ping',3)          # only to bring the agent in early: it reports the radio language (first start after the installation)
        except Exception:pass
        return lang_radio() is not None
    try:res=color_request(cc,3)
    except Exception as e:
        log('color early FAILED: %r'%e);return False
    m=re.search(r'(?:kolor ekranu|screen colour) (#[0-9A-Fa-f]{6})',res)
    ok=bool(m) and m.group(1).upper()!=COLOR_FACTORY_SCREEN and not bad_reply(res)
    log('color early %s -> %s'%(cc,'OK '+m.group(1) if ok else repr(res[:90])))
    return ok
def run():
    log('daemon start %s pid=%d lang=%s'%(VERSION,os.getpid(),LANG))
    la=lang_active()
    if la and la!=LANG:lang_reexec(la)
    try:prepare_dirs()
    except Exception as e:log('dirs: %r'%e)
    sport_heal()
    nm_migrate()
    t0=time.time();who=None;attached=False;counted=False;restored=False;menu_done=False;last_view=0;hmi_seen=None;sl_try=0;sl_tries=0;ce_done=False;ce_try=0;ce_n=0;lg_try=0
    while True:
        try:
            now=time.time()
            if now-lg_try>=2:
                lg_try=now
                lr=lang_radio()
                if lr and lr!=lang_active():
                    lang_apply(lr)
                    if not attached:lang_reexec(lr)
            if not ce_done and who and hmi_seen and now-hmi_seen>=3 and now-ce_try>=1.5 and not os.path.isfile(BASE+'/safemode'):
                if attached or now-hmi_seen>90 or ce_n>=40:ce_done=True
                else:
                    ce_try=time.time();ce_n+=1
                    if color_early():ce_done=True
            if not attached and now-t0<600:
                if who is None or not alive(who):
                    who=find_hmi();hmi_seen=now if who else None
                    if who:log('HMI found %r'%who)
                elif now-hmi_seen>=15:
                    # agents are attached early (they wait for the HMI services themselves); the crash-protection counter is still reset only after 60 s
                    attached=True
                    early=early_agents(who)
                    if early:
                        CSTATE['offroad']=(who['pid'],who['stamp'])
                        log('early start OK: %s already loaded by the JVM option - late attach skipped'%early)
                    else:
                        try:gemfix_attach(who)
                        except Exception as e:log('gemfix attach FAILED: %r'%e)
                        if os.path.isfile(BASE+'/offroad_enabled') and not os.path.isfile(BASE+'/safemode'):
                            try:offroad_attach(who)
                            except Exception as e:log('offroad attach FAILED: %r'%e)
                    for m in ('sport','tyre'):
                        if nm_flag(m) and not os.path.isfile(BASE+'/safemode'):
                            try:log('%s start at boot -> %r'%(m,nm_start(m)))
                            except Exception as e:log('%s start FAILED: %r'%(m,e))
                    color_restore('start')   # right after the attach (~16 s); repeated once at 35 s in case the HMI skin was still loading and overwrote it
            if attached and not restored and who and hmi_seen and now-hmi_seen>=35:
                restored=True
                color_restore('retry')
            if attached and not menu_done and who and hmi_seen and now-hmi_seen>=40 and not os.path.isfile(BASE+'/menu_disabled') and not os.path.isfile(BASE+'/safemode'):
                menu_done=True
                try:log('menu auto start -> %r'%dev_run('moi3dev.Menu')[:160])
                except Exception as e:log('menu auto start FAILED: %r'%e)
            if not counted and who and hmi_seen and now-hmi_seen>=60 and alive(who):
                counted=True;br.wfile(BASE+'/bootcount','0\n');log('boot OK - boot counter reset')
                try:
                    if os.path.isdir(FASTDIR):br.wfile(FASTDIR+'/tries','0\n',0o666)
                except Exception as e:log('tries reset: %r'%e)
            if hmi_seen and now-hmi_seen>=45 and now-sl_try>=15 and os.path.isfile(BASE+'/sl_update'):
                sl_try=now
                try:
                    var=rdtxt(BASE+'/sl_update').strip()
                    if var not in ('LITE','FULL'):os.unlink(BASE+'/sl_update')
                    elif os.path.isdir('/data/smartlink') and os.listdir('/data/smartlink'):os.unlink(BASE+'/sl_update');log('sl_update: already installed - done')
                    elif usb_install_root():
                        sl_tries+=1
                        ok,msg=smartlink_run('install' if var=='LITE' else 'full',usb_install_root())
                        log('sl_update install %s -> %s %s'%(var,ok,msg[:200]))
                        if ok:os.unlink(BASE+'/sl_update');reboot_later()
                        elif sl_tries>=3:os.unlink(BASE+'/sl_update')
                except Exception as e:log('sl_update: %r'%e)
            for n in sorted(os.listdir(REQ)):
                if n not in ACTIONS:
                    try:os.unlink(os.path.join(REQ,n))
                    except OSError:pass
                    continue
                try:res=handle(n)
                except Exception as e:res='Error: %r'%e
                log('request %s -> %s'%(n,res))
                put_view('result_%s.txt'%n,res);put_view('last.txt','%s  %s'%(time.strftime('%H:%M:%S'),res))
                try:os.unlink(os.path.join(REQ,n))
                except OSError:pass
            ui_bridge()
            if now-last_view>=2:
                last_view=now;lv=gps_live();ui_bridge(True)
                put_view('gps_line.txt',gps_line(lv));put_view('gps.txt',gps_view(lv));put_view('status.txt',status_view())
            time.sleep(0.5)
        except Exception as e:
            log('loop: %r'%e);time.sleep(3)
# ---------------------------------------------------------------- GEM screen on /vw
def vw_rw(fn):
    c,o=br.run(['/bin/mount','-o','remount,rw','/vw'],30)
    if c!=0:raise ValueError('remount /vw rw failed: %r'%o)
    try:fn()
    finally:
        os.system('sync');br.run(['/bin/mount','-o','remount,ro','/vw'],30)
def esd_install(src,rep):
    def go():
        tmp=os.path.join(os.path.dirname(ESD),'.MIB3_Toolbox.tmp')
        shutil.copyfile(src,tmp);os.chmod(tmp,0o644);os.rename(tmp,ESD)
        for old in OLD_ESDS:                       # screen name of earlier versions
            if os.path.exists(old):os.unlink(old);rep.append('removed old '+old)
    vw_rw(go);rep.append('ESD=%s'%ESD)
def esd_remove(rep):
    present=[p for p in (ESD,)+OLD_ESDS if os.path.exists(p)]
    if present:
        def go():
            for p in present:os.unlink(p);rep.append('removed '+p)
        vw_rw(go)
# ---------------------------------------------------------------- USB modes
def install(usb):
    rep=['MOI3 Mod Center %s install'%VERSION]
    try:
        if os.path.islink(BASE):raise ValueError('symlink at '+BASE)
        if not os.path.isdir(BASE):os.mkdir(BASE,0o711)
        src=os.path.join(usb,'modcenter')
        for n in ('modcenter.py','modcenter_en.py','bridge.py','gemfix.jar','color.jar','carscan.jar','uiscan.jar','offroad.jar','devexplore.jar','boot.jar'):
            shutil.copyfile(os.path.join(src,n),BASE+'/.'+n+'.tmp');os.chmod(BASE+'/.'+n+'.tmp',0o600);os.rename(BASE+'/.'+n+'.tmp',BASE+'/'+n)
        for n in SCRIPTS+tuple('en_'+x for x in SCRIPTS):   # Polish scripts and their English twins (the English GEM screen points to en_*.sh)
            shutil.copyfile(os.path.join(src,n),BASE+'/.'+n+'.tmp');os.chmod(BASE+'/.'+n+'.tmp',0o755);os.rename(BASE+'/.'+n+'.tmp',BASE+'/'+n)
        for n,d in (('MIB3_Toolbox.esd','esd_pl'),('MIB3_Toolbox_en.esd','esd_en')):   # both GEM screens are kept; the daemon puts the one for the radio language on /vw
            shutil.copyfile(os.path.join(src,n),BASE+'/.'+d+'.tmp');os.chmod(BASE+'/.'+d+'.tmp',0o644);os.rename(BASE+'/.'+d+'.tmp',BASE+'/'+d)
        st=os.path.join(usb,'modcenter-store')
        if os.path.isdir(st):
            for sub in ('gnss','climate','sport','tyre'):
                dst=STORE+'/'+sub
                if not os.path.isdir(dst):os.makedirs(dst,0o700)
                for n in os.listdir(os.path.join(st,sub)):
                    if not os.path.isfile(os.path.join(st,sub,n)) or n.startswith('.'):continue
                    shutil.copyfile(os.path.join(st,sub,n),dst+'/.'+n+'.tmp');os.chmod(dst+'/.'+n+'.tmp',0o600);os.rename(dst+'/.'+n+'.tmp',dst+'/'+n)
            rep.append('mod packages stored')
        sl=os.path.join(usb,'smartlink-store')
        if os.path.isdir(sl):
            if not os.path.isdir(SLDIR):os.mkdir(SLDIR,0o700)
            for n in ('install.pkg','remove.pkg','full.pkg'):
                shutil.copyfile(os.path.join(sl,n),SLDIR+'/.'+n+'.tmp');os.chmod(SLDIR+'/.'+n+'.tmp',0o600);os.rename(SLDIR+'/.'+n+'.tmp',SLDIR+'/'+n)
            rep.append('SmartLink packages stored')
        for d in (REQ,VIEW):
            if not os.path.isdir(d):os.mkdir(d)
        br.wfile(BASE+'/bootcount','0\n')
        la=(br.txt(BASE+'/lang_active',64) if os.path.isfile(BASE+'/lang_active') else '').strip()
        if la!='en':la='pl'      # language not known yet (first install): Polish GEM until the daemon reads the radio language
        if la=='en':br.wfile(BASE+'/lang.en','en\n')
        elif os.path.exists(BASE+'/lang.en'):os.unlink(BASE+'/lang.en')
        try:os.unlink(BASE+'/safemode')
        except OSError:pass
        hook=None
        for h in HOOKS:
            if os.path.isfile(h) and not os.path.islink(h) and br.rd(h,1<<20).count(b'# BEGIN MOI3-GNSS-BRIDGE\n')==1:hook=h;break
        if not hook:hook=br.pick_hook(rep)
        if not hook:raise ValueError('no suitable root boot script found')
        for h in HOOKS:                                  # only one copy of our block, in the chosen hook
            if h!=hook and os.path.isfile(h):
                raw=br.rd(h,1<<20);base=strip_block(raw)
                if base!=raw:
                    with br.AppRW():br.atomic_replace(h,base)
        raw=br.rd(hook,1<<20);new=with_block(raw)
        if new!=raw:
            with br.AppRW():br.atomic_replace(hook,new)
        rep.append('HOOK=%s'%hook)
        esd_install(os.path.join(src,'MIB3_Toolbox_en.esd' if la=='en' else 'MIB3_Toolbox.esd'),rep)
        rep.append('RESULT=OK')
    except Exception as e:rep.append('RESULT=FAILED: %r'%e)
    br.wfile(os.path.join(usb,'MODCENTER-INSTALL.txt'),'\n'.join(rep)+'\n',0o644)
def remove(usb):
    rep=['MOI3 Mod Center removal']
    try:
        changed=[]
        for h in HOOKS:
            if os.path.isfile(h):
                raw=br.rd(h,1<<20);base=strip_block(raw)
                if base!=raw:
                    with br.AppRW():br.atomic_replace(h,base)
                    changed.append(h)
        esd_remove(rep)
        if os.path.isdir(BASE) and not os.path.islink(BASE):shutil.rmtree(BASE)
        rep.append('cleaned hooks: %s'%changed);rep.append('RESULT=OK - the mods themselves stay installed')
    except Exception as e:rep.append('RESULT=FAILED: %r'%e)
    br.wfile(os.path.join(usb,'MODCENTER-REMOVE.txt'),'\n'.join(rep)+'\n',0o644)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='run':run()
    elif mode=='install':install(sys.argv[2])
    elif mode=='remove':remove(sys.argv[2])
