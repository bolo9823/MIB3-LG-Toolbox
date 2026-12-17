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
VERSION='2.8.8'
LANG='pl'   # 'en' in the English build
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
 'climate_install':('climate/Climate.pkg','4993b91d55867a5c1177576db1cf61ae5834aea7f2f9bba867ba7776129a3bec','permanent','climate/bootstrap.py'),
 'climate_remove': ('climate/remove.pkg', '66c68caa61c41579b89f36d7f4052e96a3d27c4e221e23e6d48be793be96f962','remove','climate/bootstrap.py'),
 'sport_install':  ('sport/ExtendedSportMonitor.pkg','25091a4b2d5f87bad474921c972e2b29fdde2f486d0b7f294c4c114188a42a6b','permanent','sport/bootstrap.py'),
 'sport_remove':   ('sport/ExtendedSportMonitor.pkg','25091a4b2d5f87bad474921c972e2b29fdde2f486d0b7f294c4c114188a42a6b','remove','sport/bootstrap.py')}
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
SCRIPTS=('offroad_on.sh','offroad_off.sh','offroad_icon_next.sh','offroad_icon_prev.sh','info_offroad.sh','uiscan.sh','car_probe.sh','car_send.sh','info_car.sh','carscan.sh','carscan_save.sh','aa_region.sh','aa_read.sh','info_aa.sh','color_purple.sh','color_magenta.sh','color_pink.sh','color_red.sh','color_orange.sh','color_yellow.sh','color_lime.sh','color_green.sh','color_sky.sh','color_lavender.sh','color_white.sh','color_factory.sh','color_info.sh','info_color.sh','status.sh','gps.sh','gps_live.sh','gps_on.sh','gps_off.sh','climate_on.sh','climate_off.sh','sport_on.sh','sport_off.sh','smartlink_on.sh','smartlink_full.sh','smartlink_off.sh','gps_install.sh','gps_remove.sh','gps_test_nospeed.sh','gps_test_off.sh','tyre_on.sh','tyre_off.sh','tyre_install.sh','tyre_remove.sh','info_tyre.sh','climate_install.sh','climate_remove.sh','sport_install.sh','sport_remove.sh','info_gps.sh','info_climate.sh','info_sport.sh','info_smartlink.sh','logs.sh','safe_off.sh','reboot.sh','do_reboot.sh')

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
def yn(b):return 'TAK' if b else 'NIE'
def unit_active(unit):
    c,o=br.run(['/bin/systemctl','is-active',unit],5)
    return (o if isinstance(o,str) else o.decode('ascii','replace')).strip()=='active'
SYS={'GP':'GPS','GL':'GLO','GA':'GAL','GB':'BDS','BD':'BDS','GN':'GNS','GQ':'QZS'}
def gps_live():
    lv=jload('/run/moi3-gnss/live.json')
    if lv and time.time()-lv.get('t',0)>15:lv=dict(stale=True)
    return lv
def fixname(lv):
    if not lv.get('valid'):return 'brak fixa'
    return {3:'3D',2:'2D'}.get(lv.get('mode'),'fix')
def fmt_acc(lv):
    h=lv.get('hacc')
    if h is not None:return '+-%.1f m'%h
    if lv.get('hdop') is not None:return 'HDOP %.1f'%lv['hdop']
    return '-'
def gps_line(lv):
    t=time.strftime('%H:%M:%S')
    if not os.path.isfile(GNSS+'/bridge.py'):return t+'  most GPS nie jest zainstalowany'
    if not lv:return t+'  brak danych z mostu GPS (wylaczony?)'
    if lv.get('stale'):return t+'  most GPS nie odpowiada'
    if not lv.get('receiver'):return t+'  odbiornik u-blox niepodlaczony'
    sats=lv.get('sats') or []
    strong=len([s for s in sats if (s.get('snr') or 0)>0])
    sp=lv.get('speed_kmh')
    return '%s  %-9s uzywa %d sat, widzi %d (z sygnalem %d)  %s  %s'%(t,fixname(lv),lv.get('used') or 0,len(sats),strong,fmt_acc(lv),'' if sp is None else '%d km/h'%sp)
def gps_view(lv):
    out=['GPS na USB - co widzi odbiornik   (%s)'%time.strftime('%H:%M:%S')]
    if not os.path.isfile(GNSS+'/bridge.py'):return '\n'.join(out+['Most GPS nie jest zainstalowany.'])
    if not os.path.isfile(GNSS+'/enabled'):out.append('Most GPS jest WYLACZONY (przycisk GPS na USB: WLACZ).')
    if not lv:return '\n'.join(out+['Brak danych - most nie dziala albo jeszcze startuje.'])
    if lv.get('stale'):return '\n'.join(out+['Most GPS nie odpowiada (dane starsze niz 15 s).'])
    if not lv.get('receiver'):return '\n'.join(out+['Odbiornik u-blox niepodlaczony (sprawdz USB / hub).'])
    out.append('Fix: %s   satelity w rozwiazaniu: %d   dokladnosc: %s'%(fixname(lv),lv.get('used') or 0,fmt_acc(lv)))
    if lv.get('lat') is not None and lv.get('lon') is not None:
        out.append('Pozycja: %.5f %s  %.5f %s   wys. %s m'%(abs(lv['lat']),'N' if lv['lat']>=0 else 'S',abs(lv['lon']),'E' if lv['lon']>=0 else 'W','-' if lv.get('alt') is None else '%.0f'%lv['alt']))
    out.append('Predkosc: %s   kurs: %s   HDOP: %s'%('-' if lv.get('speed_kmh') is None else '%d km/h'%lv['speed_kmh'],'-' if lv.get('course') is None else '%.0f'%lv['course'],'-' if lv.get('hdop') is None else '%.1f'%lv['hdop']))
    out.append('Do nawigacji: %s (wyslano %s pozycji)%s'%(yn(lv.get('sending')),lv.get('sent',0),'' if lv.get('locked') else ' - czeka na pewny fix'))
    if lv.get('tune'):out.append('USTAWIENIA TESTOWE: %s'%json.dumps(lv.get('tune')))
    sats=sorted(lv.get('sats') or [],key=lambda s:-(s.get('snr') or 0))
    out.append('')
    out.append('SYS  PRN  ELEW  AZYM  SYGNAL')
    for s in sats[:24]:
        snr=s.get('snr')
        bar='#'*int((snr or 0)/4)
        out.append('%-4s %3d  %4s  %4s  %s %-12s %s'%(SYS.get(s.get('sys'),s.get('sys')),s.get('prn',0),'-' if s.get('el') is None else '%d'%s['el'],'-' if s.get('az') is None else '%03d'%s['az'],
                   ' --' if snr is None else '%2ddB'%snr,bar,'<- uzywany' if s.get('used') else ''))
    if not sats:out.append('(odbiornik nie widzi jeszcze zadnego satelity)')
    return '\n'.join(out)
