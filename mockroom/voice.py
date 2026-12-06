"""Speech services for the Mock Room: short-lived tokens for the browser's speech-to-text socket, and a relay for
the interviewer's voice.

Keys stay in the .env file at the top of the folder and never reach the page. For speech-to-text the browser streams audio straight to the
vendor (Python's standard library has no WebSocket server, and relaying audio would only add latency), so this
module mints a token that is good for opening one connection in the next minute. For text-to-speech the server
calls the vendor and passes raw 16-bit PCM through as it arrives, so playback starts on the first chunk.
"""
import base64
import datetime as dt
import json
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
USAGE_FILE = Path(__file__).resolve().parent.parent / "data/voice-usage.json"

# Accept the obvious spellings, since the user types these names themselves.
KEY_NAMES = {
    "assemblyai": ("ASSEMBLY_AI_API_KEY", "ASSEMBLYAI_API_KEY"),
    "deepgram": ("DEEPGRAM_API_KEY",),
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "elevenlabs": ("ELEVENLABS_API_KEY", "ELEVEN_LABS_API_KEY"),
}

# Voice services that share another's key: ElevenLabs offers two models on one account.
KEY_OF = {"elevenlabs-v4": "elevenlabs"}
ELEVEN_MODELS = {"elevenlabs": "eleven_v4_turbo", "elevenlabs-v4": "eleven_v4"}
ELEVEN_FREE_CREDITS = 10000  # a month on the free plan; v4 costs 1 credit a character, v4 Turbo half that
GEMINI_FREE_RPD = 10  # free tier, per TTS model (AI Studio's rate-limit page, 2026-11-04); also 3 a minute

TTS_RATE = 24000  # every cloud voice below is asked for 24 kHz mono 16-bit PCM

# Voices worth offering: calm, conversational ones that sound like an engineer on a call, not an announcer.
# Gemini describes its voices by character only; the Deepgram descriptions are Deepgram's own.
# Removed after listening tests: flux-miles-en, aura-2-pluto-en.
VOICES = {
    "gemini": [
        ("Sulafat", "warm"), ("Achird", "friendly"), ("Schedar", "even"), ("Vindemiatrix", "gentle"),
        ("Umbriel", "easy-going"), ("Algieba", "smooth"), ("Charon", "informative"), ("Iapetus", "clear"),
        ("Sadaltager", "knowledgeable"), ("Kore", "firm"), ("Puck", "upbeat"), ("Gacrux", "mature"),
    ],
    "deepgram": [
        ("flux-alexis-en", "Flux, female, composed and calm"),
        ("flux-haley-en", "Flux, female, serene"), ("flux-cole-en", "Flux, male, lively"),
        ("flux-sienna-en", "Flux, female, soothing"),
        ("aura-2-vesta-en", "Aura-2, female, natural and patient"),
        ("aura-2-orion-en", "Aura-2, male, approachable"), ("aura-2-athena-en", "Aura-2, female, calm and professional"),
    ],
    # ElevenLabs' premade voices meant for conversation; ids are ElevenLabs', the descriptions its own labels.
    "elevenlabs": [
        ("cjVigY5qzO86Huf0OWal", "Eric: smooth, trustworthy (male, American)"),
        ("iP95p4xoKVk53GoZ742B", "Chris: charming, down-to-earth (male, American)"),
        ("CwhRBWXzGAHq8TQ4Fs17", "Roger: laid-back, casual (male, American)"),
        ("bIHbv24MWmeRgasZH58o", "Will: relaxed optimist (male, American)"),
        ("SAz9YHcvj6GT2YYXdXww", "River: relaxed, neutral (American)"),
        ("EXAVITQu4vr4xnSDxMaL", "Sarah: mature, reassuring (female, American)"),
        ("XrExE9yKIg1WjnnlVkGX", "Matilda: knowledgeable, professional (female, American)"),
        ("hpp4J3VqNfWAUOO0d1Us", "Bella: professional, warm (female, American)"),
        ("cgSgspJ2msm6clMCkdW9", "Jessica: bright, warm (female, American)"),
        ("Xb7hH8MSUJpSbSDYk0k2", "Alice: clear educator (female, British)"),
    ],
}
VOICES["elevenlabs-v4"] = VOICES["elevenlabs"]
GEMINI_TTS_MODEL = "gemini-3.8-flash-tts"
# One constant delivery for every line, as Google's guidance for voice agents suggests; varying it per sentence makes
# the interviewer sound like a different person each time.
GEMINI_STYLE = "calm, warm, conversational"


