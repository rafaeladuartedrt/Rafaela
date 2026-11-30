import json, subprocess, sys, urllib.request
VOICE = 'oi8rgjIfLgJRsQ6rbZh3'  # Amanda Kelly
L = ["Esse vídeo vai mudar a sua percepção.", "Achou o caminho?", "Com a descrição de imagens, todo mundo vê.",
     "Ficou de fora dessa conversa?", "Com legenda e Libras, a mensagem chega.", "E se o caminho tivesse degraus?",
     "Com rampa, o caminho é de todos.", "Achou complicado?", "A dificuldade estava na barreira.", "Acessibilidade é direito."]
for i, t in enumerate(L):
    body = {"text": t, "model_id": "eleven_multilingual_v2",
            "previous_text": " ".join(L[max(0, i-2):i]) or None, "next_text": " ".join(L[i+1:i+3]) or None,
            "voice_settings": {"stability": .5, "similarity_boost": .8, "style": .3, "use_speaker_boost": True, "speed": 1.08}}
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), headers={"xi-api-key": "dummy", "Content-Type": "application/json"})
    open(f"l{i+1:02d}.mp3", "wb").write(urllib.request.urlopen(req, timeout=90).read())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"l{i+1:02d}.mp3", "-af",
        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
        "-ar", "48000", "-ac", "1", f"l{i+1:02d}.wav"], check=True)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"l{i+1:02d}.wav"]))
    print(i+1, round(d, 2), t)
