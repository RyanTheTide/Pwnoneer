#!/usr/bin/env python3
"""Build guarded offline-proven WS02/WS05 candidates from the A5450BT installer."""
from pathlib import Path
import hashlib,io,tarfile,zipfile

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
PROFILES={
 'a5650-ws02-1.0.07-08':dict(model='DMH-A5650BT',ssid='DMH-A5650BT',
  version="PIO_WS02_1.0.0[78]",regex=True,
  server='ca55ebbb8766d19ee55dc813465ce5ddd664da784478d2eb643b6031c10b2dd8',
  plugin='457bf51635ede5394c26f96dad12559f4db8e09fcdd8fd367941aeb6442d35c7',
  pop='0x33aa4',system='0x33d08',call='0x4a723'),
 'ap6650-ws05-3.0.07':dict(model='DMH-AP6650BT',ssid='DMH-AP6650BT',
  version='PIO_WS05_3.0.07',regex=False,
  server='a94409589b05bac45757bb3ab327bf96315093855feba8b8a92347b627cd0de5',
  plugin='4cb36f5db18f0fbe777bafdd439cc2623e9aa25c03438ea4525d5e2101b32645',
  pop='0x33840',system='0x33abc',call='0x4b42b'),
}
GOC='0e51e4a2841424e6bac3729a4b93daea9be1bcc699356d8976a6d005ead76c5e'
STOCK='34678da8710493c9d6f9b57e3aac2f72cc768339a1557bae51e67adcabd6bd47'
WRAPPER='ab3ed5258a726222645e59131293caab180b881ac886446fd5d13a36cbeded76'
SIZE=1120764

def change(s,old,new):
 if s.count(old)!=1:raise ValueError(f'expected one source pattern: {old[:70]} ({s.count(old)})')
 return s.replace(old,new)

def sha(b):return hashlib.sha256(b).hexdigest()

