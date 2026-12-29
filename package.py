import options
from pathlib import Path
import json,zipfile
buttons=['P1 '+s for s in 'Up Down Left Right Accelerate Brake Low High Coin Start View'.split()]
pad='CannonBall Controller'
config=dict(coreName='CannonBall',kind='game',systemId='CannonBall',systemNames={'CannonBall':'OutRun (CannonBall)'},
    author='Chris White and the CannonBall team, Libretro contributors',
    url='https://github.com/libretro/cannonball',version='0.2.0',runsOn=['windows-x86_64','linux-x86_64'],
    romFile='rom',deterministic=False,memoryLayoutMiB=[128,4,8,4,128],
    video=dict(drawEveryFrame=True,width=1024,height=512,vsyncNumerator=60,vsyncDenominator=1,getBgra='GetVideoBgra'),
    audio=dict(samplesPerFrame=2048,channels=2,rate=44100,get='GetAudio'),
    input=dict(name=pad,buttons=buttons,axes=[],mnemonics=dict(zip([s[3:] for s in buttons],'UDLRABlhCSV'))),
    settings=options.settings,firmware=[])
files={'waterbox.config':config,
 'file_slots.json':{'slots':[dict(id='roms',title='slot.roms',help='slot.help',min=1,max=1,formats=['zip'])]},
 'languages/en.json':{'texts':{'slot.roms':'OutRun (Rev B) ZIP','slot.help':'Choose outrun.zip or roms.zip. ROMs are identified by CRC32.'}},
 'default_keybinds.json':{'AllTrollers':{pad:dict(zip(buttons,'Up Down Left Right Z X A S C Enter V'.split()))}},
 'build.json':dict(version=config['version'],guestKit=dict(name='miniBox',commit='d675069680e060c1307453bc2833b99f3006594e'),
                   upstream=dict(name='libretro/cannonball',pin='2e3aa8b7cc447e803be93b2222eacdfacd4e5ddc'))}
files['languages/en.json']['texts'].update(options.texts)
with zipfile.ZipFile('build/cannonball.chimeraCore','w',zipfile.ZIP_DEFLATED) as z:
 for name,data in files.items():z.writestr(name,json.dumps(data,indent=2))
 z.write('build/core.wbx','core.wbx')
 z.writestr('LICENSES.md','\n\n'.join(Path(f).read_text(encoding='utf8') for f in
    ['../Builds/cannon-src/docs/license.txt','../Builds/psych-kit/LICENSE','../Builds/psych-kit/NOTICE','../Builds/psych-kit/extern/musl/COPYRIGHT','build/LICENSE']))