def gemfix_state():
    t=rdtxt(AGENT_DIR+'/gemfix.log')
    if 'PATCHED' in t or 'REDEFINED' in t:return 'OK'
    if 'differs' in t:return 'inny GEM.jar - przyciski skryptow nie dzialaja'
    if 'transformer installed' in t:return 'gotowy (aktywny po otwarciu GEM)'
    return 'nie zaladowany'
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
TB={'climate':'3.7','sport':'1.0.1','tyre':'1.0.6','smartlink':'1.0.2','gps':'1.2.1'}   # versions shipped in this Toolbox
def vtuple(v):
    try:return tuple(int(x) for x in re.findall(r'\d+',v))
    except Exception:return ()
def tb_note(kind,v):
    have,ship=vtuple(v),vtuple(TB[kind])
    if not have or not ship:return v
    if have<ship:return '%s - DOSTEPNA AKTUALIZACJA do %s (USUN, potem ZAINSTALUJ)'%(v,TB[kind]) if kind!='gps' else '%s - DOSTEPNA AKTUALIZACJA do %s (Instalacja_i_testy > ZAINSTALUJ)'%(v,TB[kind])
    if have>ship:return '%s (nowsza niz w Toolboxie: %s)'%(v,TB[kind])
    return v+' (aktualna)'
def sport_version():
    m=re.search(r"^VERSION='([^']+)'",rdtxt(SPORT+'/runtime.py',65536),re.M)
    if m:return tb_note('sport',m.group(1))
    return '? (nie mozna odczytac)'
def tyre_version():
    rel=(jload(TYRE+'/state.json') or {}).get('release','')
    m=re.match(r'^hmi-tyretemp-(.+)$',rel or '')
    return tb_note('tyre',m.group(1)) if m else '? (nie mozna odczytac)'
SL_FP={'846a57c4a4c2a956163f8e70fed21c917e6dd396c215dc095eea6602d05394fd':('1.0.2','LITE'),
       '0d5de1ac197ca131432b980370df0324f83bca4245fb3201204cc16cf2ae19d2':('1.0.2','pelna'),
       '5ba4aba87bc3dce88e26276d7ca53b0e88f77d0151fc98b0ca80c27a30cf5872':('1.0.1','LITE')}
def smartlink_version():
    try:
        with open('/data/smartlink/carplay/carplay_settings.py','rb') as f:h=hashlib.sha256(f.read()).hexdigest()
    except Exception:return '?'
    v=SL_FP.get(h)
    return '%s %s'%(tb_note('smartlink',v[0]),v[1]) if v else 'nieznana (inna niz 1.0.1/1.0.2)'
CLIMATE_JARS={'22060480cb7a5cbafd69244bd38633373297f0c1d657fc1dd3519384668ff33f':'3.7','58636866715e7bbcebc5b125b8b43df0256b14059d16faa090719abd0f0f00c7':'3.6',
 '99eb2ee644f7015effaacb7c1f3185d7fccfd2c4bc98fa104b80a6a4de789a27':'3.5','1efcedadee672a215e067a7de32e65c1d08143ead856b0be49c7565f61e4137d':'3.4',
 '8b5c384fbbd84954e5d094a778e0cc338f8ada341145fc6b9c9c8659d47bea8f':'3.3','1676b6da8c7162f87875dd381268ff2e6e003dbe5035c4baf0c6cb23d5231ff5':'3.2',
 'f123985bab231c29d8ca0b6d5baae5ea8b4fd2c0629e576491d8996a09b0d621':'3.1','22fb139e74c944900dd6545ad6bfe43ca2df7990e15a24c85236a11a231f88fc':'3.0',
 '929dbe89e2b2cde58e09bed29e082cad4e0e921a76b13481cb2763112c972c67':'1.0'}
def climate_version():
    try:
        with open(CLIMATE+'/app/climate.jar','rb') as f:h=hashlib.sha256(f.read()).hexdigest()
    except Exception:return '?'
    v=CLIMATE_JARS.get(h)
    return tb_note('climate',v) if v else 'nieznana (inna wersja niz z Toolboxa; Toolbox ma %s)'%TB['climate']
