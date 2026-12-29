from pathlib import Path
import subprocess, sys, tempfile, zipfile, re
base=Path(__file__).resolve().parent
runner=Path(r'H:\EMULADORES\chimera Nightly 2026-12-12 (414da0c9)\bin\chimera-run.exe')
core=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else base/'build/cannonball.chimeraCore'
rom=Path(sys.argv[1]).resolve()
def race(path,tag,fail=False):
    extra=['--settings','{"tracks":"japan"}'] if tag=='noJapan' else []
    project=tmp/(tag+'.chimeraProject')
    subprocess.run([runner,'--new-project',project,core,'--file','roms='+str(path),'--movie',movie,*extra],check=True,cwd=tmp)
    frame=tmp/(tag+'.tga')
    audio=tmp/(tag+'.pcm')
    result=subprocess.run([runner,'--project',project,core,'--files',path.parent,'--cache-dir',tmp/'cache','--frames','1800','--screenshot','940='+str(frame),'--dump','Audio='+str(audio)],capture_output=True,cwd=tmp)
    log=(result.stdout+result.stderr).decode(errors='replace')
    print(tag,log[:450])
    if fail:
        assert result.returncode and ('epr-10380.133' if tag=='noJapan' else 'epr-10380b.133') in log
        return
    assert result.returncode==0 and any(audio.read_bytes()[:735*4])
    assert len(set(frame.read_bytes()))>24
    return frame.read_bytes()
with tempfile.TemporaryDirectory(dir=base/'build') as folder:
    tmp=Path(folder)
    movie=tmp/'play.txt'
    with movie.open('w') as f:
        for i in range(1800):
            pad=['.']*11
            if 75<=i<=85:pad[8]='C'
            if 120<=i<=130 or 340<=i<=350:pad[9]='S'
            if i>600:
                pad[4]='A'
                if i<951:pad[6]='l'
                else:pad[7]='h'
            f.write('|'+''.join(pad)+'|\n')
    screen=race(rom,'full')
    (base/'build/race.tga').write_bytes(screen)
    text=(base/'../Builds/cannon-src/src/main/roms.c').read_text()
    crcs=list(dict.fromkeys(int(c,16) for c in re.findall(r'^\s*status \+= RomLoader_load_auto.*, (0x\w+),',text,re.M)))
    assert len(crcs)==30,len(crcs)
    with zipfile.ZipFile(rom) as z:
        bycrc={e.CRC:e for e in z.infolist()}
        for tag,ids in [('minimal',crcs),('missing',crcs[1:])]:
            path=tmp/(tag+'.zip')
            with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as out:
                for crc in ids:out.writestr('outrun/%08x.bin'%crc,z.read(bycrc[crc]))
            result=race(path,tag,tag=='missing')
            if tag=='minimal':
                assert screen==result
                race(path,'noJapan',True)


