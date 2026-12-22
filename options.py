import json
settings=[]
texts={}
table=[]
def option(group,name,title,description,default,choices=None,variable=None):
    key='setting.'+name
    texts[key]=group+' / '+title
    texts[key+'.about']=description
    item=dict(name=name,display=key,description=key+'.about',default=default,type='enum' if choices else 'bool')
    settings.append(item)
    if choices:
        assert default in choices
        item.update(options=list(choices),optionLabels={k:key+'.'+k for k in choices})
        for k,label in choices.items():texts[key+'.'+k]=label
    if name=='mode':return
    values=choices or {'false':'OFF','true':'ON'}
    for k,v in values.items():
        if name=='tracks':v='ON' if k=='japan' else 'OFF'
        if name.endswith('traffic') and k=='0':v='0'
        table.append(['cannonball_'+(variable or name),name,k,v,str(default).lower()])
def toggle(name,label,description,default=False):
    option(group,name,label,description,default)
group='Game Modes'
option(group,'mode','Mode','Play Game uses project settings. Enhanced and Original override video, objects, attract mode, bug fixes, music preview and sample fixes.','play',
       dict(play='Play Game',enhanced='Enhanced',original='Original',continuous='Continuous',trial='Time Trial'))
traffic={str(i):str(i) if i else 'Disabled' for i in range(9)}
option(group,'cont_traffic','Continuous Traffic','Traffic density for the continuous route only.','3',traffic)
option(group,'ttrial_laps','Time Trial Laps','Number of laps on the selected course.','3',{str(i):str(i) for i in range(1,6)})
option(group,'ttrial_traffic','Time Trial Traffic','Traffic density for time trials only.','3',traffic)
group='Video'
fps={'30':'Low (30)','original':'Original (60/30)','60':'Smooth (60)'}
fps.update({str(i):f'Ultra Smooth ({i})' for i in [*range(90,361,30),440]})
option(group,'video_fps','Frame Rate','Original updates the game at 30 Hz and draws at 60 Hz. Higher rates require more CPU.','60',fps)
toggle('video_widescreen','Widescreen','Expand the view from 320 to 398 pixels before HiRes scaling.',True)
toggle('video_hires','HiRes','Double the internal width and height.')
group='Game Settings'
option(group,'dip_time','Time','Starting time and checkpoint bonuses. Infinite Time freezes the clock.','easy',
       dict(easy='Easy (80s)',normal='Normal (75s)',hard='Hard (72s)',veryhard='Very Hard (70s)',infinite='Infinite Time'))
option(group,'dip_traffic','Traffic','Traffic difficulty for standard play. Continuous and Time Trial have separate settings.','normal',
       dict(easy='Easy',normal='Normal',hard='Hard',veryhard='Very Hard',none='No Traffic'))
option(group,'tracks','Tracks','Japan requires the Japanese program ROMs in the same ZIP as Revision B.','world',dict(world='World',japan='Japan'),'jap')
toggle('freeplay','Free Play','Start without inserting a coin.')
toggle('force_ai','Force AI to Play','Let the computer drive during gameplay.')
group='Enhancements'
toggle('fix_timer','Timing Fixes','Correct the arcade timer and lap timing.')
toggle('new_attract','New Attract','Use the enhanced driving AI in attract mode.',True)
toggle('level_objects','Objects','Enable additional roadside objects.',True)
toggle('prototype','Prototype Stage 1','Use the unused first stage instead of Coconut Beach.')
toggle('fix_bugs','Bug Fixes','Apply the engine fixes for original game bugs.',True)
toggle('randomgen','Fixed Random Seed','Start the traffic generator from the same seed on each run.',True)
group='Car Setup'
toggle('grippy_tyres','Grippy Tyres','Improve grip in bends.')
toggle('offroad_tyres','Offroad Tyres','Reduce speed loss off the road.')
toggle('strong_bumper','Strong Bumper','Reduce the impact of traffic collisions.')
toggle('faster_car','Faster Car','Enable the faster car.')
option(group,'car_color','Car Color','Select the player car paint.','red',{s:s.upper() for s in 'red blue yellow green cyan black white'.split()})
def header():
    return ''.join('    {'+', '.join(map(json.dumps,row))+'},\n' for row in table)

