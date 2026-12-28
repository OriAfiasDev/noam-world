# Audio for "העולם של נועם": Edge neural Hebrew TTS (via GitHub Actions), synthesized SFX and music.
import numpy as np, subprocess, os, hashlib, wave, re, tempfile

SR = 44100
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'tts')
os.makedirs(CACHE, exist_ok=True)

from voices import voice_for, edge_key, CACHE_EDGE

class MissingTTS(Exception): pass

def read_wav(path):
    with wave.open(path) as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1: a = a.reshape(-1, ch).mean(1)
    return a, sr

def tts(char, text):
    """Edge neural voice clip (made on GitHub Actions) + local shift. Raises MissingTTS."""
    cfg = voice_for(char)
    src = os.path.join(CACHE_EDGE, edge_key(cfg, text) + '.mp3')
    if not os.path.exists(src):
        raise MissingTTS(f'{char}: {text}')
    k = cfg['k']
    key = hashlib.md5(f"{src}|{k}|e2".encode()).hexdigest()
    out = os.path.join(CACHE, key + '.wav')
    if not os.path.exists(out):
        trim = 'silenceremove=start_periods=1:start_threshold=-45dB'
        af = f'aresample=24000,asetrate={int(24000 * k)},aresample={SR},atempo={1 / k:.4f},highpass=f=80,{trim},areverse,{trim},areverse'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', af, '-ac', '1', out], check=True)
    a, sr = read_wav(out)
    pk = np.abs(a).max() or 1
    return a * (0.85 / pk), []

# ---------------- SFX ----------------
def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-4))
    return e

def tone(freq, dur, kind='sine'):
    t = np.arange(int(dur * SR)) / SR
    f = freq(t) if callable(freq) else np.full_like(t, freq)
    ph = 2 * np.pi * np.cumsum(f) / SR
    if kind == 'square': return np.sign(np.sin(ph)) * 0.5
    if kind == 'tri': return 2 / np.pi * np.arcsin(np.sin(ph))
    return np.sin(ph)

def noise(dur, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, int(dur * SR))

def lowpass(x, a=0.1):
    y = np.empty_like(x); acc = 0.0
    # vectorised one-pole via cumulative approach in chunks
    out = np.zeros_like(x); s = 0.0
    for i in range(0, len(x), 4096):
        seg = x[i:i + 4096]
        for j, v in enumerate(seg):
            s += a * (v - s); out[i + j] = s
    return out