CNAMES={'color_purple':'fioletowy','color_magenta':'purpurowy','color_pink':'rozowy (VW)','color_red':'czerwony (VW)','color_orange':'pomaranczowy (VW)',
        'color_yellow':'zolty (VW)','color_lime':'limonkowy (VW)','color_green':'zielony (VW)','color_sky':'blekitny (VW)','color_lavender':'lawendowy (VW)','color_white':'bialy'}
def status_view():
    out=['MIB3 Toolbox - zainstalowana wersja: %s'%VERSION,'Stan na: %s'%time.strftime('%Y-%m-%d %H:%M:%S')]
    safe=os.path.isfile(BASE+'/safemode')
    out.append('Tryb awaryjny: %s'%('TAK - mody wylaczone po kilku nieudanych startach' if safe else 'NIE'))
    out.append('Poprawka GEM: %s'%gemfix_state())
    out.append('')
    out.append('--- GPS na USB')
    if os.path.isfile(GNSS+'/bridge.py'):
        ver=re.search(r"VERSION='([^']+)'",rdtxt(GNSS+'/bridge.py',4096));lv=gps_live()
        out.append('Most %s   wlaczony: %s   dziala: %s'%(tb_note('gps',ver.group(1)) if ver else '?',yn(os.path.isfile(GNSS+'/enabled')),yn(unit_active('moi3-gnss-bridge'))))
        out.append(gps_line(lv)[10:])
    else:out.append('nie zainstalowany (GPS_na_USB -> ZAINSTALUJ)')
    out.append('')
    out.append('--- Klimatyzacja (dwie strefy, fotele, okienka; na bazie moda Jamesa111223)')
    if os.path.isfile(CLIMATE+'/app/climate.jar'):
        en=rdtxt(CLIMATE+'/enabled',8).strip()=='1'
        st=jload('/run/moi3-hmi-climate/status.json') or {}
        out.append('Wersja: %s'%climate_version())
        out.append('Wlaczony: %s   stan: %s'%(yn(en),st.get('status','-')))
    else:out.append('nie zainstalowany (Klimatyzacja -> ZAINSTALUJ)')
    out.append('')
    out.append('--- Extended Sport Monitor (autor James111223)')
    if os.path.isdir(SPORT) and (glob.glob(SPORT+'/*.jar') or glob.glob(SPORT+'/*/*.jar') or os.path.isfile(SPORT+'/enabled')):
        en=rdtxt(SPORT+'/enabled',8).strip()=='1'
        rt=jload(SPORT+'/runtime.json') or {}
        out.append('Wersja: %s'%sport_version())
        out.append('Wlaczony: %s   stan: %s'%(yn(en),rt.get('status','-')))
    else:out.append('nie zainstalowany (Sport_Monitor -> ZAINSTALUJ)')
    out.append('')
    out.append('--- Temperatura opon (TPMS, autor James111223)')
    if os.path.isfile(TYRE+'/enabled'):
        en=rdtxt(TYRE+'/enabled',8).strip()=='1'
        st=jload('/run/moi3-hmi-tyretemp/status.json') or {}
        out.append('Wersja: %s'%tyre_version())
        out.append('Wlaczony: %s   stan: %s'%(yn(en),st.get('status','-')))
    else:out.append('nie zainstalowany (Temperatura_opon -> ZAINSTALUJ)')
    out.append('')
    out.append('--- CarPlay / Android Auto (SmartLink, autor James111223)')
    if os.path.isdir('/data/smartlink'):
        cp,aa=smartlink_procs()
        out.append('Zainstalowany: TAK, wersja %s'%smartlink_version())
        out.append('CarPlay (multitouch, kontakty): %s'%('dziala' if cp else 'nie dziala / czeka na telefon'))
        out.append('Android Auto (pelny ekran):     %s'%('dziala' if aa else 'nie dziala / czeka na telefon'))
        out.append('Ustawienia: menu App-Connect w radiu.')
    elif os.path.isfile(SLDIR+'/install.pkg'):out.append('nie zainstalowany (CarPlay_AA -> ZAINSTALUJ LITE albo PELNA, potrzebny pendrive)')
    else:out.append('nie zainstalowany')
    out.append('')
    out.append('--- Zakladka Offroad (prototyp)')
    out.append(offroad_state())
    out.append('')
    out.append('--- Kolor ekranu')
    cc=rdtxt(BASE+'/color.txt').strip()
    out.append('Zapamietany: %s'%(([CNAMES.get(k,k) for k,v in COLORS.items() if v==cc] or [cc])[0] if cc else 'fabryczny niebieski'))
    out.append('')
    out.append('--- Android Auto bezprzewodowo (region)')
    out.append('Aktywowano: %s'%(time.strftime('%Y-%m-%d %H:%M',time.localtime(os.path.getmtime(BASE+'/aa_region_after.txt'))) if os.path.isfile(BASE+'/aa_region_after.txt') else 'NIE (z Toolboxa)'))
    last=rdtxt(VIEW+'/last.txt').strip()
    if last:out+=['','--- Ostatnie polecenie',last]
    return '\n'.join(out)
# ---------------------------------------------------------------- requests from the GEM buttons
def start_bridge():
    if unit_active('moi3-gnss-bridge'):return 'juz dziala'
    c,o=br.run(['/usr/bin/systemd-run','--quiet','--no-block','--unit=moi3-gnss-bridge','--property=Type=simple','/usr/bin/python2.7','-B',GNSS+'/bridge.py','run'],10)
    return 'uruchomiony' if c==0 else 'start nieudany: %s'%o
