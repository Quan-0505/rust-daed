"""Package public release binaries/geodata only; never read a device data directory."""
import pathlib,sys,shutil,subprocess,tarfile,hashlib,json,time,struct
out=pathlib.Path(sys.argv[1]).resolve();version=sys.argv[2]
assets=out/'assets';assets.mkdir(exist_ok=True)
for binary,machine in [('daed-amd64-v2',62),('daed-amd64-v3',62),('daed-arm64',183)]:
 path=out/'bin'/binary;data=path.read_bytes()
 assert data[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',data,18)[0]==machine
 assert 'INTERP' not in subprocess.check_output(['readelf','-l',str(path)],text=True), 'Dynamic runtime dependency: '+binary
assert (out/'bin/daed-amd64-v2').read_bytes()!=(out/'bin/daed-amd64-v3').read_bytes(), 'CPU variants must be independently compiled'
for kind in ('geoip','geosite'):
 data=(out/'geo'/f'{kind}.dat').read_bytes()
 assert len(data)>100000 and not data.lstrip().startswith(b'<'), 'Invalid public geodata'
unit='''[Unit]
Description=daed Rust network console with sticky-ip
Documentation=https://github.com/Quan-0505/rust-daed
After=network-online.target systemd-sysctl.service
Wants=network-online.target
Conflicts=dae.service
[Service]
Type=simple
User=root
LimitNOFILE=1048576
RuntimeDirectory=daed
RuntimeDirectoryMode=0700
Environment=DAED_PRODUCT_LOG_DIR=/tmp/log/daed
ExecStartPre=/usr/bin/daed validate -c /etc/daed/ --state /etc/daed/daed.db
ExecStart=/usr/bin/daed run -c /etc/daed/ --state /etc/daed/daed.db
ExecStartPost=/usr/bin/daed wait-ready --timeout 60s
ExecReload=/usr/bin/daed reload --timeout 60s
Restart=on-failure
RestartSec=5s
[Install]
WantedBy=multi-user.target
'''
init='''#!/bin/sh /etc/rc.common
START=95
STOP=10
USE_PROCD=1
start_service() {
 mkdir -p /etc/daed /tmp/log/daed
 procd_open_instance
 procd_set_param command /usr/bin/daed run -c /etc/daed/ --state /etc/daed/daed.db
 procd_set_param env DAED_DISABLE_THP=1 DAED_PRODUCT_LOG_DIR=/tmp/log/daed
 procd_set_param respawn
 procd_set_param limits nofile="1048576 1048576"
 procd_close_instance
}
reload_service() {
 /usr/bin/daed reload --timeout 60s
}
'''
post='''#!/bin/sh
set -e
[ -n "${IPKG_INSTROOT:-}" ] && exit 0
mkdir -p /etc/daed /tmp/log/daed
rm -rf /tmp/luci-indexcache* /tmp/luci-modulecache/ 2>/dev/null || true
if [ -x /etc/init.d/rpcd ]; then
 /etc/init.d/rpcd reload 2>/dev/null || true
fi
if [ -x /etc/init.d/daed ]; then
 /etc/init.d/daed enable 2>/dev/null || true
 /etc/init.d/daed restart 2>/dev/null || true
fi
'''
pre='''#!/bin/sh
if [ -x /etc/init.d/daed ]; then
 /etc/init.d/daed stop 2>/dev/null || true
 /etc/init.d/daed disable 2>/dev/null || true
fi
'''
def put(root,name,data,mode=0o644):
 p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data,encoding='utf8');p.chmod(mode)
def payload(root,binary):
 p=root/'usr/bin/daed';p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(out/'bin'/binary,p);p.chmod(0o755)
 for kind in ['geoip','geosite']:
  p=root/f'usr/share/daed/{kind}.dat';p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(out/'geo'/f'{kind}.dat',p)
 web=out/'web';assert (web/'index.html').is_file()
 shutil.copytree(web,root/'usr/share/daed/web')
 # Explicit allowlist: packages must not contain account/configuration/backup files.
 allowed={'usr/bin/daed','usr/share/daed/geoip.dat','usr/share/daed/geosite.dat'}
 allowed.update('usr/share/daed/web/'+p.relative_to(web).as_posix() for p in web.rglob('*') if p.is_file())
 assert {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}==allowed
