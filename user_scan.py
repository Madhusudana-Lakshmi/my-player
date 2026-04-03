from telethon import TelegramClient
import json
import asyncio

# Твои данные
API_ID = 32758508
API_HASH = "eb65676277c721ee8f49da2ee05af6c5"
CHANNEL_ID = -1003851843087

client = TelegramClient('my_personal_session', API_ID, API_HASH)

async def main():
    print("🚀 Запускаю сканер... Ищу аудио в канале.")
    # Структура, которую ждет наш красивый index.html
    library = {"": {"subdirs": [], "files": []}}
    
    async for message in client.iter_messages(CHANNEL_ID):
        if message.audio:
            # Берем первую строчку текста сообщения как имя папки
            folder_name = message.message.split('\n')[0][:30] if message.message else "Общее"
            
            if folder_name not in library:
                library[folder_name] = {"subdirs": [], "files": []}
                if folder_name not in library[""]["subdirs"]:
                    library[""]["subdirs"].append(folder_name)
            
            track_title = message.file.name or f"Track_{message.id}.mp3"
            library[folder_name]["files"].append({
                "title": track_title,
                "id": str(message.id)
            })
            print(f"✅ Добавлено: {track_title} в папку [{folder_name}]")

    with open('library.json', 'w', encoding='utf-8') as f:
        json.dump(library, f, ensure_ascii=False, indent=4)
    print("\n🎉 Готово! Файл library.json обновлен. Теперь запускай server.py")

with client:
    client.loop.run_until_complete(main())