def build(name,p):
 out=HERE/'dist'/name;out.mkdir(parents=True,exist_ok=True)
 shell=(ROOT/'bundle/install_persistence.sh').read_text()
 shell=change(shell,'PIO_WS01_3.0.04',p['version'])
 if p['regex']:
  shell=change(shell,"$bb grep -Fq 'SP_CONFIG_MODEL_CUSTOMER_VERSION PIO_WS02_1.0.0[78]'","$bb grep -Eq 'SP_CONFIG_MODEL_CUSTOMER_VERSION PIO_WS02_1.0.0[78]'")
 shell=shell.replace('c316fa6f27a55df0d821d334e054de8dd2b59b7f4825d10c1e9d1e57f628f074',STOCK)
 shell=shell.replace('39944f0460c9bbbdd11c364f7d9b0d4cc5086fdfc1f338f1b654744d5cfb10a0',WRAPPER)
 shell=shell.replace('fd5d0ff325ae44184c9228cabe600f8dcbc0218fd9eb09098359341e01b52e09',p['server'])
 shell=shell.replace('0c47a2b9853df8d981846b664f968cd8db9fe6ea8425da81d042805c766eb474',GOC)
 shell=shell.replace('1117032',str(SIZE))
 shell=change(shell,'[ "$(hash /usr/local/bin/gocsdk)" = "$gocsdk_hash" ]',f'[ "$(hash /usr/local/lib/libcarplay_plugin.so)" = "{p["plugin"]}" ] || {{ echo CARPLAY_PLUGIN_MISMATCH; exit 3; }}\n[ "$(hash /usr/local/bin/gocsdk)" = "$gocsdk_hash" ]')
 members={f.name:f.read_bytes() for f in (ROOT/'bundle').iterdir() if f.is_file()}
 members['install_persistence.sh']=shell.encode()
 members['restore_stock.sh']=members['restore_stock.sh'].replace(b'c316fa6f27a55df0d821d334e054de8dd2b59b7f4825d10c1e9d1e57f628f074',STOCK.encode())
 members['wrapper.so']=(HERE/'wrapper-console-hardfloat.so').read_bytes()
 assert len(members['wrapper.so'])==SIZE and sha(members['wrapper.so'])==WRAPPER
 archive=io.BytesIO()
 with tarfile.open(fileobj=archive,mode='w:gz') as tar:
  for item,data in sorted(members.items()):
   info=tarfile.TarInfo(item);info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
 tarbytes=archive.getvalue()
 script=(ROOT/'install.py').read_text()
 script=change(script,'DMH-A5450BT 3.0.04',f'{p["model"]} {p["version"]}')
 script=change(script,'BUNDLE_SHA = "6176ac7a5435880d40c3a2e0e3912350a27eba2486b00569cfb698ef5014c060"',f'BUNDLE_SHA = "{sha(tarbytes)}"')
 script=change(script,'WRAPPER_SHA = "39944f0460c9bbbdd11c364f7d9b0d4cc5086fdfc1f338f1b654744d5cfb10a0"',f'WRAPPER_SHA = "{WRAPPER}"')
 script=change(script,'STOCK_SHA = "c316fa6f27a55df0d821d334e054de8dd2b59b7f4825d10c1e9d1e57f628f074"',f'STOCK_SHA = "{STOCK}"')
 script=change(script,'SERVER = "AirTunes/365.10.3"','SERVER = "AirTunes/450.14.2"')
 script=change(script,'len(files["wrapper.so"]) != 1117032',f'len(files["wrapper.so"]) != {SIZE}')
 script=change(script,'ssid.startswith("DMH-A5450BT")',f'ssid.startswith("{p["ssid"]}")')
 script=change(script,'struct.pack_into("<I", plain, 188, 0x235bb)',f'struct.pack_into("<I", plain, 188, {p["pop"]})')
 script=change(script,'struct.pack_into("<I", plain, 192, 0x21d24)',f'struct.pack_into("<I", plain, 192, {p["system"]})')
 script=change(script,'struct.pack_into("<I", plain, 196, 0x2c81b)',f'struct.pack_into("<I", plain, 196, {p["call"]})')
 script=change(script,'plain[320:320 + len(COMMAND)] = COMMAND','plain[212:212 + len(COMMAND)] = COMMAND')
 script=change(script,'parser.add_argument("--self-check", action="store_true", help="validate package files only")','parser.add_argument("--self-check", action="store_true", help="validate package files only")\n    parser.add_argument("--experimental-offline-profile", action="store_true", help="acknowledge that this model has QEMU proof only")')
 script=change(script,'    if args.dump and args.verify_dump:',f'    if not args.experimental_offline_profile:\n        parser.error("{p["model"]} is an offline-proven experimental profile; pass --experimental-offline-profile")\n    if args.dump and args.verify_dump:')
 script=change(script,'    if args.dump:\n', '    if args.dump:\n        parser.error("NAND dump mode is not validated for this experimental model")\n')
 script=change(script,'    if args.verify_dump:\n','    if args.verify_dump:\n        parser.error("NAND verification mode is not validated for this experimental model")\n')
 (out/'install.py').write_text(script)
 (out/'proof.sh').write_bytes((ROOT/'proof.sh').read_bytes())
 (out/'persistence.tar.gz').write_bytes(tarbytes)
 readme=f'''# {p['model']} experimental candidate\n\nThis profile is pinned to official SoC {p['version']} CarPlay/GOC binaries and has QEMU root-command and boot-wrapper proof only. Physical USB stage, installed NVM hash, YAFFS2, Bluetooth and cold-boot behavior are unverified. Do not use the A5450BT stable installer on this model.\n\nRun `python3 install.py --self-check` before review. The experimental flag is required before a real attempt. A stock-driver backup and exact hash gates are mandatory before NVM writes. The bundled `proof.sh` runs from `/media/sd*`; that physical mount path is not yet confirmed for this model.\n'''
 (out/'README.md').write_text(readme)
 with zipfile.ZipFile(out/f'{name}.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for filename in ('install.py','proof.sh','persistence.tar.gz','README.md'):z.write(out/filename,arcname=filename)
 print(name,'bundle',sha(tarbytes),'zip',sha((out/f'{name}.zip').read_bytes()))

for name,profile in PROFILES.items():build(name,profile)
