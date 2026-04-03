import json
import os
from fastapi import FastAPI, Response
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from telethon import TelegramClient
import uvicorn

# --- ТВОИ ДАННЫЕ ---
API_ID = 32758508
API_HASH = "eb65676277c721ee8f49da2ee05af6c5"
BOT_TOKEN = "8218017357:AAHtE6OkowGHvf6rjZ-EMxUL2NPa5T30AHc"
CHANNEL_ID = -1003851843087 

app = FastAPI()
# Используем ту же сессию, что и раньше
client = TelegramClient('bot_session', API_ID, API_HASH)

@app.on_event("startup")
async def startup():
    await client.start(bot_token=BOT_TOKEN)
    print("✅ Сервер запущен! Стриминг включен.")

@app.get("/library.json")
async def get_library():
    if os.path.exists("library.json"):
        with open("library.json", "r", encoding="utf-8") as f:
            return json.load(f)
    return {"error": "Library not found"}

@app.get("/audio")
async def stream_audio(path: str):
    try:
        # Извлекаем ID сообщения из пути
        msg_id = int(path.split('/')[-1]) if '/' in path else int(path)
        
        # Получаем объект сообщения из Telegram
        msg = await client.get_messages(CHANNEL_ID, ids=msg_id)
        
        if msg and msg.media:
            # Генератор для пошагового скачивания и отправки данных
            async def file_sender():
                async for chunk in client.iter_download(msg.media):
                    yield chunk

            # Возвращаем поток данных сразу
            return StreamingResponse(file_sender(), media_type="audio/mpeg")
        
        return Response(status_code=404)
    except Exception as e:
        print(f"Ошибка стриминга: {e}")
        return Response(status_code=500)

# Раздача фронтенда (убедись, что index.html в той же папке)
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)