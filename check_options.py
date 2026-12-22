from pathlib import Path
import json,sys,subprocess as sp,tempfile,struct
from options import fps
base=Path(__file__).resolve().parent
runner=Path(r'H:\EMULADORES\chimera Nightly 2026-12-12 (414da0c9)\bin\chimera-run.exe')
core=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else base/'build/CannonBall.chimeraCore'
rom=Path(sys.argv[1]).resolve()
def play(name,settings,n,w,h):
    def run(*args):
        res=sp.run([runner,*args],capture_output=True,cwd=tmp)
        if res.returncode: raise RuntimeError((res.stdout+res.stderr).decode(errors='replace')[:900])
    project=tmp/(name+'.chimeraProject')
    movie=tmp/'play.txt'
    with movie.open('w') as f:
        for i in range(n):
            pad=['.']*11
            if 70<=i<80:pad[8]='C'
            if 120<=i<130 or 340<=i<350:pad[9]='S'
            if 30<=i<38:pad[3]='R'
            if i>410:pad[4]='A'
            f.write('|'+''.join(pad)+'|\n')
    run('--new-project',project,core,'--file','roms='+str(rom),'--movie',movie,'--settings',json.dumps(settings))
    frame=base/'build'/(name+'.tga')
    args=['--files',rom.parent,'--cache-dir',tmp/'cache']
    outputs=['--dump','Audio=audio.raw','--dump','Timing=timing.raw']
    save=['--save-state','122=mid.state'] if name=='fps120' else []
    run('--project',project,core,*args,'--frames',str(n),'--screenshot',str(n-1)+'='+str(frame),*outputs,*save)
    timing=(tmp/'timing.raw').read_bytes()
    hz,elapsed,pairs=struct.unpack('<3Q',timing)
    rate=settings.get('video_fps','60')
    assert hz==int(rate if rate!='original' else 60) and elapsed==n and pairs==44100*n//hz,(hz,elapsed,pairs)
    if save:
        audio=(tmp/'audio.raw').read_bytes()
        movie.write_text(''.join(movie.read_text().splitlines(True)[123:]))
        rest=tmp/'rest.chimeraProject'
        run('--new-project',rest,core,'--file','roms='+str(rom),'--movie',movie,'--settings',json.dumps(settings))
        run('--project',rest,core,*args,'--state','mid.state','--frames',str(n-123),'--screenshot',str(n-124)+'=rest.tga',*outputs)
        assert (tmp/'rest.tga').read_bytes()==frame.read_bytes()
        assert (tmp/'audio.raw').read_bytes()==audio and (tmp/'timing.raw').read_bytes()==timing
        print('120 Hz state restored',flush=True)
    data=frame.read_bytes()
    size=struct.unpack_from('<HH',data,12)
    print(name,size,'audio',any((tmp/'audio.raw').read_bytes()),flush=True)
    assert size==(w,h) and len(set(data))>15
with tempfile.TemporaryDirectory(dir=base/'build') as folder:
    tmp=Path(folder)
    play('map',dict(mode='trial',tracks='japan'),90,398,224)
    play('trial',dict(mode='trial',tracks='japan',ttrial_laps='5',ttrial_traffic='0',car_color='blue'),970,398,224)
    play('cont',dict(mode='continuous',cont_traffic='8',video_widescreen=False,video_hires=True),970,640,448)
    play('original',dict(mode='original'),660,320,224)
    play('enhanced',dict(mode='enhanced'),660,796,448)
    play('custom',dict(dip_time='infinite',dip_traffic='none',freeplay=True,car_color='green',grippy_tyres=True,offroad_tyres=True,strong_bumper=True,faster_car=True,fix_timer=True,new_attract=False,prototype=True,level_objects=False,force_ai=True,fix_bugs=False,randomgen=False),970,398,224)
    for rate in fps:
        play('fps'+rate,dict(video_fps=rate),int(rate if rate!='original' else 60)*3,398,224)
