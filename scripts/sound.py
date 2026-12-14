"""清晓录音轨。48 kHz stereo. See notes/sound.md for field recording credits."""
from pathlib import Path
from random import Random
from math import pi
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'work'/'packages'))
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,resample_poly,fftconvolve,find_peaks
import flight

SR=48000
ASSETS=ROOT/'assets'
RNG=np.random.default_rng(1510)
t=np.arange(SR*60)/SR
field=np.zeros((len(t),2))
court=np.zeros_like(field)


def band(source,low,high):
    response=butter(3,[low,high],fs=SR,btype='bandpass',output='sos')
    return sosfilt(response,source,axis=0)


def air(length,low,high):
    noise=band(RNG.standard_normal(length),low,high)
    return noise/noise.std()


def place(source,start,level,pan,send):
    # Level denotes the event peak. The sound retains its own internal transients.
    offset=round(SR*start)
    n=min(len(source),len(t)-offset)
    audio=source[:n,None]*10**(level/20)/np.max(np.abs(source))
    left=np.sqrt((1-pan)*.5)
    right=np.sqrt((1+pan)*.5)
    direct=audio*np.array([left,right])
    field[offset:offset+n]+=direct
    court[offset:offset+n]+=direct*send


def recording(name):
    rate,pcm=wavfile.read(ASSETS/'calls'/(name+'.wav'))
    assert rate==SR
    return pcm.astype(float)/2147483648.


def call(source,begin,end,at,level,pan,speed,hz,send):
    take=source[round(SR*begin):round(SR*end)]
    s=band(resample_poly(take,100,round(100*speed)),472,hz)
    ramp=np.minimum(np.arange(len(s)),np.arange(len(s))[::-1])
    s*=np.sin(np.pi/2*np.clip(ramp/(SR*.058),0,1))**2
    place(s,at,level,pan,send)


def strike(when,amplitude,pan):
    # A distant bronze chime with inharmonic partials and beating split modes.
    seconds=np.arange(12*SR)/SR
    note=np.zeros_like(seconds)
    for i,(hz,gain,tau) in enumerate([(94.6,.33,4.25),(188.29,1,3.17),(225.12,.37,2.66),
                                      (376.5,.21,1.78),(491.8,.28,2.11),(697.7,.196,1.2),
                                      (912.47,.092,1.03),(1359.82,.077,.63),(1746.25,.039,.49)]):
        ring=np.sin(2*pi*seconds*hz)+.52*np.sin(2*pi*seconds*(hz+.33+i*.129))
        note+=gain*ring*np.exp(-seconds/tau)
    note*=1-np.exp(-seconds*41)
    note*=np.clip((12-seconds)/.49,0,1)
    place(note,when,amplitude,pan,.84)


# The wash of the air changes as the microphones leave the sheltered waterway.
wind=np.interp(t,[0,2.4,6,10,12.4,13.4,16.45,18.2,21,22,24.6,29,31.3,34.6,37.6,39.5,41,43,47,49,53,57,60],
               [.41,.54,.63,.52,.46,.25,.29,.52,.58,.48,.9,.57,.71,.52,.4,.52,1.03,.91,1.02,.86,.64,.53,.46])
pulses=np.interp(t,np.arange(0,60.6,.6),RNG.uniform(.63,1.3,101))
for lo,hi,power,coherence in [(38,104,.011,.85),(111,352,.0073,.57),(345,1580,.0041,.49),
                              (1650,4890,.0027,.22),(4300,11500,.00061,.078)]:
    center=air(len(t),lo,hi)*coherence
    for ch in range(2):
        local=air(len(t),lo,hi)*np.sqrt(1-coherence**2)
        gust=1+.134*np.sin(t*(.274+.04*ch)+ch)+.11*np.sin(1.526*t+ch*2)
        field[:,ch]+=(center+local)*wind*pulses*gust*power

stream=np.interp(t,[0,2.2,4.4,5.07,7.24,9.1],[1,.924,.43,.21,.1,0])
for ch in range(2):
    rush=air(len(t),403,1653)*.00361+air(len(t),2300,6970)*.00304
    field[:,ch]+=stream*rush*(1+.227*np.sin(t*2.1+ch))
for _ in range(54):
    seconds=np.arange(round(SR*RNG.uniform(.037,.166)))/SR
    hz=RNG.uniform(386,2043)
    resonant=np.sin(2*pi*hz*seconds*(1+1.75*seconds))
    bubble=(resonant+.45*air(len(seconds),380,3700))*np.exp(-seconds*RNG.uniform(52,139))
    bubble*=np.clip(seconds*695,0,1)
    place(bubble,RNG.uniform(.023,4.67),RNG.uniform(-55,-35),RNG.uniform(-.87,.85),.124)