def usb_target():
    for l in rdtxt('/proc/mounts').splitlines():
        p=l.split()
        if len(p)>3 and p[2] in ('vfat','exfat','texfat','ntfs','fuseblk','msdos') and (p[1].startswith('/tmp/USB/') or p[1].startswith('/media/') or p[1].startswith('/run/media/')) and 'rw' in p[3].split(','):
            return p[1]
    return None
def collect_logs():
    usb=usb_target()
    if not usb:return 'Nie znaleziono pendrive (FAT32/exFAT). Wloz pendrive i sprobuj ponownie.'
    out=os.path.join(usb,'MOI3-LOGS-'+time.strftime('%Y%m%d-%H%M%S'));os.mkdir(out)
    n=0
    files=[BASE+'/reboot.log',GNSS+'/bridge.log',GNSS+'/bridge.log.1',GNSS+'/status.json',GNSS+'/aid.json','/run/moi3-gnss/live.json',
           '/run/moi3-hmi-climate/status.json',CLIMATE+'/state.json',CLIMATE+'/enabled',
           BASE+'/modcenter.log',BASE+'/modcenter.log.1',AGENT_DIR+'/gemfix.log',AGENT_DIR+'/color.log',AGENT_DIR+'/offroad.log',AGENT_DIR+'/carscan_summary.txt',AGENT_DIR+'/carscan.log',BASE+'/aa_region_before.txt',BASE+'/aa_region_after.txt',BASE+'/bootcount',BASE+'/safemode']
    files+=[SPORT+'/runtime.json',SPORT+'/state.json',SPORT+'/enabled']+glob.glob(SPORT+'/*.log')
    files+=[TYRE+'/state.json',TYRE+'/enabled','/run/moi3-hmi-tyretemp/status.json']+glob.glob(TYRE+'/*.log')
    files+=glob.glob('/data/smartlink/*/*.json')+glob.glob('/run/smartlink/*/*.json')+glob.glob('/run/smartlink/*/*.log')+glob.glob('/data/smartlink/*/*.log')
    files+=glob.glob(CLIMATE+'/*.log')
    for f in files:
        try:
            if os.path.isfile(f) and not os.path.islink(f) and os.path.getsize(f)<4*1024*1024:
                shutil.copyfile(f,os.path.join(out,f.strip('/').replace('/','_')));n+=1
        except Exception as e:log('log copy %s: %r'%(f,e))
    for name,text in (('status.txt',status_view()),('gps.txt',gps_view(gps_live()))):
        with open(os.path.join(out,name),'w') as fh:fh.write(text+'\n')
    c,o=br.run(['/bin/sh','-c','journalctl -b --no-pager -n 20000 -o short-monotonic 2>&1 | grep -iE "MOI3|CLIMATE|SMARTLINK|GNSS|reboot|shutdown|Exception" | tail -n 2000'],25)
    with open(os.path.join(out,'journal.txt'),'w') as fh:fh.write(o if isinstance(o,str) else o.decode('utf-8','replace'))
    os.system('sync')
    return 'Zapisano %d plikow do %s'%(n+3,out)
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
    if not os.path.isfile(pkg):return False,'Brak zapisanej paczki SmartLink (%s) - wgraj Mod Center ponownie.'%name
    with open(pkg,'rb') as f:raw=f.read()
    if hashlib.sha256(raw).hexdigest()!=want:return False,'Zapisana paczka SmartLink jest uszkodzona.'
    out=SLDIR+'/result'
    if os.path.isdir(out):shutil.rmtree(out)
    os.mkdir(out,0o700)
    root=tempfile.mkdtemp(prefix='smartlink-modcenter-',dir='/run');os.chmod(root,0o700)
    try:
        import io
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            index=json.loads(z.read('manifest.json'))
            files=index['files']
            if set(z.namelist())!=set(files)|set(('manifest.json',)):return False,'Paczka SmartLink: niezgodna zawartosc.'
            for n,h in files.items():
                if '\\' in n or n.startswith('/') or any(p in ('','..','.') for p in n.split('/')):return False,'Paczka SmartLink: zla sciezka.'
                data=z.read(n)
                if hashlib.sha256(data).hexdigest()!=h:return False,'Paczka SmartLink: zla suma kontrolna.'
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
    if not (os.path.isfile(pkg) and os.path.isfile(boot)):return False,'Brak zapisanej paczki - wgraj Mod Center ponownie.'
    with open(pkg,'rb') as f:
        if hashlib.sha256(f.read()).hexdigest()!=want:return False,'Zapisana paczka jest uszkodzona.'
    usb=usb_install_root()
    if not usb:return False,'Potrzebny pendrive (FAT32) w porcie USB radia - wloz dowolny pendrive i nacisnij jeszcze raz.'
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
        msg='Ten mod dziala tylko na ekranie 9.2" - na ekranie 8" nie zostanie zainstalowany.'
    return rc==0,(msg or 'rc=%s'%rc).strip()
