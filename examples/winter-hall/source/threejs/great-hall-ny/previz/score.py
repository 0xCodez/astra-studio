"""Original score and spatial cues for the uninterrupted 36 second camera track."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'tools/sound/synth.py').is_file())
sys.path.insert(0, str(ROOT / 'tools/sound'))
import mix
import synth

out = ROOT / 'renders/great-hall-ny/previz'
out.mkdir(parents=True, exist_ok=True)
grid = json.loads(Path(__file__).with_name('timing.json').read_text())
rate = synth.SAMPLE_RATE
duration = grid['duration']
length = round(duration * rate)
random = np.random.default_rng(31122026)
tau = np.pi * 2
time = synth.time_axis(length, rate)
beats = grid['beat']
start, midnight = grid['bells408']
arrival = grid['star792'][0]
hits = np.arange(start, midnight + beats / 2, beats)
db = synth.db_to_gain

def fade(t, left, right):
    u = np.clip((t-left)/(right-left), 0, 1)
    return u*u*(3-2*u)

def envelope(t, attack, release):
    return fade(t, 0, attack) * (1-fade(t, t[-1]-release, t[-1]))

def mono(bus, signal, when, level, pan=0):
    mix.place(bus, synth.to_stereo(synth.normalize(signal, 0), pan)*db(level), round(when*rate))

def hz(note):
    return 440 * 2**((note-69)/12)

def tap(bus, when, note, level, sustain, pan, material='harp'):
    """Plucked strings, crystal and the softer celeste have separate decays."""
    ratios, gains = {
        'harp': ([1,2.002,3.005,4.015,5.031],[1,.48,.19,.09,.06]),
        'celeste': ([1,2.001,3.988,5.421,7.96],[1,.34,.31,.14,.08]),
        'glass': ([1,1.003,2.734,4.68,7.508],[1,.43,.19,.12,.038]),
    }[material]
    t=synth.time_axis(round(rate*sustain*5.1),rate)
    strike = .009 if material=='harp' else .004
    voice = np.zeros_like(t)
    for index,(ratio,amplitude) in enumerate(zip(ratios,gains)):
        curve = np.exp(-t*(1+index*.62)/sustain)
        start_pitch=.0055*np.minimum(.048,t)*np.exp(-t*42)
        voice+=amplitude*curve*np.sin(tau*hz(note)*ratio*(t+start_pitch))
    voice+=.031*random.standard_normal(len(t))*np.exp(-t*136)
    mono(bus,voice*envelope(t,strike,.085),when,level,pan)

def section(bus, when, stop, note, level, pan, timbre):
    """Individually phased bowed strings, with quieter vowel resonances above."""
    t=synth.time_axis(round(rate*(stop-when)),rate)
    freq=hz(note)
    voice=np.zeros_like(t)
    for detune in (-.0027,-.00034,.00174):
        phase=random.uniform(0,tau)
        cycles=freq*(1+detune)*t+.000075*freq*np.sin(phase+tau*random.uniform(4.38,5.22)*t)
        for partial in range(1,9):
            weight=1/partial**1.46
            if timbre=='choir':
                band=freq*partial
                weight=(.13+np.exp(-((band-586)/158)**2)+.74*np.exp(-((band-1052)/197)**2)
                        +.16*np.exp(-((band-2380)/331)**2))/partial**.79
            body=1+.08*np.sin(t*random.uniform(1.4,3.7)+phase)
            voice+=weight*body*np.sin(tau*partial*cycles+random.uniform(-np.pi,np.pi))
    breath=min(.69,(stop-when)*.31)
    voice*=envelope(t,breath,min(1.03,(stop-when)*.41))
    mono(bus,voice,when,level,pan)

def space(source):
    """Stereo early reflections, then a decorrelated, progressively darker tail."""
    result=np.zeros_like(source)
    for delay,gain,flip in [(.037,.146,1),(.061,.13,-1),(.079,.098,-1),(.126,.077,1),(.157,.055,-1)]:
        mix.place(result,source[::flip]*gain,round(delay*rate))
    decay_time=2.96
    t=synth.time_axis(round(rate*decay_time),rate)
    padded=1<<(length+len(t)-1).bit_length()
    for channel in range(2):
        impulse=np.zeros_like(t)
        for cutoff,decay,strength in [(1190,2.97,.83),(5270,1.75,.33)]:
            noise=synth.spectral_filter(random.standard_normal(len(t)),rate,lambda f: 1/(1+(f/cutoff)**3))
            part=noise*np.exp(-6.91*t/decay)*fade(t,.04,.079)
            impulse+=strength*part/max(1.e-9,np.linalg.norm(part))
        dry=source[channel]*.78+source[1-channel]*.22
        wet=np.fft.irfft(np.fft.rfft(dry,padded)*np.fft.rfft(impulse,padded),padded)
        result[channel]+=wet[:length]*.43
    return result

def bell(fundamental,seconds):
    partials=((.5,.40,1.16),(1,1,.95),(1.192,.36,.75),(1.5,.26,.7),(2.015,.73,.51),
              (2.74,.32,.33),(3.81,.22,.24),(5.41,.17,.13))
    t=synth.time_axis(round(rate*seconds),rate)
    sound=np.zeros((2,len(t)))
    for index,(ratio,level,decay) in enumerate(partials):
        env=synth.envelope_ad(len(t),rate,.005,decay*seconds/3.7)
        for channel,detune in enumerate([-.00085,.00085]):
            frequency=fundamental*ratio*(1+detune*(index%3))
            sound[channel]+=level*np.sin(tau*frequency*t)*env
    # The struck crown speaks before the deeper, longer ringing body.
    accent=1+.77*np.exp(-((t-.014)/.018)**2)
    return synth.normalize(synth.fade_edges(sound*accent,rate,.01))

# The room and wind follow the camera. No guide clicks in this mix.
air=[dict(t=0,preset='drone',gain=-28,dur=duration,fade_in=.68,fade_out=2.4,
          params=dict(root=hz(38),brightness=.19,air=.08)),
     dict(t=midnight,preset='wind',gain=-28,dur=duration-midnight,fade_in=.46,fade_out=2.1,
          params=dict(low=283,high=1597,whistle=.028))]
for cue,index,span,level,direction in [
    ('table48',1,1.5,-23,1),('sparks240',0,1.44,-23,-1),('wall288',1,1.8,-30,1),
    ('cloud504',0,1.96,-23,-1),('dive576',0,2.98,-21,1),('flash672',0,2.34,-26,-1),
]:
    air.append(dict(t=grid[cue][index],preset='whoosh',align='center',dur=span,gain=level,
                    params=dict(peak=.5,f_low=125,f_high=2350,pan_from=-.63*direction,pan_to=.63*direction)))
air.append(dict(t=midnight,preset='impact',gain=-12,dur=2.16,params=dict(weight=49)))
fx=mix.render_cues(dict(cues=air,seed=200921,duration=duration),verbose=False)
for centre,span,count,pan in [(1.45,2.82,16,-.4),(10.25,3.06,105,.4),(16.82,5.12,127,.54)]:
    for _ in range(count):
        u=random.uniform(-1,1)
        onset=centre+u*span/2
        t=synth.time_axis(round(rate*random.uniform(.023,.148)),rate)
        wood=np.sin(tau*random.uniform(310,1500)*t*np.exp(-5.1*t))
        pop=(.46*wood+random.standard_normal(len(t)))*np.exp(-t*random.uniform(58,214))
        volume=random.uniform(-42,-26)-11*u*u
        mono(fx,pop*envelope(t,.0006,.005),onset,volume,pan+random.uniform(-.26,.24))

strings=np.zeros_like(fx)
keys=np.zeros_like(fx)
bells=np.zeros_like(fx)
# D minor and its relative major under the tables. At midnight F rises
# to F sharp, while the note D in the bells carries through the modulation.
chords=[
    (0,4,[38,45,53,57,64]),(4,8,[34,41,50,57,62]),(8,10,[41,48,53,57,64]),
    (10,12,[36,43,52,55,62]),(12,15,[31,38,50,58,65]),(15,17,[33,40,52,57,61]),
    (17,20,[38,45,53,57,64]),(20,23,[34,41,50,57,65]),(23,25,[31,38,50,53,58]),
    (25,27.36,[33,40,52,57,61]),(28,32,[38,45,54,57,64]),(32,36,[38,45,50,54,57,64,69]),
]
for onset,release,notes in chords:
    for i,note in enumerate(notes):
        level=[-17.2,-23.4,-22.1,-23,-24,-25,-27][i]
        if onset>=start and onset<midnight: level-=3.5
        section(strings,max(0,onset-.34)+i*.017,min(duration,release+.52),note,
                level,[-.07,.15,-.56,.48,-.24,.35,.58][i],'string')
    if onset<start:
        pattern=[1,2,3,4,2,4,3,2]
        for step in range(round((release-onset)*2)):
            tap(keys,onset+.045+.5*step,notes[pattern[step%8]],-23+1.6*(step%4==0),
                .53,(-.38 if step%2 else .21),'harp')
for note,pan in [(54,.31),(57,-.35),(62,.14),(69,-.53)]:
    section(strings,midnight-.06,35.811,note,-21.93,pan,'choir')
for onset,note,level in [
    (.25,74,-15.6),(1.25,81,-18),(1.75,79,-19.2),(2.56,76,-17.5),(3.5,69,-19),
    (4.25,74,-15.8),(5.26,77,-18),(5.736,81,-19.4),(6.5,82,-17.1),(7.23,81,-20),
    (8,84,-16.5),(9,81,-18.6),(10.42,79,-18),(11.28,76,-20),(12.08,74,-16.3),
    (12.8,77,-19),(13.25,82,-18.4),(14.25,81,-17.4),(15.5,76,-19.1),(16.24,73,-18.2),
    (17.43,74,-22),(19.49,69,-23.5),(20.6,77,-23),(21.5,81,-23.1),(23.3,82,-23),
    (24.4,79,-22.6),(25.34,76,-23),(26.38,73,-22.7),
    (28.44,74,-16),(29.45,81,-19),(29.95,83,-18.7),(30.55,78,-17),
    (31.3,76,-19),(31.82,81,-20),(32.4,85,-20),(33,86,-15.3),(34.18,81,-20.2),
]:
    tap(keys,onset,note,level,.74,.37*np.sin(onset*.74),'celeste')
tap(keys,grid['tree144'][0]+2,93,-19,.87,.13,'glass')
for cue,notes,level in [('emberFlight',[76,79,84,86,88,91],-28),
                        ('crownDust',[77,81,86,89,93,98],-28),
                        ('treeWave672',[74,78,81,86,88,90,93,98],-25)]:
    a,b=grid[cue]
    for i in range(19):
        q=i/18
        note=notes[min(len(notes)-1,round(q*(len(notes)-1)+random.random()))]
        tap(keys,a+.1+q*(b-a-.13),note,level+random.uniform(-5,1),.39,
            .68*np.sin(q*tau+.61),'glass')
for i,note in enumerate([86,93,98,102,105]):
    tap(keys,arrival+i*.075,note,-19-i*1.7,.606,.44*np.cos(i*1.74),'glass')
regular=bell(hz(62),3.7)
final=bell(hz(62),6)
for onset in hits:
    closing=onset==midnight
    mix.place(bells,(final if closing else regular)*db(-3.74 if closing else -6.3),round(onset*rate))

music=strings+keys
rest=music+fx+space(keys+strings*.48+bells*.57+fx*.225)
breath=1-.48*fade(time,26.15,27.48)*(1-fade(time,27.98,28.33))
rest*=breath
for onset in hits:
    mask=(time>onset-.039)&(time<onset+.15)
    rest[:,mask]*=1-.32*np.exp(-((time[mask]-onset-.021)/.057)**2)
full=(rest+bells)*envelope(time,.105,1.76)
gain=db(-1.4)/np.max(abs(full))
limited,reduction=mix.limit(full*gain,rate,-1.2)
synth.write_wav(str(out/'score.wav'),limited,bits=24)
manifest=dict(sample_rate=rate,frames=length,peak_dbfs=float(20*np.log10(np.max(abs(limited)))),
              bells=[round(x*grid['fps']) for x in hits],star_frame=round(arrival*grid['fps']),
              guide_clicks=0,max_gain_reduction_db=float(reduction))
(out/'score.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(manifest)
for onset in hits:
    offset=round(rate*onset)
    delta=np.argmax(np.max(abs(limited[:,offset:offset+rate//5]),axis=0))
    print(f'F{round(onset*grid["fps"])} +{delta/rate*grid["fps"]:.3f} frames')
