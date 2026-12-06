# Voice stack for the Mock Room (researched 2026-11)

Condensed from three research passes. Vendor latency figures are vendor claims; no public benchmark tests accented
English or CS jargon, so the speech-to-text choice is best settled by a bake-off on your own voice.

## Verdict
Keep the cascade: speech-to-text -> Claude -> text-to-speech. Speech-to-speech models (Gemini Live, OpenAI Realtime /
GPT-Live, Grok voice) sound more human but lose what the interviewer is for: rigorous probing on a long rubric,
private notes and tags, reading code, and a full-length transcript for the scorecard. Gemini Live caps audio sessions
at 15 minutes and compresses older context with a sliding window, which drops early-interview evidence
[V](https://aistudio.google.com/docs/live-api/session-management.md). The usual flaws of a browser-only voice loop
come from Chrome's components (silence-only turn ending, no vocabulary biasing, robotic voice), not from the cascade.

## Speech-to-text (sized for heavy use: about 1,400 min a month)
| Engine | Why | Free tier |
|---|---|---|
| AssemblyAI Universal-3.6 Pro Realtime | Free-text `prompt` (the interviewer's last question) plus up to 100 keyterms, both updatable mid-stream; end-of-turn reads the transcript; silence limits adjustable mid-stream. AA-WER 3.0 to 3.1% for U3.x Pro | $50 credit at $0.45/h covers about 110 h [V](https://www.assemblyai.com/pricing) |
| Deepgram Flux | Built-in end-of-turn model, `eot_timeout_ms` up to 60 s for thinking pauses, keyterms (no free-text prompt). Nova-3 AA-WER 5.2% | $200 non-expiring credit [V](https://deepgram.com/pricing) |
| Gemini 3.5 Transcribe Live | 1,000-term vocabulary, $0 tier | Free, but free-tier data is used to improve Google products; 10-minute session cap; no documented silence tuning |
| Groq Whisper large-v3-turbo | Per-turn upload, 224-token prompt, no streaming | Free, 8 h a day |
Not usable: Wispr Flow (API is enterprise-only, by contact) [V](https://api-docs.wisprflow.ai/introduction); Claude
Code's voice dictation (vendor undisclosed, only behind a claude.ai login) [V](https://code.claude.com/docs/en/voice-dictation).
Anthropic has no public speech API. Local models on a typical laptop CPU (no NVIDIA GPU) are too slow or too
inaccurate for live turns.

## Text-to-speech (sized for about 300k characters a month)
Artificial Analysis Speech Arena Elo, read 2026-11-04 [S](https://artificialanalysis.ai/text-to-speech/leaderboard).
| Voice | Elo (rank) | Streaming | Cost at that usage |
|---|---|---|---|
| ElevenLabs v4 | 1334 (#1) | WebSocket (Flash verified) | about $24 a month |
| Cartesia Sonic 3.6 | 1293 (#4) | WebSocket, text streams in | $49 plan |
| Gemini 3.8 Flash TTS | 1282 (#5) | Audio streams out; text in per call | Free tier too small for a round (below); paid about $4 a month [V](https://aistudio.google.com/docs/pricing) |
| Inworld TTS-2 | 1266 (#9) | WebSocket, text streams in | about $7.50 a month [V](https://inworld.ai/pricing) |
| Rime Coda v2 | 1108 (#43) | WebSocket | $50 a month free plan covers it [V](https://rime.ai/pricing) |
| Deepgram Aura-2 | not ranked | WebSocket | Same $200 credit |
| Kokoro-82M (local, in Chrome) | 1061 | Local | Free; sounds like narration |
Claude's own app voice is reported (unconfirmed by Anthropic) to use ElevenLabs.

## Turn-taking
A pause to think must never end the candidate's turn. Use the engine's end-of-turn model with long silence limits,
never end a turn while the candidate is typing in the editor, and keep Ctrl+Enter as an explicit hand-off.

## Measured (2026-11-04)
- **Gemini TTS free tier:** AI Studio's rate-limit page showed every TTS model (3.8 Flash, 3.8 Flash Lite, 3.1
  Flash, 2.5 Flash) at 3 requests a minute and 10 a day; the API's own 429 said the same. A round needs dozens, so
  Gemini needs billing to be usable: about $0.14 a round at $9 per million audio tokens (25 tokens a second of
  speech, about 10 minutes of interviewer speech a round), doubling on 2027-01-01. Paid-tier data is not used to
  improve Google's products. First audio about 1.9 to 2.2 s.
- **ElevenLabs free plan:** 10,000 credits a month. v4 costs 1 credit a character, v4 Turbo and v3 Conversational
  0.5 (from the API's `/v1/models`). First audio: v4 2.2 s, v4 Turbo 0.35 to 0.7 s.
- **Interviewer speech per round:** 140 to 470 characters a minute across trial rounds (least in React, most in
  voice-only rounds; short rounds overstate it). So a 45-minute round is roughly 7,000 to 15,000 characters: about
  one round a month on v4's free credits, two on v4 Turbo.
- **Deepgram:** Flux voices 0.5 to 0.8 s to first audio, Aura-2 about 0.8 s. The $200 credit covers TTS and STT for
  months of practice.
- **Kokoro (kokoro-js, WASM):** 35 s to load the first time, then 6.1 s to make 1.8 s of speech: too slow. Dropped.
- **Speech-to-text bake-off:** on one speaker's interview-style speech with technical terms, AssemblyAI
  Universal-3.6 Pro had the fewest word errors and caught the most technical terms, then Deepgram Flux, then
  Chrome's built-in recognition. Vocabulary hints made no measurable difference on either engine. Accents differ,
  so run your own before paying.
