import asyncio
import random
import os
import io
import tempfile
import qrcode
import datetime
from telethon import TelegramClient, events, errors
from telethon.sessions import StringSession

api_id = int(os.environ.get("TG_API_ID", 123456))
api_hash = os.environ.get("TG_API_HASH", "your_api_hash")

DEFAULT_DELAY_MIN = 5
DEFAULT_DELAY_MAX = 15

ZAGLO_MAP = {
    'а': ['α', 'á', 'à', 'â', 'ä', 'å'], 'А': ['Α', 'Á', 'À', 'Â', 'Ä', 'Å'],
    'б': ['β', 'ƀ', 'þ'], 'Б': ['Β', 'Ɓ', 'Þ'],
    'в': ['β', 'ʙ'], 'В': ['Β', 'ʙ'],
    'г': ['γ', 'ğ', 'ǵ'], 'Г': ['Γ', 'Ğ', 'Ǵ'],
    'д': ['δ', 'đ', 'ď'], 'Д': ['Δ', 'Đ', 'Ď'],
    'е': ['ε', 'é', 'è', 'ê', 'ë'], 'Е': ['Ε', 'É', 'È', 'Ê', 'Ë'],
    'ё': ['ë', 'é', 'è', 'ê'], 'Ё': ['Ë', 'É', 'È', 'Ê'],
    'ж': ['ž', 'ƶ'], 'Ж': ['Ž', 'Ƶ'],
    'з': ['ž', 'ź', 'ʒ'], 'З': ['Ž', 'Ź', 'Ʒ'],
    'и': ['ι', 'í', 'ì', 'î', 'ï'], 'И': ['Ι', 'Í', 'Ì', 'Î', 'Ï'],
    'й': ['ý', 'ÿ', 'ĵ'], 'Й': ['Ý', 'Ÿ', 'Ĵ'],
    'к': ['κ', 'ķ', 'ƙ'], 'К': ['Κ', 'Ķ', 'Ƙ'],
    'л': ['λ', 'ľ', 'ł'], 'Л': ['Λ', 'Ľ', 'Ł'],
    'м': ['ṃ', 'μ'], 'М': ['Ṃ', 'Μ'],
    'н': ['η', 'ñ', 'ń'], 'Н': ['Η', 'Ñ', 'Ń'],
    'о': ['ο', 'σ', 'ø', 'ö', 'ó', 'ò', 'ô', 'õ'], 'О': ['Ο', 'Σ', 'Ø', 'Ö', 'Ó', 'Ò', 'Ô', 'Õ'],
    'п': ['π', 'þ'], 'П': ['Π', 'Þ'],
    'р': ['ρ', 'ř', 'ŕ'], 'Р': ['Ρ', 'Ř', 'Ŕ'],
    'с': ['ς', 'ç', 'ś', 'š'], 'С': ['Σ', 'Ç', 'Ś', 'Š'],
    'т': ['τ', 'ť', 'ţ'], 'Т': ['Τ', 'Ť', 'Ţ'],
    'у': ['υ', 'ü', 'ú', 'ù', 'û'], 'У': ['Υ', 'Ü', 'Ú', 'Ù', 'Û'],
    'ф': ['φ', 'ƒ'], 'Ф': ['Φ', 'Ƒ'],
    'х': ['χ', '×'], 'Х': ['Χ', '×'],
    'ц': ['ç', 'ć'], 'Ц': ['Ç', 'Ć'],
    'ч': ['č', 'ĉ'], 'Ч': ['Č', 'Ĉ'],
    'ш': ['ω', 'š', 'ş'], 'Ш': ['Ω', 'Š', 'Ş'],
    'щ': ['ω', 'ŝ', 'ş'], 'Щ': ['Ω', 'Ŝ', 'Ş'],
    'ъ': ['ʺ', 'ˮ'], 'Ъ': ['ʺ', 'ˮ'],
    'ы': ['ý', 'ÿ'], 'Ы': ['Ý', 'Ÿ'],
    'ь': ['ʹ', 'ʼ'], 'Ь': ['ʹ', 'ʼ'],
    'э': ['ε', 'é', 'è', 'ë'], 'Э': ['Ε', 'É', 'È', 'Ë'],
    'ю': ['ü', 'ú', 'û'], 'Ю': ['Ü', 'Ú', 'Û'],
    'я': ['ý', 'ÿ'], 'Я': ['Ý', 'Ÿ'],
}

