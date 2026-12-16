import asyncio
import random
import os
import io
import qrcode
import datetime
from telethon import TelegramClient, events, errors
from telethon.sessions import StringSession

api_id = int(os.environ.get("TG_API_ID", 123456))
api_hash = os.environ.get("TG_API_HASH", "your_api_hash")

DEFAULT_DELAY_MIN = 5
DEFAULT_DELAY_MAX = 15

LATIN_LOOKALIKE = {
    'а': ['a'], 'А': ['A'], 'в': ['B'], 'В': ['B'], 'е': ['e'], 'Е': ['E'], 'к': ['k'], 'К': ['K'],
    'м': ['m'], 'М': ['M'], 'н': ['H'], 'Н': ['H'], 'о': ['o'], 'О': ['O'], 'р': ['p'], 'Р': ['P'],
    'с': ['c', 's'], 'С': ['C', 'S'], 'т': ['T'], 'Т': ['T'], 'у': ['y'], 'У': ['Y'], 'х': ['x'], 'Х': ['X'],
    'ш': ['W'], 'Ш': ['W'], 'ь': ['b'], 'Ь': ['b'], 'г': ['r'], 'Г': ['R'], 'д': ['d'], 'Д': ['D'],
    'л': ['l'], 'Л': ['L'], 'п': ['n'], 'П': ['N'], 'ф': ['f'], 'Ф': ['F'], 'ц': ['u'], 'Ц': ['U'],
    'ч': ['4'], 'Ч': ['4'], 'я': ['R'], 'Я': ['R'],
}

ZAGLO_MAP = {
    'а': ['ä', 'á', 'à', 'â', 'α', 'å', 'ã'], 'А': ['Ä', 'Á', 'À', 'Â', 'Α', 'Å', 'Ã'],
    'б': ['ƀ', 'ҍ', 'þ', 'ɓ'], 'Б': ['Ɓ', 'Ҍ', 'Þ', 'Ƃ'], 'в': ['в', 'ѵ', 'β', 'ʙ'], 'В': ['В', 'Ѵ', 'Β', 'ʙ'],
    'г': ['г', 'ğ', 'ǵ', 'ɠ'], 'Г': ['Г', 'Ğ', 'Ǵ', 'Ɠ'], 'д': ['д', 'đ', 'ď', 'δ'], 'Д': ['Д', 'Đ', 'Ď', 'Δ'],
    'е': ['ё', 'é', 'è', 'ë', 'ê', 'ε', 'е'], 'Е': ['Ё', 'É', 'È', 'Ë', 'Ê', 'Ε', 'Е'],
    'ё': ['е', 'ë', 'é', 'è', 'ê'], 'Ё': ['Е', 'Ë', 'É', 'È', 'Ê'], 'ж': ['ж', 'ž', 'ƶ', 'ĵ'], 'Ж': ['Ж', 'Ž', 'Ƶ', 'Ĵ'],
    'з': ['з', 'ž', 'ź', 'ƶ', 'ʒ'], 'З': ['З', 'Ž', 'Ź', 'Ƶ', 'Ʒ'], 'и': ['и', 'í', 'ì', 'î', 'ï', 'ι', 'u'], 'И': ['И', 'Í', 'Ì', 'Î', 'Ï', 'Ι', 'U'],
    'й': ['й', 'ý', 'ÿ', 'ĵ', 'j'], 'Й': ['Й', 'Ý', 'Ÿ', 'Ĵ', 'J'], 'к': ['к', 'κ', 'ķ', 'ƙ', 'k'], 'К': ['К', 'Κ', 'Ķ', 'Ƙ', 'K'],
    'л': ['л', 'λ', 'ľ', 'ł'], 'Л': ['Л', 'Λ', 'Ľ', 'Ł'], 'м': ['м', 'ṃ', 'm'], 'М': ['М', 'Ṃ', 'M'],
    'н': ['н', 'ñ', 'ń', 'η', 'h'], 'Н': ['Н', 'Ñ', 'Ń', 'Η', 'H'], 'о': ['ø', 'ö', 'ó', 'ò', 'ô', 'õ', 'ѳ', 'σ', 'ο'], 'О': ['Ø', 'Ö', 'Ó', 'Ò', 'Ô', 'Õ', 'Ѳ', 'Σ', 'Ο'],
    'п': ['п', 'π', 'þ', 'p'], 'П': ['П', 'Π', 'Þ', 'P'], 'р': ['р', 'ρ', 'ř', 'ŕ', 'p'], 'Р': ['Р', 'Ρ', 'Ř', 'Ŕ', 'P'],
    'с': ['с', 'ş', 'ś', 'š', 'ς', 'c'], 'С': ['С', 'Ş', 'Ś', 'Š', 'Σ', 'C'], 'т': ['т', 'τ', 'ť', 'ţ', 't'], 'Т': ['Т', 'Τ', 'Ť', 'Ţ', 'T'],
    'у': ['у', 'ü', 'ú', 'ù', 'û', 'υ', 'y'], 'У': ['У', 'Ü', 'Ú', 'Ù', 'Û', 'Υ', 'Y'], 'ф': ['ф', 'φ', 'ƒ', 'f'], 'Ф': ['Ф', 'Φ', 'Ƒ', 'F'],
    'х': ['х', 'χ', '×', 'x'], 'Х': ['Х', 'Χ', '×', 'X'], 'ц': ['ц', 'ç', 'ć', 'c'], 'Ц': ['Ц', 'Ç', 'Ć', 'C'],
    'ч': ['ч', 'č', 'ç', 'ĉ'], 'Ч': ['Ч', 'Č', 'Ç', 'Ĉ'], 'ш': ['ш', 'š', 'ş', 'ω'], 'Ш': ['Ш', 'Š', 'Ş', 'Ω'],
    'щ': ['щ', 'ŝ', 'ş', 'ω'], 'Щ': ['Щ', 'Ŝ', 'Ş', 'Ω'], 'ъ': ['ъ', 'ʺ', 'ˮ'], 'Ъ': ['Ъ', 'ʺ', 'ˮ'],
    'ы': ['ы', 'ý', 'ÿ', 'y'], 'Ы': ['Ы', 'Ý', 'Ÿ', 'Y'], 'ь': ['ь', 'ʹ', 'ʼ'], 'Ь': ['Ь', 'ʹ', 'ʼ'],
    'э': ['э', 'é', 'è', 'ë', 'ε', 'e'], 'Э': ['Э', 'É', 'È', 'Ë', 'Ε', 'E'], 'ю': ['ю', 'ü', 'ú', 'û', 'yu'], 'Ю': ['Ю', 'Ü', 'Ú', 'Û', 'Yu'],
    'я': ['я', 'ý', 'ÿ', 'ya'], 'Я': ['Я', 'Ý', 'Ÿ', 'Ya'],
}