def gnss_tool(mode):
    src=STORE+'/gnss/bridge.py'
    if not os.path.isfile(src):return False,'Brak zapisanego mostu GPS - wgraj Mod Center ponownie.'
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
def color_request(cmd):
    who=CSTATE['who']
    if who is None or not alive(who):
        who=find_hmi();CSTATE['who']=who
    if not who:return 'Nie widze HMI radia - sprobuj za chwile.'
    key=(who['pid'],who['stamp'])
    if not os.path.isdir(AGENT_DIR):
        os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    res=AGENT_DIR+'/color.res'
    try:os.unlink(res)
    except OSError:pass
    br.wfile(AGENT_DIR+'/color.req',cmd);own(AGENT_DIR+'/color.req',who,0o600)
    if CSTATE['key']!=key:
        jar=AGENT_DIR+'/color.jar';shutil.copyfile(BASE+'/color.jar',jar);own(jar,who,0o600)
        log('color attach reply %r'%attach(who,jar,AGENT_DIR,DURATION));CSTATE['key']=key
    until=time.time()+12
    while time.time()<until:
        if os.path.exists(res):
            time.sleep(0.1);return rdtxt(res)
        time.sleep(0.2)
    return 'Brak odpowiedzi od radia (kolor).\n'+color_info()
def color_info():
    t=rdtxt(AGENT_DIR+'/color.log') or '(brak - kolor nie byl jeszcze zmieniany od restartu)'
    saved=rdtxt(BASE+'/color.txt').strip() or 'fabryczny'
    return 'Zapamietany kolor: '+saved+'\nKolor ekranu - ostatnie wpisy:\n'+'\n'.join(t.strip().splitlines()[-8:])
# ---------------------------------------------------------------- wireless Android Auto region (patch by another author)
AA_KSEND=['/lge/app_ro/bin/ksend','-s','0x0000000000200000','-d','0x1000000000000000','-b',
          '0x01 0x90 0x04 0x0f 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00']
def sysinfo():
    c,o=br.run(['/bin/sh','/lge/app_ro/bin/disp_sysinfo.sh'],25);return o or ''
def aa_snapshot(folder,tag):
    """Read-only: what the radio itself reports (same scripts as the author's USB package) + ksend help."""
    out={}
    for name,argv in (('sysinfo',['/bin/sh','/lge/app_ro/bin/disp_sysinfo.sh']),('version',['/bin/sh','/lge/app_ro/bin/get_version_info.sh'])):
        c,o=br.run(argv,25);out[name]=o or '';br.wfile(os.path.join(folder,'%s_%s.txt'%(tag,name)),o or '(brak, rc=%s)'%c,0o644)
    return out
def aa_folder(kind):
    usb=usb_target()
    if not usb:return None
    f=os.path.join(usb,'MIB3-TOOLBOX-AA-REGION',time.strftime('%Y%m%d-%H%M%S')+'-'+kind)
    os.makedirs(f);return f
def aa_read():
    f=aa_folder('ODCZYT')
    if not f:return 'Wloz pendrive (FAT32) do portu USB i nacisnij jeszcze raz.'
    aa_snapshot(f,'teraz')
    c,o=br.run([AA_KSEND[0],'-h'],5);br.wfile(os.path.join(f,'ksend_help.txt'),o or '',0o644)
    os.system('sync')
    return 'Zapisano (nic nie zmieniono):\n%s'%f
def aa_region():
    if not os.path.isfile(AA_KSEND[0]):return 'Brak programu ksend w radiu - nic nie zrobiono.'
    f=aa_folder('AKTYWACJA')
    if not f:return 'Wloz pendrive (FAT32) do portu USB - przed zmiana zapisuje na nim kopie stanu radia. Nic nie zmieniono.'
    before=aa_snapshot(f,'1_przed')
    br.wfile(BASE+'/aa_region_before.txt',before['sysinfo']+'\n'+before['version'])
    try:
        os.system('sync');chk=open(os.path.join(f,'1_przed_sysinfo.txt')).read()
        if chk!=(before['sysinfo'] or chk):raise IOError('verify')
    except Exception as e:return 'Nie udalo sie zapisac kopii na pendrive (%r). Nic nie zmieniono.'%e
    c,o=br.run(AA_KSEND,15);o=(o or '').strip()
    log('aa_region ksend rc=%s out=%r'%(c,o[:500]))
    br.wfile(os.path.join(f,'2_ksend.txt'),'polecenie: %s\nrc: %s\nodpowiedz:\n%s\n'%(' '.join(AA_KSEND),c,o),0o644)
    os.system('sync');time.sleep(1)
    after=aa_snapshot(f,'3_po')
    br.wfile(BASE+'/aa_region_after.txt',after['sysinfo']+'\n'+after['version'])
    b=set((before['sysinfo']+before['version']).splitlines())
    diff=[l.strip() for l in (after['sysinfo']+after['version']).splitlines() if l not in b and l.strip()][:8]
    br.wfile(os.path.join(f,'4_roznice.txt'),'\n'.join(diff) or 'brak widocznych roznic',0o644);os.system('sync')
    if c!=0:return 'ksend zakonczyl sie bledem (%s) - nie restartuje.\nKopia: %s\n%s'%(c,f,o[-300:])
    reboot_later(8)
    return ('Region zmieniony (ksend OK). Kopia na pendrive:\n%s\nRestart radia za 8 s...\nZmiany: %s')%(f,'; '.join(diff) or 'brak widocznych')
