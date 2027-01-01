# Generate Edge TTS clips for episodes into cache/edge/<key>.mp3.
# Runs on GitHub Actions (network to Microsoft is blocked in the Claude sandbox).
#   python3 engine/edge_gen.py episodes/*.py [--variants] [--dry]
import sys, os, asyncio, importlib.util, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from voices import VOICES, VARIANTS, voice_for, spoken_text, edge_key, CACHE_EDGE

def lines(path):
    spec = importlib.util.spec_from_file_location('ep', path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for sc in m.EP['scenes']:
        for b in sc['beats']:
            if 'say' in b:
                yield b.get('voice', b['say'][0]), spoken_text(b['say'])

async def make(cfg, text, out, sem):
    import edge_tts
    async with sem:
        for attempt in range(5):
            try:
                tmp = out + '.part'
                await edge_tts.Communicate(text, cfg['voice'], rate=cfg['rate'], pitch=cfg['pitch']).save(tmp)
                if os.path.getsize(tmp) < 500: raise RuntimeError('empty audio')
                os.replace(tmp, out); return
            except Exception as e:
                print('retry', attempt, text[:30], e); await asyncio.sleep(2 + attempt * 3)
        raise SystemExit(f'failed: {text}')

async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('eps', nargs='+'); ap.add_argument('--variants', action='store_true'); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    os.makedirs(CACHE_EDGE, exist_ok=True)
    todo = {}
    for ep in a.eps:
        for char, text in lines(ep):
            cfgs = [voice_for(char)]
            if a.variants: cfgs += list(VARIANTS.get(char, {}).values())
            for cfg in cfgs:
                out = os.path.join(CACHE_EDGE, edge_key(cfg, text) + '.mp3')
                if not os.path.exists(out): todo[out] = (cfg, text)
    print(f'{len(todo)} clips missing')
    if a.dry:
        for out, (c, t) in todo.items(): print(' ', c['voice'], t)
        sys.exit(1 if todo else 0)
    sem = asyncio.Semaphore(4)
    await asyncio.gather(*(make(c, t, o, sem) for o, (c, t) in todo.items()))

asyncio.run(main())