session_file = 'my_session'
client = TelegramClient(session_file, api_id, api_hash)
client.parse_mode = 'html'

ACTIVE_CHATS = {}
_suffix_queue = []
REPLY_CHATS = set()
LAST_OPPONENT_MSG = {}
HOUR_NOTIFIED = {}

REPLY_MAP = {
    'да': 'Пизда 🤣',
    'пошел нахуй': 'Кусай захуй 😂',
    'иди нахуй': 'Кусай захуй 😂',
    'нет': 'Минет 😂',
    'але': 'Хуем по лбу не дало 🤣',
    'ало': 'Хуем по лбу не дало 🤣',
    'я': 'Головка от хуя 🤣',
    'сын шлюхи': 'поплачь 🫩',
}

def escape_html(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def inject(text):
    chars = list(text)
    zaglo_pos = [i for i, c in enumerate(chars) if c in ZAGLO_MAP]
    random.shuffle(zaglo_pos)
    for pos in zaglo_pos[:random.randint(1, 3)]:
        chars[pos] = random.choice(ZAGLO_MAP[chars[pos]])
    latin_pos = [i for i, c in enumerate(chars) if c in LATIN_LOOKALIKE]
    random.shuffle(latin_pos)
    for pos in latin_pos[:random.randint(1, 4)]:
        chars[pos] = random.choice(LATIN_LOOKALIKE[chars[pos]])
    return ''.join(chars)

def load_prefixes():
    items = []
    try:
        with open('prefix.txt', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '|' in line:
                    num, text = line.split('|', 1)
                    items.append((int(num.strip()), text.strip()))
                else:
                    items.append((0, line))
    except FileNotFoundError:
        print("Файл prefix.txt не найден!")
    return items

def load_suffixes():
    items = []
    try:
        with open('suffix.txt', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    items.append(line)
    except FileNotFoundError:
        print("Файл suffix.txt не найден!")
    return items

def next_prefix(count):
    items = load_prefixes()
    if not items:
        return None
    exact = [t for n, t in items if n == count]
    if exact:
        return random.choice(exact)
    universal = [t for n, t in items if n == 0]
    if universal:
        return random.choice(universal)
    return random.choice([t for _, t in items])

def next_suffix():
    global _suffix_queue
    if not _suffix_queue:
        items = load_suffixes()
        if not items:
            return None
        _suffix_queue = items[:]
        random.shuffle(_suffix_queue)
    return _suffix_queue.pop(0)

def build_message(left, right, mentions):
    if '...' not in left:
        head = left + ' ' + ' '.join(mentions)
    else:
        parts = left.split('...')
        slots = len(parts) - 1
        result = parts[0]
        idx = 0
        for i in range(slots):
            if i == slots - 1:
                chunk = mentions[idx:]
            else:
                chunk = mentions[idx:idx + max(1, len(mentions) // slots)]
            result += ' '.join(chunk) + parts[i + 1]
            idx += len(chunk)
        head = result
    return f"{head} // {right}".strip()

def st_media():
    if os.path.exists('st.gif'):
        return 'st.gif'
    if os.path.exists('st.mp4'):
        return 'st.mp4'
    return None

def timer_media():
    if os.path.exists('timer.gif'):
        return 'timer.gif'
    if os.path.exists('timer.mp4'):
        return 'timer.mp4'
    return None

async def make_target(raw):
    if raw.startswith('@'):
        try:
            user = await client.get_entity(raw)
            name = user.first_name or user.username or raw[1:]
            return user.id, escape_html(name)
        except Exception:
            return None, escape_html(raw)
    try:
        uid = int(raw)
        user = await client.get_entity(uid)
        name = user.first_name or user.username or str(uid)
        return uid, escape_html(name)
    except Exception:
        uid = int(raw)
        return uid, str(uid)

async def parse_st_args(raw):
    targets = []
    timer_val = None
    if raw:
        for p in raw.split():
            if p.startswith('@'):
                targets.append(await make_target(p))
            elif p.lstrip('-').isdigit():
                if p.startswith('-') or len(p) > 6:
                    targets.append(await make_target(p))
                else:
                    timer_val = int(p)
    return targets, timer_val

def format_targets(targets):
    return ", ".join(name for _, name in targets)

def build_full_text(left, right, targets):
    if len(targets) == 1 and targets[0][0]:
        uid, name = targets[0]
        left_clean = inject(left).replace('...', name)
        right_clean = inject(right)
        body = f"{left_clean} // {right_clean}".strip()
        return f'<a href="tg://openmessage?user_id={uid}">{body}</a>'
    mentions = [
        f'<a href="tg://openmessage?user_id={uid}">{name}</a>' if uid else name
        for uid, name in targets
    ]
    return build_message(inject(left), inject(right), mentions)

def build_suffix_only(targets):
    right_clean = inject(next_suffix() or "")
    if len(targets) == 1 and targets[0][0]:
        uid, name = targets[0]
        body = f"✰ {right_clean} {name} ✰".strip()
        return f'<a href="tg://openmessage?user_id={uid}">{body}</a>'
    mentions = [
        f'<a href="tg://openmessage?user_id={uid}">{name}</a>' if uid else name
        for uid, name in targets
    ]
    return f"✰ {right_clean} {' '.join(mentions)} ✰".strip()

HELP_TEXT = """<b>Меню юзербота</b>

<b>Запуск цикла</b>
<code>.st @user [n]</code> — prefix + suffix, задержка n (дефолт 5–15 сек)
<code>.stl @user [n]</code> — только suffix
<code>.sp</code> — остановить цикл в этом чате
<code>.ss</code> — статус активных чатов

<i>Если команда вызвана РЕПЛАЕМ на сообщение — бот отвечает реплаем.
Без реплая — шлёт обычным сообщением.</i>

<b>Авто-ответы</b>
<code>.r &lt;id&gt;</code> — вкл. в указанном чате
<code>.r off &lt;id&gt;</code> — выкл. в указанном чате
<code>.r list</code> — список триггер-слов
<code>.r add слово - ответ</code> — добавить триггер
<code>.r del N</code> — удалить триггер по номеру

<b>Информация</b>
<code>.id</code> / <code>.айди</code> — реплай → данные человека
<code>.id</code> без реплая → ID чата
"""

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.help$'))
async def cmd_help(event):
    if os.path.exists('help.gif'):
        await client.send_file(event.chat_id, 'help.gif', caption=HELP_TEXT, parse_mode='html')
        await event.delete()
    elif os.path.exists('help.mp4'):
        await client.send_file(event.chat_id, 'help.mp4', caption=HELP_TEXT, parse_mode='html')
        await event.delete()
    else:
        await event.edit(HELP_TEXT, parse_mode='html')

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.st(?:\s+(.*))?$'))
async def cmd_start(event):
    raw = event.pattern_match.group(1)
    chat_id = event.chat_id
    targets, timer_val = await parse_st_args(raw)
    if not targets:
        await event.edit("Укажи цели: .st @user1 или .st @user1 45")
        return
    reply_msg = await event.get_reply_message()
    message_id = reply_msg.id if reply_msg else None
    use_reply = reply_msg is not None
    ACTIVE_CHATS[chat_id] = {
        "targets": targets, "mode": "prefix_suffix",
        "reply": use_reply, "message_id": message_id, "delay": timer_val,
    }
    delay_msg = f"{timer_val} сек." if timer_val else "по умолчанию (5-15 сек)"
    lines = "\n".join(f"{i+1}. {name}" for i, (_, name) in enumerate(targets))
    reply_str = "с реплаем" if use_reply else "без реплая"
    status_text = f"Цели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: prefix + suffix, {reply_str}"
    media = st_media()
    if media:
        kwargs = {'caption': status_text, 'parse_mode': 'html'}
        if use_reply and message_id:
            kwargs['reply_to'] = message_id
        await client.send_file(chat_id, media, **kwargs)
        await event.delete()
    else:
        await event.edit(status_text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.stl(?:\s+(.*))?$'))
async def cmd_start_l(event):
    raw = event.pattern_match.group(1)
    chat_id = event.chat_id
    targets, timer_val = await parse_st_args(raw)
    if not targets:
        await event.edit("Укажи цели: .stl @user1 или .stl @user1 45")
        return
    reply_msg = await event.get_reply_message()
    message_id = reply_msg.id if reply_msg else None
    use_reply = reply_msg is not None
    ACTIVE_CHATS[chat_id] = {
        "targets": targets, "mode": "suffix_only",
        "reply": use_reply, "message_id": message_id, "delay": timer_val,
    }
    delay_msg = f"{timer_val} сек." if timer_val else "по умолчанию (5-15 сек)"
    lines = "\n".join(f"{i+1}. {name}" for i, (_, name) in enumerate(targets))
    reply_str = "с реплаем" if use_reply else "без реплая"
    status_text = f"Цели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: только suffix, {reply_str}"
    media = st_media()
    if media:
        kwargs = {'caption': status_text, 'parse_mode': 'html'}
        if use_reply and message_id:
            kwargs['reply_to'] = message_id
        await client.send_file(chat_id, media, **kwargs)
        await event.delete()
    else:
        await event.edit(status_text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.sp$'))
async def cmd_stop(event):
    chat_id = event.chat_id
    if chat_id in ACTIVE_CHATS:
        del ACTIVE_CHATS[chat_id]
        LAST_OPPONENT_MSG.pop(chat_id, None)
        HOUR_NOTIFIED.pop(chat_id, None)
        await event.edit("Цикл отправки остановлен в этом чате.")
    else:
        await event.edit("В этом чате цикл не запущен.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.ss$'))
async def cmd_status(event):
    if not ACTIVE_CHATS:
        text = "Статус: нет активных чатов."
    else:
        text = "Статус\nАктивные чаты:\n"
        for cid, data in ACTIVE_CHATS.items():
            delay_str = f"{data['delay']} сек." if data['delay'] else "дефолт"
            targets_str = format_targets(data['targets'])
            mode_str = "suffix" if data.get("mode") == "suffix_only" else "prefix+suffix"
            reply_str = "реплай" if data.get("reply") else "без реплая"
            text += f"- Чат {cid} | {mode_str} | {reply_str} | Задержка: {delay_str} | Цели: {targets_str}\n"
    media = None
    if os.path.exists('ss.gif'):
        media = 'ss.gif'
    elif os.path.exists('ss.mp4'):
        media = 'ss.mp4'
    if media:
        await client.send_file(event.chat_id, media, caption=text)
        await event.delete()
    else:
        await event.edit(text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.(id|айди)$'))
async def cmd_get_id(event):
    reply_msg = await event.get_reply_message()
    if not reply_msg:
        await event.edit(f"ID этого чата: {event.chat_id}")
        return
    sender = await reply_msg.get_sender()
    if not sender:
        await event.edit("Не удалось получить данные отправителя.")
        return
    user_id = sender.id
    username = f"@{sender.username}" if sender.username else "нет юзернейма"
    first_name = sender.first_name or "Без имени"
    text = (
        f"Данные пользователя:\n"
        f"Имя: {escape_html(first_name)}\n"
        f"Юзернейм: {username}\n"
        f"ID: {user_id}\n"
        f"ID чата: {event.chat_id}"
    )
    await event.edit(text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+(-?\d+)$'))
async def cmd_reply_on_id(event):
    chat_id = int(event.pattern_match.group(1))
    REPLY_CHATS.add(chat_id)
    await event.edit(f"Авто-ответы включены в чате {chat_id}")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+off\s+(-?\d+)$'))
async def cmd_reply_off_id(event):
    chat_id = int(event.pattern_match.group(1))
    REPLY_CHATS.discard(chat_id)
    await event.edit(f"Авто-ответы выключены в чате {chat_id}")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+list$'))
async def cmd_reply_list(event):
    if not REPLY_MAP:
        await event.edit("Список авто-ответов пуст.")
        return
    lines = []
    for i, (word, answer) in enumerate(REPLY_MAP.items(), 1):
        lines.append(f"{i}. «{word}» → «{answer}»")
    text = "Авто-ответы:\n" + "\n".join(lines)
    await event.edit(text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+add\s+(.+?)\s*-\s*(.+)$'))
async def cmd_reply_add(event):
    word = event.pattern_match.group(1).strip().lower()
    answer = event.pattern_match.group(2).strip()
    REPLY_MAP[word] = answer
    await event.edit(f"Добавлено: «{word}» → «{answer}»")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+del\s+(\d+)$'))
async def cmd_reply_del(event):
    idx = int(event.pattern_match.group(1)) - 1
    keys = list(REPLY_MAP.keys())
    if 0 <= idx < len(keys):
        word = keys[idx]
        del REPLY_MAP[word]
        await event.edit(f"Удалено: «{word}»")
    else:
        await event.edit(f"Нет записи с номером {idx + 1}. Смотри .r list")

@client.on(events.NewMessage(incoming=True))
async def auto_reply(event):
    if event.chat_id not in REPLY_CHATS:
        return
    if not event.text:
        return
    text = event.text.strip().lower()
    for key, reply in REPLY_MAP.items():
        if key in text:
            try:
                await event.reply(reply)
            except Exception as e:
                print(f"Авто-ответ ошибка: {e}")
            return

@client.on(events.NewMessage(incoming=True))
async def track_opponent(event):
    chat_id = event.chat_id
    if chat_id not in ACTIVE_CHATS:
        return
    if not event.text and not event.media:
        return
    sender = await event.get_sender()
    if not sender:
        return
    name = sender.first_name or sender.username or str(sender.id)
    user_link = f'<a href="tg://openmessage?user_id={sender.id}">{escape_html(name)}</a>'
    try:
        chat_id_str = str(chat_id)
        if event.chat and getattr(event.chat, 'username', None):
            msg_link = f"https://t.me/{event.chat.username}/{event.id}"
        elif chat_id_str.startswith('-100'):
            msg_link = f"https://t.me/c/{chat_id_str[4:]}/{event.id}"
        else:
            msg_link = ""
    except Exception:
        msg_link = ""
    now = datetime.datetime.now()
    LAST_OPPONENT_MSG[chat_id] = {
        "time": now,
        "link": msg_link,
        "user": user_link,
        "msg_id": event.id,
    }
    HOUR_NOTIFIED[chat_id] = False

async def main():
    print("Подключение к Telegram...")
    await client.connect()
    if await client.is_user_authorized():
        print("Сессия найдена. Вход выполнен.")
    else:
        max_refreshes = 5
        for attempt in range(max_refreshes):
            print("Запрашиваю QR-код...")
            qr = await client.qr_login()
            qr_obj = qrcode.QRCode(border=1)
            qr_obj.add_data(qr.url)
            qr_obj.make(fit=True)
            f = io.StringIO()
            qr_obj.print_ascii(out=f, invert=True)
            print(f.getvalue())
            print(f"\nИЛИ ОТКРОЙ ССЫЛКУ НА ТЕЛЕФОНЕ:\n{qr.url}")
            print("\nTelegram -> Настройки -> Устройства -> Подключить устройство")
            print("Ожидание сканирования...")
            try:
                await qr.wait(timeout=120)
                print("Вход выполнен успешно!")
                break
            except asyncio.TimeoutError:
                print(f"QR истек (попытка {attempt+1}/{max_refreshes}). Генерирую новый...")
                continue
            except errors.SessionPasswordNeededError:
                print("Требуется пароль 2FA. Введи его в консоли.")
                await client.sign_in(password=input("Password: "))
                print("Вход выполнен успешно!")
                break
        else:
            print("Не удалось войти. Перезапустите бота.")
            return
    print("Юзербот запущен. Напиши .help в любой чат.")
    while True:
        try:
            if not ACTIVE_CHATS:
                await asyncio.sleep(1)
                continue
            for chat_id, data in list(ACTIVE_CHATS.items()):
                targets = data["targets"]
                delay = data["delay"]
                mode = data.get("mode", "prefix_suffix")
                use_reply = data.get("reply", False)
                message_id = data.get("message_id")

                last = LAST_OPPONENT_MSG.get(chat_id)
                if last and not HOUR_NOTIFIED.get(chat_id, False):
                    elapsed = (datetime.datetime.now() - last["time"]).total_seconds()
                    if elapsed >= 3600:
                        time_str = last["time"].strftime("%Y-%m-%d %H:%M:%S")
                        link = last.get("link", "")
                        link_part = f' | <a href="{link}">ссылка</a>' if link else ""
                        text_silence = (
                            f"Час молчания\n"
                            f"Цель - {last['user']}\n"
                            f"Последнее сообщение - {time_str}{link_part}"
                        )
                        media = timer_media()
                        try:
                            if media:
                                sent = await client.send_file(chat_id, media, caption=text_silence, parse_mode='html')
                            else:
                                sent = await client.send_message(chat_id, text_silence, parse_mode='html')
                            print(f"[Чат {chat_id}] Отправлено уведомление о часе молчания")
                            try:
                                await client.pin_message(chat_id, sent.id, notify=False)
                                print(f"[Чат {chat_id}] Уведомление закреплено")
                            except errors.ChatAdminRequiredError:
                                print(f"[Чат {chat_id}] Нет прав на закрепление (не админ)")
                            except Exception as e:
                                print(f"[Чат {chat_id}] Ошибка закрепления: {e}")
                        except Exception as e:
                            print(f"[Чат {chat_id}] Ошибка уведомления: {e}")
                        HOUR_NOTIFIED[chat_id] = True

                right = next_suffix()
                if right is None:
                    print("Ожидание: нет фраз в suffix.txt")
                    await asyncio.sleep(5)
                    continue
                if mode == "suffix_only":
                    text = build_suffix_only(targets)
                else:
                    left = next_prefix(len(targets))
                    if left is None:
                        print("Ожидание: нет фраз в prefix.txt")
                        await asyncio.sleep(5)
                        continue
                    text = build_full_text(left, right, targets)

                try:
                    if use_reply and message_id:
                        await client.send_message(chat_id, text, reply_to=message_id, parse_mode='html')
                    else:
                        await client.send_message(chat_id, text, parse_mode='html')
                    print(f"[Чат {chat_id}] Отправлено: {text[:50]}...")
                except errors.FloodWaitError as e:
                    print(f"[Чат {chat_id}] FloodWait: ждём {e.seconds} сек.")
                    await asyncio.sleep(e.seconds + 5)
                except Exception as e:
                    print(f"[Чат {chat_id}] Ошибка отправки: {e}")
                if delay:
                    await asyncio.sleep(delay)
                else:
                    await asyncio.sleep(random.uniform(DEFAULT_DELAY_MIN, DEFAULT_DELAY_MAX))
        except Exception as e:
            print(f"Ошибка основного цикла: {e}. Перезапуск через 30 сек.")
            await asyncio.sleep(30)

if __name__ == '__main__':
    while True:
        try:
            client.loop.run_until_complete(main())
            client.run_until_disconnected()
        except Exception as e:
            print(f"Критическая ошибка: {e}. Перезапуск через 60 сек.")
            import time
            time.sleep(60)