# ---------------------------------------------------------------- car data scanner (read-only, for the offroad page)
SCAN_SECONDS=600
def carscan_start():
    who=CSTATE['who']
    if who is None or not alive(who):who=find_hmi();CSTATE['who']=who
    if not who:return 'Nie widze HMI radia - sprobuj za chwile.'
    t=rdtxt(AGENT_DIR+'/carscan.log')
    lines=[l for l in t.splitlines() if 'scan start' in l or 'scan end' in l]
    if lines and 'scan start' in lines[-1] and CSTATE.get('scan')==(who['pid'],who['stamp']):return 'Skan juz trwa. Wynik: przycisk "Zapisz skan na pendrive".'
    if not os.path.isdir(AGENT_DIR):os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    jar=AGENT_DIR+'/carscan.jar';shutil.copyfile(BASE+'/carscan.jar',jar);own(jar,who,0o600)
    log('carscan attach reply %r'%attach(who,jar,AGENT_DIR,SCAN_SECONDS));CSTATE['scan']=(who['pid'],who['stamp'])
    return 'Skan danych auta START (10 minut, tylko odczyt - nic nie jest wysylane do auta).\nW tym czasie: odpal silnik, pokrec kierownica, wlacz swiatla, wrzuc wsteczny, przejedz sie kawalek. Potem "Zapisz skan na pendrive".'
def uiscan_start():
    who=CSTATE['who']
    if who is None or not alive(who):who=find_hmi();CSTATE['who']=who
    if not who:return 'Nie widze HMI radia - sprobuj za chwile.'
    if not os.path.isdir(AGENT_DIR):os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    for f in glob.glob(AGENT_DIR+'/uiscan_*.txt'):
        try:os.unlink(f)
        except OSError:pass
    jar=AGENT_DIR+'/uiscan.jar';shutil.copyfile(BASE+'/uiscan.jar',jar);own(jar,who,0o600)
    log('uiscan attach reply %r'%attach(who,jar,AGENT_DIR,300))
    return 'Skaner ekranow START (5 minut, tylko odczyt).\nWyjdz z GEM i przejdz po ekranach: menu Pojazd > Dane jazdy,\nzakladki Wybor / Sport (obie strony strzalkami) / Ustawienia,\npotem kilka innych ekranow. Na koncu "Zapisz skany na pendrive".'
def carscan_save():
    files=[f for f in ('carscan_summary.txt','carscan_timeline.txt','carscan.log','uiscan.log') if os.path.isfile(AGENT_DIR+'/'+f)]
    files+=sorted(os.path.basename(p) for p in glob.glob(AGENT_DIR+'/uiscan_*.txt'))
    if not files:return 'Brak wyniku - najpierw uruchom skaner.'
    usb=usb_target()
    if not usb:return 'Wloz pendrive (FAT32) do portu USB i nacisnij jeszcze raz.'
    dst=os.path.join(usb,'MIB3-TOOLBOX-CARSCAN',time.strftime('%Y%m%d-%H%M%S'));os.makedirs(dst)
    for f in files:shutil.copyfile(AGENT_DIR+'/'+f,os.path.join(dst,f))
    os.system('sync')
    head=rdtxt(AGENT_DIR+'/carscan_summary.txt').splitlines()[:3]
    return 'Zapisano na pendrive:\n%s\n%s'%(dst,'\n'.join(head))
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
        return 'Zakladka Offroad WYLACZONA - zniknie po restarcie radia (przycisk Restart radia).'
    br.wfile(BASE+'/offroad_enabled','1\n')
    who=CSTATE['who']
    if who is None or not alive(who):who=find_hmi();CSTATE['who']=who
    if not who:return 'Zakladka Offroad WLACZONA - pojawi sie po restarcie radia.'
    if CSTATE.get('offroad')==(who['pid'],who['stamp']):return 'Zakladka Offroad juz dziala (Pojazd > Dane jazdy, dolny pasek).'
    offroad_attach(who)
    return 'Zakladka Offroad WLACZONA (prototyp).\nWyjdz z GEM: Pojazd > Dane jazdy - w dolnym pasku obok "Sport"\npowinien byc przycisk "Offroad". Wynik testu: Narzedzia > Zapisz logi.'
def offroad_icon(step):
    try:cur=int(rdtxt(BASE+'/offroad_icon.txt').strip())
    except Exception:cur=1059
    cur=max(1,cur+step)
    br.wfile(BASE+'/offroad_icon.txt','%d\n'%cur,0o644)
    return 'Ikona zakladki Offroad: nr %d\nZmiana widoczna w Danych jazdy po ok. 1 s (zakladka musi byc wlaczona).\nZapamietane po restarcie. Szukaj ikony pasujacej do offroadu i zapamietaj numer.'%cur
def offroad_state():
    if not os.path.isfile(BASE+'/offroad_enabled'):return 'wylaczona'
    t=rdtxt(AGENT_DIR+'/offroad.log').strip().splitlines()
    return 'wlaczona'+(' - '+t[-1][13:][:60] if t else ' (jeszcze nie zaladowana)')