def env():
    """Read .env on every call, so a key the user adds takes effect without restarting the room."""
    out = {}
    try:
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():  # -sig: Notepad may add a BOM
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def key(service):
    e = env()
    return next((e[n] for n in KEY_NAMES[KEY_OF.get(service, service)] if e.get(n)), None)


def available():
    return {s: bool(key(s)) for s in KEY_NAMES}


class VoiceError(Exception):
    def __init__(self, message, status=None, detail=""):
        super().__init__(message)
        self.status, self.detail = status, detail


# ---------- free-tier bookkeeping ----------
# The free tiers are small (Gemini: 10 voice requests a day; ElevenLabs: 10,000 credits a month), so the room
# counts what it spends and stops asking a service whose limit is used up, instead of failing on every line.
_usage_lock = threading.Lock()


def _pacific_day():
    # Gemini's daily quota resets at midnight Pacific; PST is close enough for a counter.
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).strftime("%Y-%m-%d")


def _usage():
    try:
        return json.loads(USAGE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def _update_usage(fn):
    with _usage_lock:
        u = _usage()
        fn(u)
        USAGE_FILE.write_text(json.dumps(u, indent=1))


def _note_gemini(limited_until=None):
    def f(u):
        g = u.setdefault("gemini", {})
        if g.get("day") != _pacific_day():
            g.update(day=_pacific_day(), requests=0)
        g["requests"] = g.get("requests", 0) + 1
        if limited_until:
            g["limited_until"] = limited_until
    _update_usage(f)


def _note_eleven(credits):
    def f(u):
        e = u.setdefault("elevenlabs", {})
        month = dt.date.today().strftime("%Y-%m")
        if e.get("month") != month:
            e.update(month=month, credits=0)
        e["credits"] = e.get("credits", 0) + credits
    _update_usage(f)


_eleven_account = {"at": 0, "data": None}


def _eleven_subscription():
    """The account's real credit use and reset date, cached a minute; None without a key or the user_read permission.

    The room's own count misses credits spent anywhere else (the ElevenLabs site, another app) and assumes the
    allowance resets on the 1st, when it resets on the account's billing day; the account knows both.
    """
    if time.time() - _eleven_account["at"] < 60:
        return _eleven_account["data"]
    k, data = key("elevenlabs"), None
    if k:
        req = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k})
        try:
            d = json.load(urllib.request.urlopen(req, timeout=3))
            if isinstance(d.get("character_count"), int) and isinstance(d.get("character_limit"), int):
                data = d
        except (OSError, ValueError):  # no permission, offline, slow: fall back to the room's own count
            pass
    _eleven_account.update(at=time.time(), data=data)
    return data


def _retry_after(detail):
    """Seconds from Google's 'Please retry in 14h9m4s', or None."""
    m = re.search(r"retry in ((?:\d+h)?(?:\d+m)?(?:[\d.]+s)?)", detail)
    if not m or not m.group(1):
        return None
    parts = dict((u, float(n)) for n, u in re.findall(r"([\d.]+)([hms])", m.group(1)))
    return parts.get("h", 0) * 3600 + parts.get("m", 0) * 60 + parts.get("s", 0)


def status():
    """One line per service with a small free tier, for the setup screen."""
    u, out = _usage(), {}
    g = u.get("gemini", {})
    until = g.get("limited_until", 0)
    if until > time.time():
        out["gemini"] = (f"free daily limit used up; back at {dt.datetime.fromtimestamp(until).strftime('%-I:%M %p')}")
    else:
        used = g.get("requests", 0) if g.get("day") == _pacific_day() else 0
        out["gemini"] = f"free tier: {GEMINI_FREE_RPD} requests a day and 3 a minute ({used} used today)"
    sub = _eleven_subscription()
    if sub:
        reset = sub.get("next_character_count_reset_unix")
        when = f"; resets {dt.datetime.fromtimestamp(reset).strftime('%b %-d')}" if isinstance(reset, int) else ""
        plan = "free " if sub.get("tier") == "free" else ""
        out["elevenlabs"] = f"{sub['character_count']:,} of {sub['character_limit']:,} {plan}credits used{when}"
    else:
        e = u.get("elevenlabs", {})
        used = e.get("credits", 0) if e.get("month") == dt.date.today().strftime("%Y-%m") else 0
        out["elevenlabs"] = f"about {used:,} of {ELEVEN_FREE_CREDITS:,} free credits used this month (counted by the room)"
    return out