def sfx(name):
    if name == 'slap':
        n = noise(0.12, 1) * env(int(0.12 * SR), 0.001, 0.03)
        return np.clip(n * 1.4, -1, 1) * 0.9
    if name == 'boing':
        d = 0.7
        f = lambda t: (330 * np.exp(-t * 2.2) + 110) * (1 + 0.08 * np.sin(2 * np.pi * 14 * t))
        return tone(f, d, 'tri') * env(int(d * SR), 0.005, 0.35) * 0.7
    if name == 'pop':
        d = 0.12; f = lambda t: 500 + 2500 * t * 8
        return tone(f, d) * env(int(d * SR), 0.001, 0.04) * 0.6
    if name == 'coin':
        a = tone(988, 0.08, 'square') * env(int(0.08 * SR), 0.001, 0.2)
        b = tone(1319, 0.3, 'square') * env(int(0.3 * SR), 0.001, 0.12)
        return np.concatenate([a, b]) * 0.25
    if name == 'whoosh':
        d = 0.6; n = noise(d, 3)
        e = np.sin(np.pi * np.arange(len(n)) / len(n)) ** 2
        return np.convolve(n, np.ones(30) / 30, 'same') * e * 0.8
    if name == 'ding':
        d = 0.9
        return (tone(1568, d) + 0.4 * tone(3136, d)) * env(int(d * SR), 0.002, 0.3) * 0.35
    if name == 'sting':
        out = np.zeros(int(1.4 * SR))
        for i, f in enumerate([523, 659, 784, 1047]):
            s = (tone(f, 0.5, 'tri') + 0.3 * tone(f * 2, 0.5)) * env(int(0.5 * SR), 0.003, 0.18)
            o = int(i * 0.12 * SR); out[o:o + len(s)] += s * 0.35
        return out
    if name == 'rain':
        d = 2.6; n = noise(d, 7)
        n = np.convolve(n, np.ones(6) / 6, 'same')
        e = np.minimum(1, np.minimum(np.arange(len(n)) / (0.3 * SR), (len(n) - np.arange(len(n))) / (0.4 * SR)))
        drops = np.zeros(len(n)); rng = np.random.default_rng(4)
        for p in rng.integers(0, len(n) - 2000, 70):
            drops[p:p + 1500] += tone(rng.uniform(900, 1800), 1500 / SR) * env(1500, 0.001, 0.01) * 0.5
        return (n * 0.35 + drops) * e
    if name == 'sad':
        out = np.zeros(int(2.0 * SR))
        for i, f in enumerate([392, 370, 349, 330]):
            s = tone(lambda t, f=f: f * (1 - 0.03 * t), 0.5 if i < 3 else 0.9, 'tri') * env(int((0.5 if i < 3 else 0.9) * SR), 0.01, 0.4)
            o = int(i * 0.32 * SR); out[o:o + len(s)] += s * 0.35
        return out
    if name == 'zip':
        d = 0.25; return tone(lambda t: 300 + 3000 * t, d, 'square') * env(int(d * SR), 0.001, 0.1) * 0.15
    if name == 'thud':
        d = 0.3; return tone(lambda t: 90 * np.exp(-t * 4) + 40, d) * env(int(d * SR), 0.001, 0.12) * 0.9
    if name == 'tick':
        d = 0.05; return tone(2000, d, 'square') * env(int(d * SR), 0.0005, 0.01) * 0.25
    if name == 'gasp':
        d = 0.35; n = noise(d, 9); return np.convolve(n, np.ones(12) / 12, 'same') * env(int(d * SR), 0.05, 0.15) * 0.6
    raise KeyError(name)

# ---------------- music ----------------
def music(duration, seed=1, bpm=104, gain=0.13, mood='happy'):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; n = int(duration * SR); out = np.zeros(n + SR * 2)
    root = 261.63
    prog = [0, 7, 9, 5] if mood == 'happy' else [9, 5, 0, 7]
    scale = [0, 2, 4, 7, 9, 12, 14, 16]
    nb = int(duration / beat) + 1
    pluck = lambda f, d, v: (tone(f, d, 'tri') + 0.25 * tone(f * 2, d)) * env(int(d * SR), 0.003, d * 0.35) * v
    melody = [rng.choice(scale) if rng.random() < 0.7 else None for _ in range(32)]
    for b in range(nb):
        t0 = int(b * beat * SR); bar = (b // 4) % 4; ch = prog[bar]
        bf = root / 2 * 2 ** (ch / 12)
        s = pluck(bf, beat * 0.9, 0.55); out[t0:t0 + len(s)] += s
        if b % 2 == 1:
            for iv in (0, 4, 7):
                s = pluck(root * 2 ** ((ch + iv) / 12), beat * 0.5, 0.12); out[t0:t0 + len(s)] += s
        for h in range(2):
            m = melody[(b * 2 + h) % 32]
            if m is None: continue
            f = root * 2 * 2 ** ((ch + m) / 12) if mood == 'happy' else root * 2 * 2 ** ((m) / 12)
            o = t0 + int(h * beat / 2 * SR); s = pluck(f, beat * 0.45, 0.22); out[o:o + len(s)] += s
        if b % 2 == 0:
            k = tone(lambda t: 120 * np.exp(-t * 18) + 45, 0.15) * env(int(0.15 * SR), 0.001, 0.05) * 0.5
            out[t0:t0 + len(k)] += k
    out = out[:n]
    fade = int(1.5 * SR); out[-fade:] *= np.linspace(1, 0, fade)
    return out / (np.abs(out).max() + 1e-9) * gain

def write_wav(path, a):
    a = np.clip(a, -1, 1)
    st = np.stack([a, a], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
