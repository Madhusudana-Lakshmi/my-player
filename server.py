import json
import os
import asyncio
from fastapi import FastAPI, Response, Request  # <-- Добавлен Request
from fastapi.responses import StreamingResponse, FileResponse, HTMLResponse
from telethon import TelegramClient
import uvicorn

# --- НАСТРОЙКИ ---
API_ID = 32758508
API_HASH = "eb65676277c721ee8f49da2ee05af6c5"
CHANNEL_ID = -1003851843087

app = FastAPI()
client = TelegramClient('my_personal_session', API_ID, API_HASH)

@app.on_event("startup")
async def startup():
    await client.start()
    print("✅ Авторизация успешна. Обновляю библиотеку...")
    
    categories = [
        "Кришна Джанмаштами", "Радхаштами", "Баларама пурнима", 
        "Гаура пурнима", "Нитьянанда Трайодаши", "Нрисимха Чатурдаши", 
        "Дамодара лила", "Адвайта Ачарья", "Раманавами", 
        "Говардхана пуджа", "Святое имя", "Аудиокниги", "Святые", "Разное",
        "Нрисимха Чатурдаши/Записки Демона"
    ]

    # Создаем структуру JSON
    new_library = { "": { "subdirs": [c for c in categories if "/" not in c], "files": [] } }
    for cat in categories:
        if "/" in cat:
            parent, child = cat.split("/")
            if parent not in new_library: new_library[parent] = {"subdirs": [], "files": []}
            if child not in new_library[parent]["subdirs"]: new_library[parent]["subdirs"].append(child)
            new_library[cat] = {"subdirs": [], "files": []}
        elif cat not in new_library:
            new_library[cat] = {"subdirs": [], "files": []}

    print("🚀 Начинаю сканирование альбомов и сообщений...")
    processed_ids = set()

    # Сортируем категории от длинных к коротким, чтобы правильно срабатывали хэштеги
    sorted_cats = sorted(categories, key=len, reverse=True)

    async for message in client.iter_messages(CHANNEL_ID, limit=300):
        if message.id in processed_ids:
            continue

        text = (message.text or "").lower().replace(" ", "")
        
        for cat in sorted_cats:
            hashtag = "#" + cat.replace(" ", "").replace("/", "_").lower()
            
            if hashtag in text:
                messages_to_add = []
                if message.grouped_id:
                    album_messages = await client.get_messages(CHANNEL_ID, ids=None, min_id=message.id-20, max_id=message.id+20)
                    for am in album_messages:
                        if am and am.grouped_id == message.grouped_id:
                            messages_to_add.append(am)
                else:
                    messages_to_add.append(message)

                for m in messages_to_add:
                    if (m.audio or m.voice or m.document) and (m.id not in processed_ids):
                        title = "Без названия"
                        if m.audio and hasattr(m.audio, 'title') and m.audio.title:
                            title = m.audio.title
                        elif m.file and hasattr(m.file, 'name') and m.file.name:
                            title = m.file.name
                        else:
                            title = f"Лекция {m.id}"

                        # ЗАПИСЬ: проверяем существование ключа, чтобы не было KeyError
                        if cat in new_library:
                            new_library[cat]["files"].append({"id": str(m.id), "title": title})
                            processed_ids.add(m.id)
                            print(f"📥 Добавлено: {title} -> {cat}")
                break

    # РАЗВОРАЧИВАЕМ СПИСКИ (чтобы было от 1 до 8)
    for cat in new_library:
        new_library[cat]["files"].reverse()

    with open("library.json", "w", encoding="utf-8") as f:
        json.dump(new_library, f, ensure_ascii=False, indent=4)
    print("✅ Библиотека полностью обновлена и отсортирована!")

@app.get("/", response_class=HTMLResponse)
async def read_index():
    if os.path.exists("index.html"):
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    return "Файл index.html не найден!"

@app.get("/library.json")
async def get_library():
    if os.path.exists("library.json"):
        with open("library.json", "r", encoding="utf-8") as f:
            return json.load(f)
    return {"error": "File not found"}

@app.get("/image")
async def get_image(path: str):
    for ext in [".jpg", ".png", ".jpeg", ".webp", ".JPG"]:
        img_path = f"images/{path}{ext}"
        if os.path.exists(img_path):
            return FileResponse(img_path)
    return Response(status_code=404)

@app.get("/audio")
async def stream_audio(path: str, request: Request): # <-- Добавлен request
    try:
        msg = await client.get_messages(CHANNEL_ID, ids=int(path))
        if msg and msg.media:
            # Улучшение: пытаемся узнать размер файла
            file_size = None
            if hasattr(msg.media, 'document'):
                file_size = msg.media.document.size
            
            async def file_sender():
                async for chunk in client.iter_download(msg.media):
                    yield chunk
            
            headers = {
                "Accept-Ranges": "bytes",
                "Content-Disposition": f'attachment; filename="{path}.mp3"',
            }
            if file_size:
                headers["Content-Length"] = str(file_size)

            return StreamingResponse(file_sender(), media_type="audio/mpeg", headers=headers)
    except Exception as e:
        print(f"Ошибка стриминга: {e}")
    return Response(status_code=404)

if __name__ == "__main__":
    # Берем порт, который дает Render, или 8000 по умолчанию
    port = int(os.environ.get("PORT", 10000)) # Порт 10000 стандартный для Render
    uvicorn.run(app, host="0.0.0.0", port=port)
