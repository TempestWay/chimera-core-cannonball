from pathlib import Path as P
import subprocess as sp, re, os, concurrent.futures as cf, zipfile, json
zig='../Builds/cc/ziglang/zig.exe'
kit=P('../Builds/psych-kit')
m=kit/'extern/musl'
u=P('../Builds/cannon-src')
b=P('build')
(b/'bits').mkdir(exist_ok=True,parents=True)
os.environ['ZIG_GLOBAL_CACHE_DIR']=str(b.absolute()/'cache')
with zipfile.ZipFile('../Builds/miniz.zip') as z:
 for f in ['miniz.c','miniz.h','LICENSE']:
  if not (b/f).exists():z.extract(f,b)
arch=m/'arch/waterbox'
alltypes=''
for line in ((arch/'bits/alltypes.h.in').read_text()+'\n'+(m/'include/alltypes.h.in').read_text()).splitlines():
 if line.startswith(('TYPEDEF ','STRUCT ','UNION ')):
  kind,body=line.split(None,1)
  name=body.split()[-1][:-1] if kind=='TYPEDEF' else kind.lower()+'_'+body.split()[0]
  line=f'#if defined(__NEED_{name}) && !defined(__DEFINED_{name})\n{kind.lower()} {body}\n#define __DEFINED_{name}\n#endif'
 alltypes+=line+'\n'
(b/'bits/alltypes.h').write_text(alltypes)
syscalls=(arch/'bits/syscall.h.in').read_text()
(b/'bits/syscall.h').write_text(syscalls+'\n'+syscalls.replace('__NR_','SYS_'))
(b/'version.h').write_text('#define VERSION "waterbox"\n')
import options
header=b/'options.inc'
if not header.exists() or header.read_text()!=options.header():header.write_text(options.header())
cc=[zig,'cc',*'-target x86_64-linux-musl -nostdinc -O2 -g0 -mcmodel=large -mno-red-zone -fno-stack-protector -fno-pic -fno-pie -fvisibility=hidden -ffunction-sections -fdata-sections -ffp-contract=off -fno-strict-aliasing -fwrapv -c'.split()]
def compile_file(src):
 rel=src.relative_to(m) if m in src.parents else None
 obj=b/('_'.join((rel or src).parts).replace('..','ext')+'.o')
 if obj.exists() and obj.stat().st_mtime>max(src.stat().st_mtime,header.stat().st_mtime if src.name=="guest.c" else 0):return obj
 inc=[arch,m/'arch/generic',b]
 if rel:
  inc.extend([m/'src/include',m/'src/internal'])
  flags=['-std=c99','-ffreestanding','-D_XOPEN_SOURCE=700','-w']
  if rel.parts[0]=='crt':flags+=['-DCRT']
 else:
  inc.extend([kit/'extern/emulibc',kit/'source/guest/include',kit/'extern/jsmn',u/'src/main',u/'src/main/libretro',u/'deps/libretro-common/include',u/'deps'])
  flags='-D_GNU_SOURCE -DCHIMERA_GUEST -D__LIBRETRO__ -DMINIZ_NO_STDIO -DMINIZ_NO_TIME -std=gnu11'.split()
  if src.name=='romloader.c':flags+=['-DRomLoader_load_auto=unused_load_auto']
 inc.append(m/'include')
 sp.run(cc+flags+['-I'+str(i) for i in inc]+[str(src),'-o',str(obj)],check=True)
 return obj
sources={p.stem:p for p in m.glob('src/*/*.c')}
sources.update({p.stem:p for p in m.glob('src/*/waterbox/*.[csS]')})
with cf.ThreadPoolExecutor(6) as pool:
 objs=list(pool.map(compile_file,sources.values()))
 if not (b/'libc.a').exists():
  for j in range(0,len(objs),300):sp.run([zig,'ar','rcs','build/libc.a',*objs[j:j+300]],check=True)
 files=[u/s.replace('$(LIBRETRO_COMM_DIR)','deps/libretro-common').replace('$(CORE_DIR)/','') for s in re.findall(r'\$\([A-Z_]+\)/[\w/]+\.c\b',(u/'Makefile.common').read_text())]
 files+=[b/'miniz.c',kit/'extern/emulibc/emulibc.c',m/'crt/waterbox/crt1.c',P('guest.c')]
 files=[s for s in files if s.name!='encoding_crc32.c']
 core=list(pool.map(compile_file,files))
sp.run([zig,'ld.lld','-static','--no-relax','--wrap=Roms_load_japanese_roms','--build-id=sha1','-z','stack-size=8388608','-T',kit/'source/guest/linkscript.T',*core,'build/libc.a','-o','build/core.wbx'],check=True)
import package



