import io
import re
import edge_tts
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Neural Seslendirici Pro")
app.mount("/static", StaticFiles(directory="static"), name="static")

class TTSRequest(BaseModel):
    text: str
    voice: str = "tr-TR-AhmetNeural"
    rate: int = 0
    pitch: int = 0
    natural_pauses: bool = True

def preprocess_natural_speech(text: str) -> str:
    # Noktalama ve paragraf sonlarına doğal nefes duraklamaları ekler
    text = re.sub(r'\n+', ' ... ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

@app.get("/")
async def read_index():
    return FileResponse("static/index.html")

@app.post("/api/tts")
async def generate_speech(req: TTSRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Metin boş olamaz.")

    processed_text = preprocess_natural_speech(req.text) if req.natural_pauses else req.text.strip()
    rate_str = f"{req.rate:+d}%"
    pitch_str = f"{req.pitch:+d}Hz"

    try:
        communicate = edge_tts.Communicate(
            text=processed_text,
            voice=req.voice,
            rate=rate_str,
            pitch=pitch_str
        )
        audio_stream = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_stream.write(chunk["data"])
        audio_stream.seek(0)
        return StreamingResponse(
            audio_stream,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "inline; filename=seslendirme.mp3"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
