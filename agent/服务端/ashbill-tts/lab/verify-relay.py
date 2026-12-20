"""Run from the installed relay. Test the public API, never select a backend."""
import hashlib, io, json, sys, time, urllib.request, wave
from pathlib import Path
from array import array

label = sys.argv[1]
state = Path("/var/lib/ashbill-tts")
phrases = {
    "home": "まもなく、新島駅に到着します。お出口は左側です。",
    "hot": "まもなく、新島駅に到着します。お出口は右側です。",
    "off": "まもなく、新島駅に到着します。お出口は両側です。",
    "back": "まもなく、新島駅に到着します。お忘れ物にご注意ください。",
}
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
req = urllib.request.Request("http://127.0.0.1:18791/v1/audio/speech",
    data=json.dumps(dict(input=phrases[label], model="gpt-sovits-v2proplus",
                         voice="shizuka", response_format="wav")).encode(),
    headers={"Content-Type":"application/json",
             "Authorization":"Bearer "+(state/"api.key").read_text().strip()})
start = time.monotonic()
with opener.open(req, timeout=90) as response:
    data = response.read()
    elapsed = time.monotonic() - start
    engine = response.headers["X-TTS-Engine"]
    cache = response.headers["X-TTS-Cache"]
with wave.open(io.BytesIO(data)) as f:
    assert (f.getframerate(), f.getsampwidth(), f.getnchannels()) == (32000, 2, 1)
    duration = f.getnframes()/32000
    samples = array("h", f.readframes(f.getnframes()))
    assert len(samples)==f.getnframes() and duration > 1 and max(samples)>100
print(label, engine, cache, round(elapsed, 3), 's', duration, 's WAV',
      hashlib.sha256(data).hexdigest()[:16], flush=True)
assert engine == ("cpu" if label == "off" else "home") and cache == "miss"
