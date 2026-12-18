"""Run after tests/music.cpp has written its 7 synth parts. Only level trims, fade and peak normalization."""
from pathlib import Path
import numpy as np
import wave
tracks=[np.fromfile('build/track%d.raw'%i,dtype='<f4').reshape(-1,2) for i in range(7)]
x=sum(t*v for t,v in zip(tracks,[.91,1.05,.58,.81,.56,1.1,.42]))
x[-44100:]*=np.linspace(1,0,44100)[:,None]
assert np.isfinite(x).all() and np.abs(x).max()>.01
x*=.88/np.abs(x).max()
with wave.open('build/Sporez-First-Light.wav','wb') as f:
    f.setparams((2,2,44100,0,'NONE',''))
    f.writeframes(np.rint(x*32767).astype('<i2').tobytes())
print('Duration',len(x)/44100,'Peak dB',20*np.log10(np.abs(x).max()),'RMS dB',10*np.log10(np.mean(x*x,axis=0)))
for j in range(4):
    a=x[j*423360:(j+1)*423360]
    print('Section',j+1,'RMS dB',10*np.log10(np.mean(a*a)), 'stereo correlation', np.corrcoef(a.T)[0,1])