# Lamp cloth, small wooden shifts and a cooling ember, all well behind the calls.
for when,pan,duration,db in [(1.56,-.86,.72,-34),(2.348,-.54,.465,-36),(8.17,.79,.714,-43),
                            (12.123,.42,.58,-41),(16.67,-.44,1.17,-35),(18.52,.17,.88,-34),
                            (20.13,.44,1.214,-32.5),(23.46,-.52,.86,-38),(30.902,.13,.75,-32.)]:
    seconds=np.arange(int(SR*duration))/SR
    silk=(air(len(seconds),396,1870)+.63*air(len(seconds),2756,6500))
    folds=.85+.336*np.sin(48*seconds+.57*np.sin(79*seconds))+.194*np.sin(107*seconds)
    place(silk*folds*np.sin(pi*seconds/duration)**2,when,db,pan,.31)
for when,pan in [(1.064,-.623),(4.726,.881),(12.105,.51),(18.53,-.352),(19.304,.213)]:
    seconds=np.arange(int(.45*SR))/SR
    hz=RNG.uniform(208,390)
    rattle=np.sin(2*pi*hz*seconds)*np.exp(-44*seconds)
    rattle+=.45*np.sin(2*pi*hz*2.385*seconds)*np.exp(-95*seconds)
    rattle+=.06*air(len(seconds),622,3700)*np.exp(-152*seconds)
    place(rattle,when,-40.22,pan,.452)
for _ in range(23):
    seconds=np.arange(2200)/SR
    v=air(len(seconds),1312,8560)*np.exp(-seconds*RNG.uniform(172,426))
    place(v,RNG.uniform(12.54,16.317),RNG.uniform(-51,-34),RNG.uniform(-.13,.15),.082)

strike(3.355,-29.44,-.373)
strike(49.379,-31.176,.305)


# Match the downstroke maxima of 飛鶴 01 to the retimed flight animation.
keys=np.arange(960,1153)
seconds=flight.elapsed((keys-1440)/24.)
clock=Random(207)
phase=2*pi*(.18+clock.uniform(.691,.828)*seconds)+.196*np.sin(.89*seconds)
glide=np.cos(2*pi*seconds/clock.uniform(4.6,8.1)+.4*pi)
u=np.clip((glide+.65)/.91,0.,1.)
stroke=(.041+.959*u*u*(3-2*u))*np.sin(phase-.34)
speed=np.gradient(stroke)*24
for sign,db in [(-1,-22.89),(1,-30.04)]:
    for peak in find_peaks(speed*sign,distance=16,height=.86)[0]:
        seconds=np.arange(int(.87*SR))/SR
        rustle=air(len(seconds),78,263)+.39*air(len(seconds),296,677)+.195*air(len(seconds),1125,4140)
        sound=rustle*np.exp(-((seconds-.377)/.172)**2)
        at=(keys[peak]-1)/24
        print('wing',round(at,3),'direction',sign,round(speed[peak],2))
        place(sound,at-.377,db+20*np.log10(abs(speed[peak])/4),RNG.uniform(-.3,.32),.091)

# Natural voices. The nearby pair of notes peak on the two visible bill openings.
pair=recording('Jono-1610570')
for start,stop,at,level,pan,speed,hz,send in [
    (.285,2.102,5.29,-31.62,.19,.994,3670,.78),
    (3.476,4.754,13.85,-32.55,-.647,.986,2970,.71),
    (7.112,9.41,25.361,-27.34,.626,.963,3866,.61),
    (9.715,10.865,31.71,-30.04,-.45,1.028,4150,.49),
    (.285,1.219,38.47,-28.72,-.68,1.02,3352,.648),
    (2.05,3.368,45.833,-26.64,.54,.983,3737,.64),
    (4.79,7.124,54.53,-24.69,.016,.974,3880,.725),
    (7.111,8.125,58.49,-28.334,.22,1.003,3720,.82),
]:
    call(pair,start,stop,at,level,pan,speed,hz,send)
call(recording('Rycenga-885703a'),0,.715,36.417,-12.362,.142,.883,7480,.316)
call(recording('Rycenga-885703b'),0,.581,37.316,-14.912,.169,.945,6890,.345)

# An open courtyard has distinct early wall returns and a short diffuse tail.
seconds=np.arange(round(2.38*SR))/SR
for side in (0,1):
    kernel=air(len(seconds),234,3477)*.009*np.exp(-seconds*3.14)*np.clip((seconds-.073)/.14,0,1)
    for time,gain in [(.046,.174),(.091,.135),(.137,.125),(.237,.079),(.377,.056)]:
        kernel[round(SR*(time+RNG.uniform(-.008,.01)))]+=gain
    field[:,side]+=fftconvolve(court[:,1-side],kernel,mode='full')[:len(t)]
fades=np.sin(np.minimum(1,np.minimum(t/.62,(60-t)/1.023))*pi/2)**2
field*=fades[:,None]
field=band(field,31,16700)
field*=.873/np.max(np.abs(field))
wavfile.write(ASSETS/'Qingxiao.wav',SR,np.rint(field*32767).astype('<i2'))
print('dBFS peak',20*np.log10(np.max(np.abs(field))),'rms',10*np.log10(np.mean(field*field)))

