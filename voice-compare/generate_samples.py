"""Genera las muestras para el comparador de voces (un MP3 por frase y voz).

Uso (PowerShell):
  $env:AZURE_SPEECH_KEY = "..."; $env:AZURE_SPEECH_REGION = "eastus"
  $env:ELEVENLABS_API_KEY = "..."; $env:EL_VOICE_1 = "<voice_id>"; $env:EL_VOICE_2 = "<voice_id>"
  python generate_samples.py

Cada proveedor es opcional: si faltan sus variables, se omite. Los MP3 quedan en ./samples.
"""
import os
import pathlib
import urllib.request
import json

PHRASES = {
    "p1": "Morning, everyone. Yesterday I finished the login page and fixed two bugs in the checkout flow. "
          "Today I'm going to start on the password reset. No blockers for now.",
    "p2": "Yesterday I finished the login page and fixed two bugs in the checkout flow.",
    "p3": "No blockers for now.",
}
AZURE = {
    "az-andrew": "en-US-AndrewNeural",
    "az-ava": "en-US-AvaNeural",
    "az-andrew-ml": "en-US-AndrewMultilingualNeural",
    "az-ava-ml": "en-US-AvaMultilingualNeural",
}
OUT = pathlib.Path(__file__).parent / "samples"
OUT.mkdir(exist_ok=True)


def post(url, data, headers):
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read()


def azure():
    key, region = os.environ.get("AZURE_SPEECH_KEY"), os.environ.get("AZURE_SPEECH_REGION")
    if not (key and region):
        print("Azure omitido (faltan AZURE_SPEECH_KEY / AZURE_SPEECH_REGION)")
        return
    url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
    for pid, text in PHRASES.items():
        for vid, voice in AZURE.items():
            ssml = (f"<speak version='1.0' xml:lang='en-US'><voice name='{voice}'>"
                    f"{text.replace('&', '&amp;').replace('<', '&lt;')}</voice></speak>")
            audio = post(url, ssml.encode(), {
                "Ocp-Apim-Subscription-Key": key,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3",
                "User-Agent": "voice-compare",
            })
            (OUT / f"{pid}__{vid}.mp3").write_bytes(audio)
            print("ok", pid, vid)


def elevenlabs():
    key = os.environ.get("ELEVENLABS_API_KEY")
    voices = {"el-1": os.environ.get("EL_VOICE_1"), "el-2": os.environ.get("EL_VOICE_2")}
    if not key or not any(voices.values()):
        print("ElevenLabs omitido (faltan ELEVENLABS_API_KEY / EL_VOICE_1)")
        return
    for pid, text in PHRASES.items():
        for vid, voice_id in voices.items():
            if not voice_id:
                continue
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128"
            body = json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode()
            audio = post(url, body, {"xi-api-key": key, "Content-Type": "application/json"})
            (OUT / f"{pid}__{vid}.mp3").write_bytes(audio)
            print("ok", pid, vid)


if __name__ == "__main__":
    azure()
    elevenlabs()