def handle(action):
    if action in ('offroad_on','offroad_off'):return offroad_action(action=='offroad_on')
    if action in ('offroad_icon_next','offroad_icon_prev'):return offroad_icon(1 if action=='offroad_icon_next' else -1)
    if action=='car_probe':return car_color('probe')
    if action=='car_send':return car_color('send')
    if action=='carscan':return carscan_start()
    if action=='uiscan':return uiscan_start()
    if action=='carscan_save':return carscan_save()
    if action=='aa_region':return aa_region()
    if action=='aa_read':return aa_read()
    if action=='color_info':return color_info()
    if action in COLORS:
        res=color_request(COLORS[action])
        if 'BLAD' not in res and 'Brak odpowiedzi' not in res and 'Nie widze' not in res:
            if action=='color_factory':
                try:os.unlink(BASE+'/color.txt')
                except OSError:pass
                res+='\nZapamietane: fabryczny (po restarcie bez zmian).'
            else:
                br.wfile(BASE+'/color.txt',COLORS[action]+'\n');res+='\nZapamietane - kolor wroci sam po kazdym starcie radia.'
        return res
    if action=='gps_on':
        if not os.path.isfile(GNSS+'/bridge.py'):return 'Most GPS nie jest zainstalowany.'
        br.wfile(GNSS+'/enabled','1\n');br.wfile(GNSS+'/send','1\n')
        return 'GPS na USB WLACZONY - most %s.'%start_bridge()
    if action=='gps_off':
        try:os.unlink(GNSS+'/enabled')
        except OSError:pass
        br.run(['/bin/systemctl','stop','moi3-gnss-bridge'],15)
        return 'GPS na USB WYLACZONY. Nawigacja odzyska pozycje dopiero po wlaczeniu.'
    if action in ('climate_on','climate_off'):
        if not os.path.isfile(CLIMATE+'/app/climate.jar'):return 'Mod klimatyzacji nie jest zainstalowany.'
        on=action=='climate_on'
        with open(CLIMATE+'/enabled','w') as f:f.write('1\n' if on else '0\n')
        return 'Klimatyzacja %s - zmiana po restarcie radia (przycisk Restart radia).'%('WLACZONA' if on else 'WYLACZONA')
    if action in ('sport_on','sport_off'):
        if not os.path.isfile(SPORT+'/enabled'):return 'Extended Sport Monitor nie jest zainstalowany.'
        on=action=='sport_on'
        with open(SPORT+'/enabled','w') as f:f.write('1\n' if on else '0\n')
        return 'Sport Monitor %s - zmiana po restarcie radia (przycisk Restart radia).'%('WLACZONY' if on else 'WYLACZONY')
    if action=='smartlink_off':
        if not os.path.isdir('/data/smartlink'):return 'CarPlay/AA (SmartLink) nie jest zainstalowany.'
        ok,msg=smartlink_run('remove')
        if ok:reboot_later();return 'CarPlay/AA USUNIETY (fabryczne pliki CarPlay przywrocone). Restart radia za 5 s (jesli nie nastapi - przycisk Restart radia albo przytrzymaj wlacznik).'
        return 'CarPlay/AA NIE zostal usuniety - nic nie zmieniono.\n'+msg
    if action in ('smartlink_on','smartlink_full'):
        variant='LITE' if action=='smartlink_on' else 'PELNA'
        if os.path.isdir('/data/smartlink') and os.listdir('/data/smartlink'):
            return ('CarPlay/AA juz jest zainstalowany (%s).\nZmiana wersji: najpierw USUN, potem Restart radia, potem ZAINSTALUJ %s.'%(smartlink_version(),variant))
        if os.path.isdir('/run/smartlink') and os.listdir('/run/smartlink'):return 'Po usunieciu trzeba najpierw zrestartowac radio (przycisk Restart radia), potem ZAINSTALUJ.'
        usb=usb_install_root()
        if not usb:return 'Instalacja wymaga pendrive (FAT32) w porcie USB radia - wloz dowolny pendrive i nacisnij ZAINSTALUJ jeszcze raz.'
        ok,msg=smartlink_run('install' if action=='smartlink_on' else 'full',usb)
        if ok:reboot_later();return 'CarPlay/AA %s ZAINSTALOWANY. Restart radia za 5 s (jesli nie nastapi - przytrzymaj wlacznik radia).'%variant
        return 'CarPlay/AA %s NIE zostal zainstalowany - nic nie zmieniono.\n'%variant+msg
    if action=='gps_install':
        br.run(['/bin/systemctl','stop','moi3-gnss-bridge'],15)
        ok,msg=gnss_tool('install')
        if not ok:return 'Most GPS NIE zostal zainstalowany: '+msg
        return 'Most GPS ZAINSTALOWANY (wersja z pakietu) i wlaczony - most %s.'%start_bridge()
    if action=='gps_remove':
        if not os.path.isdir(GNSS):return 'Most GPS nie jest zainstalowany.'
        br.run(['/bin/systemctl','stop','moi3-gnss-bridge'],15)
        ok,msg=gnss_tool('remove')
        return ('Most GPS USUNIETY. Nawigacja wraca do stanu fabrycznego po restarcie.' if ok else 'Most GPS NIE zostal usuniety: '+msg)
    if action in ('tyre_on','tyre_off'):
        if not os.path.isfile(TYRE+'/enabled'):return 'Temperatura opon nie jest zainstalowana.'
        on=action=='tyre_on'
        with open(TYRE+'/enabled','w') as f:f.write('1\n' if on else '0\n')
        return 'Temperatura opon %s - zmiana po restarcie radia.'%('WLACZONA' if on else 'WYLACZONA')
    if action in BOOT_PKGS:
        mod=action.split('_')[0]
        name={'climate':'Klimatyzacja','sport':'Sport Monitor','tyre':'Temperatura opon'}[mod]
        installing=action.endswith('install')
        base={'climate':CLIMATE+'/app/climate.jar','sport':SPORT+'/enabled','tyre':TYRE+'/enabled'}[mod]
        if installing and os.path.exists(base):return 'Mod "%s" jest juz zainstalowany.'%name
        if not installing and not os.path.exists(base):return 'Mod "%s" nie jest zainstalowany.'%name
        ok,msg=run_bootstrap(action)
        if ok:reboot_later();return 'Mod "%s" %s. Restart radia za 5 s...'%(name,'ZAINSTALOWANY' if installing else 'USUNIETY')
        return 'Mod "%s": instalator odmowil, nic nie zmieniono.\n%s\n(szczegoly: Zapisz logi modow na pendrive)'%(name,msg)
    if action in ('gps_test_nospeed','gps_test_off'):
        if not os.path.isdir(GNSS):return 'Most GPS nie jest zainstalowany.'
        if action=='gps_test_off':
            try:os.unlink(GNSS+'/tune.json')
            except OSError:pass
            return 'GPS: ustawienia testowe WYLACZONE (normalna praca). Dziala od razu.'
        br.wfile(GNSS+'/tune.json',json.dumps(dict(zero_speed=True)))
        return 'GPS TEST: nawigacja dostaje pozycje i kierunek, ale BEZ predkosci z GPS. Dziala od razu (most 1.2.1+). Sprawdz w jezdzie, czy mapa dalej wyprzedza auto.'
    if action=='logs':return collect_logs()
    if action=='safe_off':
        for p in (BASE+'/safemode',):
            try:os.unlink(p)
            except OSError:pass
        br.wfile(BASE+'/bootcount','0\n')
        return 'Tryb awaryjny wylaczony. Wlacz mody przyciskami (GPS / Klimatyzacja / Sport Monitor / Temperatura opon) i zrestartuj radio.'
    if action=='reboot':
        reboot_later(3)
        return 'Restart radia za 3 sekundy...'
    return 'Nieznane polecenie: %s'%action