for level,suffix in [('v2','v2_sse'),('v3','v3_avx2')]:
 root=out/f'deb-{level}';root.mkdir(exist_ok=False);payload(root,'daed-amd64-'+level)
 put(root,'usr/lib/systemd/system/daed.service',unit)
 put(root,'DEBIAN/control',f'''Package: daed
Version: {version}
Section: net
Priority: optional
Architecture: amd64
Recommends: iproute2
Maintainer: rust-daed <noreply@github.com>
Description: Rust daed console with pinned DaeNext engine
 Bundled upstream WebUI and Rust-native engine with sticky-ip.
 Requires BTF and supported TC/eBPF kernel features; tested on Linux 6.12.
''')
 put(root,'DEBIAN/postinst','''#!/bin/sh
set -e
mkdir -p /etc/daed
if command -v systemctl >/dev/null 2>&1; then
 systemctl daemon-reload
 systemctl enable daed.service >/dev/null 2>&1 || true
 if [ -d /run/systemd/system ]; then systemctl restart daed.service || true; fi
fi
''',0o755)
 subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),str(assets/f'rust-daed_{version}-linux-x86_64_{suffix}.deb')],check=True)
for platform in ['r2s','r3s','r4s','u60pro','x86']:
 root=out/f'apk-{platform}';root.mkdir(exist_ok=False);payload(root,'daed-amd64-v2' if platform=='x86' else 'daed-arm64')
 put(root,'etc/init.d/daed',init,0o755)
 luci_dir=pathlib.Path(__file__).resolve().parents[1]/'source/luci'
 put(root,'usr/share/luci/menu.d/luci-app-daed.json',(luci_dir/'menu-luci-app-daed.json').read_text(encoding='utf8'),0o644)
 put(root,'usr/share/rpcd/acl.d/luci-app-daed.json',(luci_dir/'acl-luci-app-daed.json').read_text(encoding='utf8'),0o644)
 put(root,'www/luci-static/resources/view/daed/console.js',(luci_dir/'view-daed-console.js').read_text(encoding='utf8'),0o644)
 put(root,'www/luci-static/resources/view/daed/index.js',(luci_dir/'view-daed-index.js').read_text(encoding='utf8'),0o644)
 if platform=='u60pro':
  put(root,'usr/share/daed/u60pro-example.dae',(pathlib.Path(__file__).resolve().parents[1]/'source/u60pro-example.dae').read_text(encoding='utf8'),0o640)
 size=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
 # This is the legacy v2 tar payload used by the existing SDK conversion workflow.
 put(root,'.PKGINFO',f'''pkgname = rust-daed
pkgver = {version}-r1
pkgdesc = Rust daed console with sticky-ip
url = https://github.com/Quan-0505/rust-daed
arch = {'x86_64' if platform=='x86' else 'aarch64_generic'}
size = {size}
license = AGPL-3.0-only
''')
 put(root,'.post-install',post,0o755);put(root,'.post-upgrade',post,0o755);put(root,'.pre-deinstall',pre,0o755)
 with tarfile.open(assets/f'rust-daed-{platform}.apk','w:gz',format=tarfile.PAX_FORMAT) as t:
  for p in sorted(root.rglob('*')):
   if p.is_file():
    info=t.gettarinfo(str(p),arcname=p.relative_to(root).as_posix());info.uid=info.gid=0;info.uname=info.gname='root'
    with p.open('rb') as f:t.addfile(info,f)
# Verify Debian and legacy APK payloads against the compiled binary hashes.
for p in assets.glob('*.deb'):
 dest=out/('verify-'+p.stem);subprocess.run(['dpkg-deb','-x',str(p),str(dest)],check=True)
 level='v3' if 'v3_avx2' in p.name else 'v2';assert (dest/'usr/bin/daed').read_bytes()==(out/'bin'/f'daed-amd64-{level}').read_bytes()
for p in assets.glob('*.apk'):
 with tarfile.open(p) as t:
  names=set(t.getnames());assert not any(n.endswith(('.db','.sqlite','.log')) for n in names)
  for required in (
   'usr/share/daed/web/embed-luci.css',
   'usr/share/daed/web/embed-luci.js',
   'usr/share/luci/menu.d/luci-app-daed.json',
   'www/luci-static/resources/view/daed/console.js',
  ):
   assert required in names, f'{p.name} missing {required}'
  assert t.extractfile('usr/bin/daed').read()==(out/'bin'/('daed-amd64-v2' if 'x86' in p.name else 'daed-arm64')).read_bytes()
print('PASS: seven packages (2 deb + 5 apk), payload hashes match, OpenWrt embed assets present, no device database/configuration files.')