session_file = 'my_session'
client = TelegramClient(session_file, api_id, api_hash)
client.parse_mode = 'html'

ACTIVE_CHATS = {}
_suffix_queue = []
REPLY_CHATS = set()
LAST_OPPONENT_MSG = {}
HOUR_NOTIFIED = {}
TIMER_SECONDS = {}
INJECT_ENABLED = False
PIN_TIMER = False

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
    if not INJECT_ENABLED:
        return text
    chars = list(text)
    positions = [i for i, c in enumerate(chars) if c in ZAGLO_MAP]
    if not positions:
        return text
    random.shuffle(positions)
    count = min(len(positions), random.randint(1, 3))
    for pos in positions[:count]:
        chars[pos] = random.choice(ZAGLO_MAP[chars[pos]])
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

def load_jm_phrases():
    items = []
    try:
        with open('japanMode.txt', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    items.append(line)
    except FileNotFoundError:
        print("Файл japanMode.txt не найден!")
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

def help_media(prefix):
    if os.path.exists(f'{prefix}.gif'):
        return f'{prefix}.gif'
    if os.path.exists(f'{prefix}.mp4'):
        return f'{prefix}.mp4'
    if prefix != 'help':
        if os.path.exists('help.gif'):
            return 'help.gif'
        if os.path.exists('help.mp4'):
            return 'help.mp4'
    return None

async def make_target(raw):
    if raw.startswith('@'):
        uname = raw[1:]
        try:
            user = await client.get_entity(raw)
            name = user.first_name or user.username or uname
            return user.id, escape_html(name), False, user.username or uname
        except Exception:
            return None, escape_html(uname), False, uname
    try:
        uid = int(raw)
        user = await client.get_entity(uid)
        name = user.first_name or user.username or str(uid)
        return uid, escape_html(name), True, None
    except Exception:
        uid = int(raw)
        return uid, str(uid), True, None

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
    return ", ".join(name for _, name, _, _ in targets)

def build_full_text(left, right, targets):
    mentions = []
    for uid, name, is_id, uname in targets:
        if is_id and uid:
            mentions.append(name)
        elif uname:
            mentions.append(f"@{uname}")
        else:
            mentions.append(name)

    body = build_message(inject(left), inject(right), mentions)

    if len(targets) == 1 and targets[0][2] and targets[0][0]:
        uid = targets[0][0]
        return f'<a href="tg://openmessage?user_id={uid}">{body}</a>'
    return body

def build_suffix_only(targets):
    right_clean = inject(next_suffix() or "")

    mentions = []
    for uid, name, is_id, uname in targets:
        if is_id and uid:
            mentions.append(name)
        elif uname:
            mentions.append(f"@{uname}")
        else:
            mentions.append(name)

    body = f"{right_clean} {' '.join(mentions)}".strip()

    if len(targets) == 1 and targets[0][2] and targets[0][0]:
        uid = targets[0][0]
        return f'<a href="tg://openmessage?user_id={uid}">{body}</a>'
    return body

def build_jm_text(phrases, targets):
    if not phrases:
        return None
    phrase = random.choice(phrases)
    if len(targets) == 1:
        uid, name, is_id, uname = targets[0]
        if uid:
            return f'<a href="tg://openmessage?user_id={uid}">{escape_html(phrase)}</a>'
        return escape_html(phrase)
    mentions = []
    for uid, name, is_id, uname in targets:
        if uid:
            mentions.append(f'<a href="tg://openmessage?user_id={uid}">{name}</a>')
    return f"{escape_html(phrase)} {' '.join(mentions)}".strip()

HELP_MAIN = """<b>Панхрония бот</b>

<code>.st help</code> — команды цикла
<code>.r help</code> — авто-ответы
<code>.t help</code> — таймер молчания
<code>.i help</code> — информация
<code>.zs</code> — замена букв (вкл/выкл)
<code>.tz</code> — закрепление таймера (вкл/выкл)
"""

HELP_ST = """<b>Панхрония бот</b>

<b>Цикл</b>

<code>.st @user [n]</code> — prefix + suffix (реплай)
<code>.st 123456 [n]</code> — prefix + suffix (ID, весь текст кликабельный)
<code>.stl @user [n]</code> — только suffix (реплай)
<code>.stl 123456 [n]</code> — только suffix (ID, весь текст кликабельный)
<code>.stph @user [n]</code> — фото с подписью, prefix + suffix
<code>.stphl @user [n]</code> — фото с подписью, только suffix
<code>.jm @user [n]</code> — Japan Mode (japanMode.txt)
<code>.sp</code> — стоп в этом чате
<code>.sp &lt;id&gt;</code> — стоп в указанном чате
<code>.ss</code> — статус активных чатов

<i>Реплай на сообщение — бот отвечает реплаем.
Без реплая — обычным сообщением.</i>
"""

HELP_R = """<b>Панхрония бот</b>

<b>Авто-ответы</b>

<code>.r &lt;id&gt;</code> — вкл. в указанном чате
<code>.r off &lt;id&gt;</code> — выкл. в указанном чате
<code>.r list</code> — список триггер-слов
<code>.r add слово - ответ</code> — добавить
<code>.r del N</code> — удалить по номеру
"""

HELP_T = """<b>Панхрония бот</b>

<b>Таймер молчания</b>

<code>.timer 30m</code> — 30 минут
<code>.timer 2h</code> — 2 часа
<code>.timer 0</code> — сброс на дефолт (1 час)
<code>.timer off &lt;id&gt;</code> — выкл. в указанном чате
<code>.timer</code> — показать текущий
<code>.tz</code> — вкл/выкл закрепление
"""

HELP_I = """<b>Панхрония бот</b>

<b>Информация</b>

<code>.id</code> / <code>.айди</code> — реплай → данные человека
<code>.id</code> без реплая → ID чата
<code>.ss</code> — статус активных чатов
"""

async def send_help(event, text, prefix='help'):
    media = help_media(prefix)
    if media and len(text) <= 1024:
        await client.send_file(event.chat_id, media, caption=text, parse_mode='html')
        await event.delete()
    elif media:
        await client.send_file(event.chat_id, media)
        await client.send_message(event.chat_id, text, parse_mode='html')
        await event.delete()
    else:
        await event.edit(text, parse_mode='html')

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.help$'))
async def cmd_help(event):
    await send_help(event, HELP_MAIN, 'help')

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.st\s+help$'))
async def cmd_st_help(event):
    await send_help(event, HELP_ST, 'sthelp')

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+help$'))
async def cmd_r_help(event):
    await send_help(event, HELP_R, 'rhelp')

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.t\s+help$'))
async def cmd_t_help(event):
    await send_help(event, HELP_T, 'thelp')

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.i\s+help$'))
async def cmd_i_help(event):
    await send_help(event, HELP_I, 'ihelp')

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.st(?:\s+(.*))?$'))
async def cmd_start(event):
    raw = event.pattern_match.group(1)
    if raw and raw.strip() == 'help':
        return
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
    lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
    reply_str = "с реплаем" if use_reply else "без реплая"
    status_text = f"Панхрония бот — Цели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: prefix + suffix, {reply_str}"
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
    lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
    reply_str = "с реплаем" if use_reply else "без реплая"
    status_text = f"Панхрония бот — Цели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: только suffix, {reply_str}"
    media = st_media()
    if media:
        kwargs = {'caption': status_text, 'parse_mode': 'html'}
        if use_reply and message_id:
            kwargs['reply_to'] = message_id
        await client.send_file(chat_id, media, **kwargs)
        await event.delete()
    else:
        await event.edit(status_text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.stph(?:\s+(.*))?$'))
async def cmd_start_ph(event):
    if not event.photo:
        await event.edit("Отправь ФОТО с подписью .stph @user (команда должна быть в подписи к фото).")
        return
    raw = event.pattern_match.group(1)
    chat_id = event.chat_id
    targets, timer_val = await parse_st_args(raw)
    if not targets:
        await event.edit("Укажи цель: .stph @user1 [n]")
        return
    reply_msg = await event.get_reply_message()
    message_id = reply_msg.id if reply_msg else None
    use_reply = reply_msg is not None
    ACTIVE_CHATS[chat_id] = {
        "targets": targets, "mode": "prefix_suffix",
        "reply": use_reply, "message_id": message_id, "delay": timer_val,
        "photo": event.photo,
    }
    delay_msg = f"{timer_val} сек." if timer_val else "по умолчанию (5-15 сек)"
    lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
    reply_str = "с реплаем" if use_reply else "без реплая"
    status_text = f"Панхрония бот — Цели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: prefix + suffix, с фото, {reply_str}"
    await event.edit(status_text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.stphl(?:\s+(.*))?$'))
async def cmd_start_phl(event):
    if not event.photo:
        await event.edit("Отправь ФОТО с подписью .stphl @user (команда должна быть в подписи к фото).")
        return
    raw = event.pattern_match.group(1)
    chat_id = event.chat_id
    targets, timer_val = await parse_st_args(raw)
    if not targets:
        await event.edit("Укажи цель: .stphl @user1 [n]")
        return
    reply_msg = await event.get_reply_message()
    message_id = reply_msg.id if reply_msg else None
    use_reply = reply_msg is not None
    ACTIVE_CHATS[chat_id] = {
        "targets": targets, "mode": "suffix_only",
        "reply": use_reply, "message_id": message_id, "delay": timer_val,
        "photo": event.photo,
    }
    delay_msg = f"{timer_val} сек." if timer_val else "по умолчанию (5-15 сек)"
    lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
    reply_str = "с реплаем" if use_reply else "без реплая"
    status_text = f"Панхрония бот — Цели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: только suffix, с фото, {reply_str}"
    await event.edit(status_text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.jm(?:\s+(.*))?$'))
async def cmd_jm(event):
    raw = event.pattern_match.group(1)
    chat_id = event.chat_id
    targets, timer_val = await parse_st_args(raw)
    if not targets:
        await event.edit("Укажи цель: .jm @user1 [n] или .jm 123456 [n]")
        return
    reply_msg = await event.get_reply_message()
    message_id = reply_msg.id if reply_msg else None
    use_reply = reply_msg is not None
    ACTIVE_CHATS[chat_id] = {
        "targets": targets, "mode": "japan_mode",
        "reply": use_reply, "message_id": message_id, "delay": timer_val,
    }
    delay_msg = f"{timer_val} сек." if timer_val else "по умолчанию (5-15 сек)"
    lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
    reply_str = "с реплаем" if use_reply else "без реплая"
    status_text = f"Панхрония бот — Japan Mode\nЦели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\n{reply_str}"
    await event.edit(status_text)

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.sp(?:\s+(-?\d+))?$'))
async def cmd_stop(event):
    arg = event.pattern_match.group(1)
    chat_id = int(arg) if arg else event.chat_id
    if chat_id in ACTIVE_CHATS:
        del ACTIVE_CHATS[chat_id]
        LAST_OPPONENT_MSG.pop(chat_id, None)
        HOUR_NOTIFIED.pop(chat_id, None)
        if arg:
            await event.edit(f"Цикл отправки остановлен в чате {chat_id}.")
        else:
            await event.edit("Цикл отправки остановлен в этом чате.")
    else:
        if arg:
            await event.edit(f"В чате {chat_id} цикл не запущен.")
        else:
            await event.edit("В этом чате цикл не запущен.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.ss$'))
async def cmd_status(event):
    if not ACTIVE_CHATS:
        text = "Панхрония бот — статус: нет активных чатов."
    else:
        text = "Панхрония бот — статус\nАктивные чаты:\n"
        for cid, data in ACTIVE_CHATS.items():
            delay_str = f"{data['delay']} сек." if data['delay'] else "дефолт"
            targets_str = format_targets(data['targets'])
            mode = data.get("mode")
            if mode == "japan_mode":
                mode_str = "jm"
            elif mode == "suffix_only":
                mode_str = "suffix"
            else:
                mode_str = "prefix+suffix"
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

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.zs$'))
async def cmd_zs(event):
    global INJECT_ENABLED
    INJECT_ENABLED = not INJECT_ENABLED
    state = "включена" if INJECT_ENABLED else "выключена"
    await event.edit(f"Замена букв (загло): {state}")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.tz$'))
async def cmd_tz(event):
    global PIN_TIMER
    PIN_TIMER = not PIN_TIMER
    state = "включено" if PIN_TIMER else "выключено"
    await event.edit(f"Закрепление таймера: {state}")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.timer(?:\s+(off)\s+(-?\d+)|(\d+)\s*([hm]?))?$'))
async def cmd_timer(event):
    chat_id = event.chat_id
    off = event.pattern_match.group(1)
    off_id = event.pattern_match.group(2)
    arg = event.pattern_match.group(3)
    unit = event.pattern_match.group(4)

    if off == 'off':
        target_chat = int(off_id)
        TIMER_SECONDS.pop(target_chat, None)
        LAST_OPPONENT_MSG.pop(target_chat, None)
        HOUR_NOTIFIED.pop(target_chat, None)
        await event.edit(f"Таймер молчания выключен в чате {target_chat}.")
        return

    if not arg:
        current = TIMER_SECONDS.get(chat_id, 3600)
        await event.edit(f"Текущий таймер молчания: {current} сек.")
        return

    value = int(arg)
    if unit == 'h':
        seconds = value * 3600
    elif unit == 'm':
        seconds = value * 60
    else:
        seconds = value

    if seconds <= 0:
        TIMER_SECONDS.pop(chat_id, None)
        LAST_OPPONENT_MSG.pop(chat_id, None)
        HOUR_NOTIFIED.pop(chat_id, None)
        await event.edit("Таймер молчания сброшен на дефолт (3600 сек).")
    else:
        TIMER_SECONDS[chat_id] = seconds
        await event.edit(f"Таймер молчания установлен: {seconds} сек.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.r(?:\s+(off)\s+(-?\d+)|(?:\s+(-?\d+)))?$'))
async def cmd_r(event):
    off = event.pattern_match.group(1)
    off_id = event.pattern_match.group(2)
    on_id = event.pattern_match.group(3)

    if off == 'off' and off_id:
        chat_id = int(off_id)
        REPLY_CHATS.discard(chat_id)
        await event.edit(f"Авто-ответы выключены в чате {chat_id}")
    elif on_id:
        chat_id = int(on_id)
        REPLY_CHATS.add(chat_id)
        await event.edit(f"Авто-ответы включены в чате {chat_id}")
    else:
        await event.edit("Используй: .r <id> или .r off <id>")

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
        if text == key:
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

    targets = ACTIVE_CHATS[chat_id].get("targets", [])
    is_target = False
    for uid, name, is_id, uname in targets:
        if uid and sender.id == uid:
            is_target = True
            break
        if uname and getattr(sender, 'username', None) and sender.username.lower() == uname.lower():
            is_target = True
            break
    if not is_target:
        return

    name = sender.first_name or sender.username or str(sender.id)
    if getattr(sender, 'username', None):
        user_link = f"@{sender.username}"
    else:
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
        "target_id": sender.id,
    }
    HOUR_NOTIFIED[chat_id] = False

async def chat_worker(chat_id):
    """Отдельный воркер на один чат. Работает независимо от других."""
    while True:
        try:
            data = ACTIVE_CHATS.get(chat_id)
            if not data:
                print(f"[Чат {chat_id}] Воркер остановлен")
                return

            targets = data["targets"]
            delay = data["delay"]
            mode = data.get("mode", "prefix_suffix")
            use_reply = data.get("reply", False)
            message_id = data.get("message_id")

            last = LAST_OPPONENT_MSG.get(chat_id)
            if last and not HOUR_NOTIFIED.get(chat_id, False):
                target_ids = {uid for uid, _, _, _ in targets if uid}
                if last.get("target_id") in target_ids:
                    elapsed = (datetime.datetime.now() - last["time"]).total_seconds()
                    threshold = TIMER_SECONDS.get(chat_id, 3600)
                    if elapsed >= threshold:
                        time_str = last["time"].strftime("%Y-%m-%d %H:%M:%S")
                        link = last.get("link", "")
                        link_part = f' | <a href="{link}">ссылка</a>' if link else ""
                        if threshold == 3600:
                            title = "Панхрония бот — час молчания"
                        elif threshold == 60:
                            title = "Панхрония бот — минута молчания"
                        else:
                            title = f"Панхрония бот — молчание {threshold} сек."
                        text_silence = (
                            f"{title}\n"
                            f"Цель - {last['user']}\n"
                            f"Последнее сообщение - {time_str}{link_part}"
                        )
                        media = timer_media()
                        try:
                            if media:
                                sent = await client.send_file(chat_id, media, caption=text_silence, parse_mode='html')
                            else:
                                sent = await client.send_message(chat_id, text_silence, parse_mode='html')
                            print(f"[Чат {chat_id}] Отправлено уведомление о молчании")
                            if PIN_TIMER:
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

            if mode == "japan_mode":
                phrases = load_jm_phrases()
                text = build_jm_text(phrases, targets)
                if text is None:
                    print("Ожидание: нет фраз в japanMode.txt")
                    await asyncio.sleep(5)
                    continue
            elif mode == "suffix_only":
                text = build_suffix_only(targets)
            else:
                left = next_prefix(len(targets))
                if left is None:
                    print("Ожидание: нет фраз в prefix.txt")
                    await asyncio.sleep(5)
                    continue
                text = build_full_text(left, right, targets)

            photo = data.get("photo")
            try:
                if photo is not None:
                    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                        tmp_path = tmp.name
                    try:
                        await client.download_media(photo, file=tmp_path)
                        await client.send_file(
                            chat_id, tmp_path, caption=text, parse_mode='html',
                            force_document=False,
                            reply_to=message_id if (use_reply and message_id) else None
                        )
                    finally:
                        try:
                            os.remove(tmp_path)
                        except Exception:
                            pass
                elif use_reply and message_id:
                    await client.send_message(chat_id, text, reply_to=message_id, parse_mode='html')
                else:
                    await client.send_message(chat_id, text, parse_mode='html')
                print(f"[Чат {chat_id}] Отправлено: {text[:50]}...")
            except errors.FloodWaitError as e:
                print(f"[Чат {chat_id}] FloodWait: ждём {e.seconds} сек.")
                await asyncio.sleep(e.seconds + 5)
                continue
            except Exception as e:
                print(f"[Чат {chat_id}] Ошибка отправки: {e}")

            if delay:
                await asyncio.sleep(delay)
            else:
                await asyncio.sleep(random.uniform(DEFAULT_DELAY_MIN, DEFAULT_DELAY_MAX))
        except asyncio.CancelledError:
            return
        except Exception as e:
            print(f"[Чат {chat_id}] Ошибка воркера: {e}")
            await asyncio.sleep(5)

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

    print("Панхрония бот запущен. Напиши .help в любой чат.")
    worker_tasks = {}

    while True:
        try:
            for chat_id in list(ACTIVE_CHATS.keys()):
                if chat_id not in worker_tasks or worker_tasks[chat_id].done():
                    worker_tasks[chat_id] = asyncio.create_task(chat_worker(chat_id))
            for chat_id in list(worker_tasks.keys()):
                if chat_id not in ACTIVE_CHATS:
                    worker_tasks[chat_id].cancel()
                    del worker_tasks[chat_id]
            await asyncio.sleep(1)
        except Exception as e:
            print(f"Ошибка менеджера задач: {e}")
            await asyncio.sleep(5)

if __name__ == '__main__':
    while True:
        try:
            client.loop.run_until_complete(main())
            client.run_until_disconnected()
        except Exception as e:
            print(f"Критическая ошибка: {e}. Перезапуск через 60 сек.")
            import time
            time.sleep(60)
