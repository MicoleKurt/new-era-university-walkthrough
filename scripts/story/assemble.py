"""Joins the clips of the shots, lays the words over them and adds the sound.
  python assemble.py CLIPS TITLES sound.wav out.mp4 [width height fps]      CLIPS holds gate.mp4 or its parts gate_0000.mp4, gate_0106.mp4 ...
"""
import glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
clips, titles, sound, out = sys.argv[1:5]
W, H, FPS = (int(v) for v in sys.argv[5:8]) if len(sys.argv) > 5 else (1080, 1920, 30)
SHOTS = json.loads(subprocess.run(['node', '--input-type=module', '-e', f"import {{SHOTS}} from '{HERE}/shots.mjs';console.log(JSON.stringify(SHOTS))"], capture_output=True, check=True, text=True).stdout)
inputs, chains, names = [], [], []
for s in SHOTS:
    whole = f"{clips}/{s['id']}.mp4"
    parts = [whole] if os.path.exists(whole) else sorted(glob.glob(f"{clips}/{s['id']}_[0-9]*.mp4"))
    assert parts, s['id']
    here = []
    for p in parts:
        here.append(f'[{len(inputs)}:v]'); inputs.append(p)
    n = s['frames'] if FPS == 30 else round(s['seconds'] * FPS)
    look = f",{s['develop']}" if s.get('develop') else ''
    join = f"{''.join(here)}concat=n={len(here)}:v=1:a=0," if len(here) > 1 else here[0]
    chains.append(f"{join}scale={W}:{H}:flags=lanczos,fps={FPS},trim=end_frame={n},setpts=PTS-STARTPTS{look},setsar=1[{s['id']}]")
    names.append(f"[{s['id']}]")
# Words: file, moment they begin to come, moment they are gone, seconds that each takes.
end = SHOTS[-1]['first'] / 30
WORDS = [('open', 0.7, 4.9, 0.9), ('end', end + 1.0, 60.5, 1.0), ('honest', end + 2.2, 60.5, 1.0)]
k = len(inputs)
chains.append(f"{''.join(names)}concat=n={len(names)}:v=1:a=0[film]")
last = 'film'
for i, (name, a, b, f) in enumerate(WORDS):
    chains.append(f"[{k + i}:v]format=rgba,scale={W}:{H},fps={FPS},fade=in:st={a}:d={f}:alpha=1,fade=out:st={b - f}:d={f}:alpha=1[w{i}];[{last}][w{i}]overlay=eof_action=pass:format=auto[o{i}]")
    last = f'o{i}'
chains.append(f"[{last}]fade=in:st=0:d=0.5,fade=out:st=59.0:d=0.95,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]")
command = ['ffmpeg', '-y', '-v', 'error', '-stats']
for p in inputs: command += ['-i', p]
for name, *_ in WORDS: command += ['-loop', '1', '-framerate', str(FPS), '-t', '60', '-i', f'{titles}/{name}.png']
command += ['-i', sound, '-filter_complex', ';'.join(chains), '-map', '[v]', '-map', f'{k + len(WORDS)}:a', '-frames:v', str(60 * FPS), '-t', '60',
            '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.2', '-preset', 'slow', '-b:v', '10M', '-maxrate', '14M', '-bufsize', '20M', '-g', str(FPS * 2), '-bf', '2',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', out]
subprocess.run(command, check=True)
