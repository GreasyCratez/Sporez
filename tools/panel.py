"""One ordered contract: the parameter list (order and ids are permanent), which page each parameter is on, and
src/Params.h for the engine. tools/make_skin.py imports it to draw the skin."""
import json, pathlib
VERSION='0.3.0'
root=pathlib.Path(__file__).resolve().parents[1]
pages={}
params=[]
def page(label):
    global slots
    slots=pages[label]=[]
def add(id,name,val,lo=0,hi=100,unit='%',kind='float',choices=None):
    slots.append(len(params))
    params.append((id,name,val,lo,hi,unit,kind,choices))
def choice(id,name,opts,index=0):
    add(id,name,index,0,len(opts)-1,'','choice',opts)
def genes(words):
    for row in words.split('|'):
        id,name,val=row.split(':')
        add(id,name,int(val))
page('GROW')
add('volume','Volume',-8,-40,6,'dB')
add('growth','Grow',16)
add('wild','Atonality',6)
add('seed','Seed',137,1,9999,'','int')
choice('route','Map',['Keys','Strike','Zones','Layers','Clone'])
add('focus','Branch',1,1,12,'','int')
add('rotate','Rotate',0,0,11,'','int')
add('keep','Replant',0,0,1,'','bool')
add('release','Release',680,15,6500,'ms','log')
add('effect','Space',55)
add('tune','Tune',0,-12,12,'st')
add('velocity','Velocity',68)
page('BRANCH')
for i,n in enumerate('C C# D D# E F F# G G# A A# B'.split()):
    add('path'+str(i+1),f'{i+1:02}  {n}',0)
add('layers','Layers',3,1,12,'','int')
add('stride','Stride',5,1,11,'','int')
choice('poly','Voices',['Mono','4','8','12'],2)
add('glide','Glide',0,0,1250,'ms')
page('CONTOUR')
genes('duration:Time:58|loop:Loop:100|tilt:Tilt:7|timekey:Time Key:55|attack:Rise:48|decay:Decay:30|sustain:Sustain:64|fade:Fade:28|matk:Mod Rise:22|mdec:Mod Fall:17|mhold:Mod Step:0|mvel:Mod Vel:48|rate:LFO Rate:36|depth:LFO Amt:53|balance:LFO Mix:18|delay:LFO Wait:63')
page('TONE')
genes('shapeA:A Form:7|noiseA:A Noise:1|color:A Color:37|pitchA:A Sweep:50|shapeB:B Form:3|noiseB:B Noise:0|holdB:B Hold:50|pitchB:B Sweep:50|coarse:Pitch:50|ratio:B Ratio:75|sub:Sub:4|blend:A to B:16|index:FM:9|fmEnv:FM Env:78|mixEnv:Mix Env:56|drive:Drive:18')
page('FILTER')
genes('freq:Cutoff:58|res:Resonance:22|filterEnv:Filter Env:73|key:Key Track:71|type:Filter:55|split:Spread:28|bass:Bass:52|treble:Treble:53|wet:Send:48|swell:Bloom:72|tail:Tail:61|damping:Damping:44|chorus:Chorus:27|room:Size:68|pan:Width:62|clip:Soft Clip:22')
page('PERFORM')
choice('wheel','Wheel',['Grow','Filter','Vibrato','Space','Retract'])
add('press','Pressure',48)
add('bend','Bend',2,1,24,'st','int')
choice('sync','Sync',['Free','1/2','1/4 D','1/2 T','1/4','1/8 D','1/4 T','1/8'])
for i in range(12): add('layer'+str(i+1),'Layer '+str(i+1),1,0,1,'','bool')
# Display parameters, appended after the sound (0.2.0). Read-only pictures for the plant: not on a Q-Link, not
# automatable. The engine sets them (Sporez.cpp, plant()); the skin binds film strips to them.
page('LIVE')
for i in range(12): add('viz'+str(i+1),'Sprout '+str(i+1),0,0,1,'')
add('pulse','Pulse',0,0,1,'')
# Momentary buttons on GROW (appended at the end; not on a Q-Link, not automatable).
page('SEEDS')
add('shuffle','Shuffle',0,0,1,'','bool')
add('back','Back',0,0,1,'','bool')
def generate():
    p=json.loads((root/'plugin.json').read_text())
    p.update(version=VERSION,url='https://greasy.wtf/cratez',description='Evolving polyphonic synthesizer with twelve branches, FM, dual filters and local WAV analysis.')
    (root/'plugin.json').write_text(json.dumps(p,indent=2)+'\n')
    enum=', '.join('k'+a[0] for a in params)
    src=['#pragma once','#include "mpc_plugin.h"','namespace sp {','enum Param { '+enum+', Count };','constexpr int G0=kduration, G1=kclip+1;','inline mpc::Param descriptor(int i) {','    switch(i) {']
    for i,(id,name,v,lo,hi,u,k,c) in enumerate(params):
        args=f'{lo},{hi},{v},"{u}"'
        if k in ('float','log'): args+=',1' if u in ('st','dB') else ',0'
        if k=='choice':args='{'+','.join(json.dumps(t) for t in c)+'},'+str(v)
        if k=='bool':args=str(bool(v)).lower()
        src.append(f'    case {i}: return mpc::{k}Param("{id}","{name}",{args});')
    (root/'src/Params.h').write_text('\n'.join(src+['    default: return {};','    }','}','}'])+'\n')
if __name__=='__main__': generate()
