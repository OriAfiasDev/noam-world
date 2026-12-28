# Voice casting for "העולם של נועם": Microsoft Edge neural Hebrew voices.
# voice/rate/pitch go to the TTS service (GitHub Actions); k is a local
# formant+pitch shift applied after (k>1 = younger/smaller).
import os, re, hashlib

AVRI, HILA = 'he-IL-AvriNeural', 'he-IL-HilaNeural'

VOICES = {
    'noam':    dict(voice=AVRI, rate='+6%',  pitch='+40Hz', k=1.12),  # Ori picked sample B (Dec 28)
    'yoav':    dict(voice=AVRI, rate='+8%',  pitch='+35Hz', k=1.10),
    'maayan':  dict(voice=HILA, rate='-2%',  pitch='+28Hz', k=1.15),
    'roi':     dict(voice=AVRI, rate='-6%',  pitch='+8Hz',  k=1.02),
    'dad':     dict(voice=AVRI, rate='-4%',  pitch='-8Hz',  k=0.97),
    'mom':     dict(voice=HILA, rate='+0%',  pitch='+0Hz',  k=1.00),
    'teacher': dict(voice=HILA, rate='-8%',  pitch='+12Hz', k=1.00),
}
# alternative casts, chosen with env NOAM_VOICE_<CHAR>=<variant> (used for voice samples)
VARIANTS = {
    'noam': {'a': dict(voice=HILA, rate='+6%', pitch='-12Hz', k=1.06)},
}

def voice_for(char):
    v = os.environ.get(f'NOAM_VOICE_{char.upper()}')
    if v and v in VARIANTS.get(char, {}):
        return VARIANTS[char][v]
    return VOICES.get(char, VOICES['noam'])

EMOJI = re.compile('[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F]')
HEB = re.compile('[\u05D0-\u05EA]')

def spoken_text(say):
    """say = [char, text] or [char, text, extra]. extra is used for TTS only if it is Hebrew
    (e.g. the line with niqqud for correct reading); old episodes had phonemes there."""
    t = say[1]
    if len(say) > 2 and say[2] and HEB.search(say[2]):
        t = say[2]
    return EMOJI.sub('', t).strip()

def edge_key(cfg, text):
    return hashlib.md5(f"{cfg['voice']}|{cfg['rate']}|{cfg['pitch']}|{text}".encode()).hexdigest()

CACHE_EDGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'edge')