ACTIONS=tuple(COLORS)+('color_info','aa_region','aa_read','carscan','carscan_save','car_probe','car_send','uiscan','offroad_on','offroad_off','offroad_icon_next','offroad_icon_prev')+('tyre_on','tyre_off','tyre_install','tyre_remove','gps_test_nospeed','gps_test_off','gps_install','gps_remove','climate_install','climate_remove','sport_install','sport_remove','gps_on','gps_off','climate_on','climate_off','sport_on','sport_off','smartlink_on','smartlink_full','smartlink_off','logs','safe_off','reboot')
def prepare_dirs():
    for d,lab in ((REQ,b'*'),(VIEW,b'*')):
        if os.path.islink(d):raise ValueError('symlink '+d)
        if not os.path.isdir(d):os.mkdir(d)
        os.chmod(d,0o777 if d==REQ else 0o755);label(d,lab)
    for n in os.listdir(REQ):
        try:os.unlink(os.path.join(REQ,n))
        except OSError:pass
def gemfix_attach(who):
    if os.path.isdir(AGENT_DIR):shutil.rmtree(AGENT_DIR)
    os.mkdir(AGENT_DIR,0o700);own(AGENT_DIR,who,0o700)
    os.chmod(BASE,0o711)
    if who['label']:br.setx(BASE,{b'security.SMACK64':who['label'].encode('ascii')})
    jar=AGENT_DIR+'/gemfix.jar';shutil.copyfile(BASE+'/gemfix.jar',jar);own(jar,who,0o600)
    log('gemfix attach reply %r'%attach(who,jar,AGENT_DIR,DURATION))
def run():
    log('daemon start %s pid=%d'%(VERSION,os.getpid()))
    try:prepare_dirs()
    except Exception as e:log('dirs: %r'%e)
    t0=time.time();who=None;attached=False;counted=False;last_view=0;hmi_seen=None
    while True:
        try:
            now=time.time()
            if not attached and now-t0<600:
                if who is None or not alive(who):
                    who=find_hmi();hmi_seen=now if who else None
                    if who:log('HMI found %r'%who)
                elif now-hmi_seen>=60:
                    attached=True
                    if not counted:counted=True;br.wfile(BASE+'/bootcount','0\n');log('boot OK - boot counter reset')
                    try:gemfix_attach(who)
                    except Exception as e:log('gemfix attach FAILED: %r'%e)
                    if os.path.isfile(BASE+'/offroad_enabled') and not os.path.isfile(BASE+'/safemode'):
                        try:offroad_attach(who)
                        except Exception as e:log('offroad attach FAILED: %r'%e)
                    cc=rdtxt(BASE+'/color.txt').strip()
                    if cc and cc in COLORS.values() and not os.path.isfile(BASE+'/safemode'):
                        try:log('color restore %s -> %r'%(cc,color_request(cc)[:200]))
                        except Exception as e:log('color restore FAILED: %r'%e)
            for n in sorted(os.listdir(REQ)):
                if n not in ACTIONS:
                    try:os.unlink(os.path.join(REQ,n))
                    except OSError:pass
                    continue
                try:res=handle(n)
                except Exception as e:res='Blad: %r'%e
                log('request %s -> %s'%(n,res))
                put_view('result_%s.txt'%n,res);put_view('last.txt','%s  %s'%(time.strftime('%H:%M:%S'),res))
                try:os.unlink(os.path.join(REQ,n))
                except OSError:pass
            if now-last_view>=2:
                last_view=now;lv=gps_live()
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
        for n in ('modcenter.py','bridge.py','gemfix.jar','color.jar','carscan.jar','uiscan.jar','offroad.jar'):
            shutil.copyfile(os.path.join(src,n),BASE+'/.'+n+'.tmp');os.chmod(BASE+'/.'+n+'.tmp',0o600);os.rename(BASE+'/.'+n+'.tmp',BASE+'/'+n)
        for n in SCRIPTS:
            shutil.copyfile(os.path.join(src,n),BASE+'/.'+n+'.tmp');os.chmod(BASE+'/.'+n+'.tmp',0o755);os.rename(BASE+'/.'+n+'.tmp',BASE+'/'+n)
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
        if LANG=='en':br.wfile(BASE+'/lang.en','en\n')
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
        esd_install(os.path.join(src,'MIB3_Toolbox.esd'),rep)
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