def _post(url, body, headers, timeout=15):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        # The message stays short for the banner; the full body is kept, since Google's retry time can come late.
        raise VoiceError(f"{url.split('/')[2]} answered {e.code}: {detail[:300]}", e.code, detail)
    except urllib.error.URLError as e:
        raise VoiceError(f"could not reach {url.split('/')[2]}: {e.reason}")


def stt_token(service):
    """A token the browser uses to open one speech-to-text connection. The key itself never leaves this machine."""
    k = key(service)
    if not k:
        raise VoiceError(f"no {service} key in .env (run the setup again to add one)")
    if service == "assemblyai":
        # The token only bounds when the socket may open; the session itself can then run up to 3 hours.
        r = _post("https://token.assemblyai.com/v1/token",
                  {"product": "streaming", "expires_in_seconds": 60, "max_session_duration_seconds": 10800},
                  {"Authorization": k})
        return {"kind": "query", "token": json.load(r)["token"]}
    if service == "deepgram":
        # Deepgram checks the token only at the handshake; the open socket outlives it. Minting one needs a key
        # with the Member role; a default-role key gets 403, and then the page has to use the key itself.
        try:
            r = _post("https://api.deepgram.com/v1/auth/grant", {"ttl_seconds": 60}, {"Authorization": "Token " + k})
            return {"kind": "bearer", "token": json.load(r)["access_token"]}
        except VoiceError as e:
            if " 403" not in str(e):
                raise
            return {"kind": "token", "token": k}
    raise VoiceError(f"{service} has no streaming speech-to-text here")


def tts_chunks(service, voice, text, style=""):
    """Yield raw PCM (16-bit, mono, TTS_RATE) for one stretch of the interviewer's speech."""
    k = key(service)
    if not k:
        raise VoiceError(f"no {service} key in .env (run the setup again to add one)")
    if service == "deepgram":
        version = "v2" if voice.startswith("flux-") else "v1"  # Flux voices live on the v2 endpoint
        r = _post(f"https://api.deepgram.com/{version}/speak?model={voice}&encoding=linear16&sample_rate={TTS_RATE}"
                  "&container=none", {"text": text}, {"Authorization": "Token " + k}, timeout=30)
        while True:
            chunk = r.read(4800)  # 100 ms
            if not chunk:
                return
            yield chunk
    elif service == "gemini":
        yield from _gemini_tts(k, voice, text, style)
    elif service in ELEVEN_MODELS:
        yield from _eleven_tts(k, ELEVEN_MODELS[service], voice, text)
    else:
        raise VoiceError(f"unknown voice service {service}")


def _gemini_tts(k, voice, text, style):
    # The Interactions API: the text is read verbatim, and delivery goes in speech_metadata (style text placed in
    # the prompt itself gets read aloud).
    content = {"type": "text", "text": text,
               "annotations": [{"type": "speech_metadata", "style": style or GEMINI_STYLE}]}
    body = {"model": GEMINI_TTS_MODEL, "input": [{"type": "user_input", "content": [content]}],
            "response_format": {"type": "audio", "mime_type": "audio/l16", "sample_rate": TTS_RATE},
            "generation_config": {"speech_config": [{"voice": voice}]}, "stream": True}
    until = _usage().get("gemini", {}).get("limited_until", 0)
    if until > time.time():
        raise VoiceError("Gemini's free daily limit is used up until "
                         + dt.datetime.fromtimestamp(until).strftime("%-I:%M %p"), 429)
    try:
        r = _post("https://generativelanguage.googleapis.com/v1beta/interactions", body, {"x-goog-api-key": k},
                  timeout=60)
    except VoiceError as e:
        wait = _retry_after(e.detail) if e.status == 429 else None
        # A per-minute limit says "retry in 20s"; only a long wait means the day's quota is gone.
        if wait and wait > 120:
            _note_gemini(limited_until=time.time() + wait)
        raise
    _note_gemini()
    for raw in r:
        line = raw.decode(errors="replace").strip()
        payload = line[5:].strip() if line.startswith("data:") else ""
        if not payload.startswith("{"):
            continue  # event names, keepalives and the closing [DONE]
        delta = json.loads(payload).get("delta") or {}
        if delta.get("type") == "audio" and delta.get("data"):
            yield base64.b64decode(delta["data"])


def _eleven_tts(k, model, voice, text):
    r = _post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/stream?output_format=pcm_{TTS_RATE}",
              {"text": text, "model_id": model}, {"xi-api-key": k}, timeout=30)
    try:
        _note_eleven(int(r.headers.get("character-cost") or 0))
    except ValueError:
        pass
    while True:
        chunk = r.read(4800)
        if not chunk:
            return
        yield chunk
