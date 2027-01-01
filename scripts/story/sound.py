"""The sound of the film: the music of music.py and, under each shot, what one would hear there, from public/sound. Rain and wind in cloth are made here.
  python sound.py music.wav out.wav        reads the shots with `node`, so cuts and sounds cannot drift apart
"""
import json, os, re, subprocess, sys
import numpy as np

R = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
SOUND = os.path.join(HERE, '../../public/sound')
MUSIC, OUT = sys.argv[1:3]
rng = np.random.default_rng(11)
SHOTS = json.loads(subprocess.run(['node', '--input-type=module', '-e', f"import {{SHOTS}} from '{HERE}/shots.mjs';console.log(JSON.stringify(SHOTS))"], capture_output=True, check=True, text=True).stdout)
AT = {s['id']: s['first'] / 30 for s in SHOTS}
LONG = {s['id']: s['seconds'] for s in SHOTS}
# Where the short sounds begin in their files, from src/sound/clips.ts.
CLIPS = {m[0]: (m[1], json.loads(m[2])) for m in re.findall(r"^  (\w+): \{ file: '([\w.-]+)', at: (\[\[.*?\]\]) \}", open(os.path.join(HERE, '../../src/sound/clips.ts')).read(), re.M)}


def load(path):
    x = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ar', str(R), '-ac', '2', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(x, 'f4').reshape(-1, 2).astype('f8')


files = {}
def file(name):
    if name not in files:
        files[name] = load(os.path.join(SOUND, name))
    return files[name]


def band(x, low=0, high=0):
    F = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / R)[:, None]
    if high: F = F / np.sqrt(1 + (f / high) ** 4)
    if low: F = F * (f / low) ** 2 / np.sqrt(1 + (f / low) ** 4)
    return np.fft.irfft(F, len(x), axis=0)


def level(x, db):
    """Brings a sound to so many decibels below full scale, by its strength and not its peaks."""
    loud = x[np.abs(x).max(1) > np.abs(x).max() * 0.02]
    return x * 10 ** (db / 20) / np.sqrt((loud ** 2).mean())


mix = np.zeros((60 * R, 2))
def put(x, t, pan=0.0):
    i = int(t * R)
    if i < 0: x, i = x[-i:], 0
    x = x[: max(0, len(mix) - i)] * [min(1, 1 - pan), min(1, 1 + pan)]
    mix[i : i + len(x)] += x


