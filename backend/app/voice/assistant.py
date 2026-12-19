from typing import Optional

def transcribe_file(path: str) -> str:
    try:
        import whisper
        model = whisper.load_model("base")
        r = model.transcribe(path)
        return r.get("text", "")
    except Exception as e:
        return f"[stt unavailable: {e}]"

def speak(text: str) -> str:
    try:
        import pyttsx3
        eng = pyttsx3.init()
        eng.say(text)
        eng.runAndWait()
        return "spoken"
    except Exception as e:
        return f"[tts unavailable: {e}]"