def bed(shot, x, db, start=0.0, early=0.45, late=0.55, pan=0.0, wide=True):
    """Lies under a whole shot. It comes a little before the cut and leaves a little after it."""
    n = int((LONG[shot] + early + late) * R)
    a = int(start * R)
    while len(x) < a + n + R:
        k = int(0.8 * R)  # The end flows into the beginning.
        r = np.linspace(0, 1, k)[:, None]
        x = np.vstack([x[:-k], x[-k:] * np.sqrt(1 - r) + x[:k] * np.sqrt(r), x[k:]])
    y = level(x[a : a + n], db)
    if wide: y = np.column_stack([y[:, 0], np.roll(y[:, 1], int(0.011 * R))])
    for side, seconds in ((0, early * 2), (1, late * 2)):
        k = min(int(seconds * R), n // 2)
        if not k: continue
        r = np.sin(np.linspace(0, np.pi / 2, k))[:, None]
        if side == 0: y[:k] *= r
        else: y[-k:] *= r[::-1]
    put(y, AT[shot] - early, pan)


def one(name, k, db, shot, t, pan=0.0, high=0):
    f, at = CLIPS[name]
    start, long = at[k % len(at)]
    x = file(f)[int(start * R) : int((start + long) * R)].copy()
    if high: x = band(x, high=high)
    k = int(0.004 * R)
    x[:k] *= np.linspace(0, 1, k)[:, None]
    x[-4 * k :] *= np.linspace(1, 0, len(x[-4 * k :]))[:, None]
    put(level(x, db), AT[shot] + t, pan)


def steps(shot, db, pace, pan=0.0, kind='concrete', first=0.1):
    t = first
    k = int(rng.integers(6))
    while t < LONG[shot] - 0.1:
        one(kind, k, db + rng.normal(0, 1.5), shot, t + rng.normal(0, 0.015), pan + rng.normal(0, 0.08))
        k += 1 + int(rng.integers(3)); t += pace


def passing(name, shot, db, middle, width, way=1):
    """A vehicle that comes, passes and is gone."""
    x = file(name); n = int(width * 2 * R)
    x = np.vstack([x] * (n // len(x) + 1))[:n].copy()
    t = np.linspace(-1, 1, n)[:, None]
    x *= np.exp(-(t * 2.1) ** 2) * (np.cos(t * np.pi / 2) ** 0.5)
    x = level(x, db) * np.hstack([1 - 0.7 * np.clip(way * t, -1, 1), 1 + 0.7 * np.clip(way * t, -1, 1)])
    put(x, AT[shot] + middle - width)


def room(x, seconds, wet):
    n = int(seconds * R)
    h = rng.normal(0, 1, (n, 2)) * np.exp(-6.9 * np.arange(n) / n)[:, None]
    h = band(h, high=3500); h /= np.sqrt((h ** 2).sum(0))
    F = len(x) + n
    return np.vstack([x, np.zeros((n, 2))]) + np.fft.irfft(np.fft.rfft(x, F, axis=0) * np.fft.rfft(h, F, axis=0), F, axis=0) * wet


def cloth(seconds):
    """Flags that flap: dull noise in quick beats that swell with the wind."""
    n = int(seconds * R); t = np.arange(n) / R
    beat = np.abs(np.sin(2 * np.pi * (3.1 * t + 0.5 * np.sin(1.7 * t)))) ** 5 * (0.55 + 0.45 * np.sin(1.1 * t + 1))
    return band(rng.normal(0, 1, (n, 2)), 120, 900) * (0.12 + beat)[:, None]


def rain(seconds):
    n = int(seconds * R)
    hiss = band(rng.normal(0, 1, (n, 2)), 400, 5200)
    drops = np.zeros((n, 2))
    for _ in range(int(seconds * 130)):
        i = int(rng.integers(n - 900)); k = np.arange(900)
        f = rng.uniform(900, 3800)
        drops[i : i + 900] += (np.sin(2 * np.pi * f * k / R) * np.exp(-k / rng.uniform(40, 170)) * rng.exponential(1))[:, None] * [1 - rng.random() * 0.8, 1 - rng.random() * 0.8]
    return level(hiss, -20) + level(drops, -25)


L = lambda name: file(name + '.mp3')
half = 60 / 34

bed('gate', L('avenue'), -29, 2)
bed('gate', L('sparrows'), -37, 1)
passing('jeepney.mp3', 'gate', -26.5, 1.9, 2.3, 1)
passing('motorcycle.mp3', 'gate', -30, 5.2, 1.7, -1)

bed('walk', L('leaves'), -37, 1); bed('walk', L('talk'), -32, 2)
for who, pace in ((0, 0.53), (1, 0.55), (2, 0.52)): steps('walk', -30 - who, pace, (who - 1) * 0.3, first=0.08 + who * 0.17)
one('sparrow', 1, -32, 'walk', 0.9, -0.5); one('sparrow', 4, -33, 'walk', 3.4, 0.6)

bed('flags', cloth(8), -33); bed('flags', L('leaves'), -35, 5); bed('flags', L('avenue'), -44, 8)
one('bulbul', 0, -30, 'flags', 0.7, 0.5); one('bulbul', 2, -32, 'flags', 3.3, -0.4)

bed('plaza', L('talk'), -28, 7); bed('plaza', L('leaves'), -39, 3); steps('plaza', -37, 0.55, -0.5)

bed('hero', L('leaves'), -35, 8); bed('hero', L('talk'), -35, 11); steps('hero', -33, 0.55, 0.0); steps('hero', -36, 0.52, 0.25, first=0.3)
one('sparrow', 5, -32, 'hero', 1.3, 0.5); one('sparrow', 2, -33, 'hero', 3.6, -0.5)

bed('courtyard', L('leaves'), -36, 2); bed('courtyard', band(L('talk'), high=1400), -37, 4)
one('dove', 1, -29, 'courtyard', 0.8, -0.3); one('bulbul', 1, -34, 'courtyard', 2.2, 0.6)

# The rally, by the moments at which the ball turns around in campus.json.
clock = next(s for s in SHOTS if s['id'] == 'volleyball')['events']['volleyball']
bed('volleyball', room(L('talk'), 1.2, 0.8), -35, 1)
for name, k, t, db, pan in (('dig', 1, 10.3, -23, 0.3), ('set', 2, 11.7, -29, 0.15), ('serve', 0, 12.8, -20, 0.1), ('bounce', 0, 13.7, -23, -0.3)): one(name, k, db, 'volleyball', t - clock, pan)
for k, t in ((0, 10.15), (3, 10.9), (1, 12.2), (4, 13.2)): one('squeak', k, -35, 'volleyball', t - clock, rng.uniform(-0.4, 0.4))
one('whistle', 0, -31, 'volleyball', 13.85 - clock, 0.2)
one('cheer', 0, -27.5, 'volleyball', 13.75 - clock)
one('applause', 0, -30.5, 'volleyball', 13.9 - clock)

bed('field', room(L('speaker'), 0.9, 0.5), -33, 3); bed('field', L('leaves'), -42, 0)
one('applause', 1, -30, 'field', 0.15); one('cheer', 0, -33, 'field', 1.0, 0.3)

bed('grill', L('sizzle'), -25, 1, pan=-0.2); bed('grill', L('talk'), -31, 9); bed('grill', L('avenue'), -42, 4)
for k, t, pan in ((1, 0.5, 0.4), (3, 1.5, 0.5), (2, 2.6, 0.2)): one('plate', k, -35, 'grill', t, pan)

bed('forum', room(L('speaker'), 1.8, 0.9), -29, 2, early=0.3, late=0.2)
f, at = CLIPS['applause']
x = file(f)[int(at[0][0] * R) : int((at[0][0] + 3.2) * R)].copy(); k = int(0.5 * R)
x[:k] *= np.linspace(0, 1, k)[:, None]; x[-2 * k :] *= np.linspace(1, 0, 2 * k)[:, None]
put(level(room(x, 1.8, 0.9), -27), AT['forum'] + 0.75)

bed('rain', rain(6), -26, early=0.5, late=1.1); bed('rain', L('avenue'), -31, 6); passing('car.mp3', 'rain', -30, 2.0, 1.9, -1)

bed('lokal', L('leaves'), -36, 4); bed('lokal', L('night'), -39, 2)
one('bulbul', 1, -31, 'lokal', 0.9, -0.4); one('dove', 0, -33, 'lokal', 2.0, 0.4)

bed('night', L('night'), -25.5, 6, early=0.8, late=0); bed('night', L('talk'), -41, 5, late=0); steps('night', -38, 0.56, 0.05)

fade = int(1.3 * R)
mix[-fade:] *= (np.cos(np.linspace(0, np.pi, fade)) * 0.5 + 0.5)[:, None]
mix[: R // 3] *= np.linspace(0, 1, R // 3)[:, None]
mix = band(mix, low=45)
music = load(MUSIC)[: len(mix)]
music = np.vstack([music, np.zeros((len(mix) - len(music), 2))])
# The opening and the last chords are played softly, so they are brought up a little.
when = np.arange(len(music)) / R
music *= 10 ** ((2.5 + np.interp(when, [0, 5.5, 7.5, 47, 50, 53, 60], [5, 5, 0, 0, 3, 6, 8])) / 20)[:, None]
total = mix + music
raw = total.astype('f4').tobytes()
IN = ['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-']


def loudness(filters=''):
    out = subprocess.run(IN + ['-af', filters + 'ebur128=peak=true', '-f', 'null', '-'], input=raw, capture_output=True).stderr.decode()
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)[-1])


# Up to -14 LUFS. Few peaks reach the limit; it works at four times the rate, so that nothing between the samples gets over it.
gain = -14 - loudness()[0]
for _ in range(4):
    chain = f'volume={gain}dB,aresample=192000,alimiter=limit=0.80:attack=4:release=90:level=false,aresample={R}'
    now, peak = loudness(chain + ',')
    gain += -14 - now
print('loudness', now, 'LUFS, true peak', peak, 'dBTP, gain', round(gain, 1))
subprocess.run(IN + ['-af', chain, '-c:a', 'pcm_s24le', '-y', OUT], input=raw, capture_output=True, check=True)
# Each part alone, to look at.
for name, part in (('places', mix), ('music', music)):
    subprocess.run(IN + ['-y', OUT.replace('.wav', f'_{name}.wav')], input=part.astype('f4').tobytes(), capture_output=True, check=True)
