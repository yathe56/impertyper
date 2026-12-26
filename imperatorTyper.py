import asyncio
import random
import os
import io
import tempfile
import datetime
import time
from telethon import TelegramClient, events, errors

DEFAULT_API_ID = int(os.environ.get("TG_API_ID", 123456))
DEFAULT_API_HASH = os.environ.get("TG_API_HASH", "your_api_hash")

ACCOUNTS = [
    {"name": "acc1", "session": "my_session",  "api_id": int(os.environ.get("TG_API_ID_1", DEFAULT_API_ID)), "api_hash": os.environ.get("TG_API_HASH_1", DEFAULT_API_HASH)},
    {"name": "acc2", "session": "my_session2", "api_id": int(os.environ.get("TG_API_ID_2", DEFAULT_API_ID)), "api_hash": os.environ.get("TG_API_HASH_2", DEFAULT_API_HASH)},
    {"name": "acc3", "session": "my_session3", "api_id": int(os.environ.get("TG_API_ID_3", DEFAULT_API_ID)), "api_hash": os.environ.get("TG_API_HASH_3", DEFAULT_API_HASH)},
    {"name": "acc4", "session": "my_session4", "api_id": int(os.environ.get("TG_API_ID_4", DEFAULT_API_ID)), "api_hash": os.environ.get("TG_API_HASH_4", DEFAULT_API_HASH)},
]

DEFAULT_DELAY_MIN = 5
DEFAULT_DELAY_MAX = 15

START_TIME = time.time()
LAST_DEPLOY_DT = datetime.datetime.now()
UPTIME_RECORD_FILE = '/data/uptime_record.txt'

def _load_uptime_record():
    try:
        with open(UPTIME_RECORD_FILE, encoding='utf-8') as f:
            return int(f.read().strip())
    except Exception:
        try:
            with open('uptime_record.txt', encoding='utf-8') as f:
                return int(f.read().strip())
        except Exception:
            return 0

def _save_uptime_record(sec):
    try:
        os.makedirs('/data', exist_ok=True)
        with open(UPTIME_RECORD_FILE, 'w', encoding='utf-8') as f:
            f.write(str(int(sec)))
    except Exception:
        try:
            with open('uptime_record.txt', 'w', encoding='utf-8') as f:
                f.write(str(int(sec)))
        except Exception:
            pass

UPTIME_RECORD = _load_uptime_record()

def _fmt_uptime(sec):
    sec = int(sec)
    d = sec // 86400
    h = (sec % 86400) // 3600
    m = (sec % 3600) // 60
    return f"{d}d {h}h {m}m ({sec}s)"

def _parse_uptime_str(s):
    s = s.strip().lower()
    total = 0
    digits = ''
    for ch in s:
        if ch.isdigit():
            digits += ch
        elif ch in ('d', 'h', 'm'):
            if not digits:
                continue
            v = int(digits)
            digits = ''
            if ch == 'd':
                total += v * 86400
            elif ch == 'h':
                total += v * 3600
            elif ch == 'm':
                total += v * 60
        else:
            continue
    if digits:
        total += int(digits)
    return total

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

DEFAULT_REPLY_MAP = {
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

def inject_text(text, enabled):
    if not enabled:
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

HELP_MAIN = """<b>Панхрония бот</b>

<blockquote><b>〈 РАЗДЕЛЫ 〉</b></blockquote>
▸ <code>.st help</code> — команды цикла
▸ <code>.r help</code> — авто-ответы
▸ <code>.t help</code> — таймер молчания
▸ <code>.i help</code> — информация

<blockquote><b>〈 ПРОЧЕЕ 〉</b></blockquote>
▸ <code>.zs</code> — замена букв (вкл/выкл)
▸ <code>.tz</code> — закрепление таймера (вкл/выкл)
▸ <code>.upt</code> — пинг и аптайм
"""

HELP_ST = """<b>Панхрония бот</b>

<blockquote><b>〈 ЗАПУСК ЦИКЛА 〉</b></blockquote>
▸ <code>.st @user [n]</code> — prefix + suffix (реплай)
▸ <code>.st 123456 [n]</code> — prefix + suffix (ID, кликабельный текст)
▸ <code>.st @user 7m</code> — задержка 7 минут
▸ <code>.st @user 2h</code> — задержка 2 часа
▸ <code>.st @user 100-200</code> — рандом 100–200 сек
▸ <code>.st @user 30s-2m</code> — рандом 30 сек – 2 мин
▸ <code>.st @user 7m привет</code> — свой prefix (после времени)

<blockquote><b>〈 РЕЖИМЫ 〉</b></blockquote>
▸ <code>.stl @user [n]</code> — только suffix (реплай)
▸ <code>.stl 123456 [n]</code> — только suffix (ID, кликабельный текст)
▸ <code>.stph @user [n]</code> — фото с подписью, prefix + suffix
▸ <code>.stph @user 7m привет</code> — свой prefix с фото
▸ <code>.stphl @user [n]</code> — фото с подписью, только suffix
▸ <code>.jm @user [n]</code> — Japan Mode (japanMode.txt)
▸ <code>.jm @user 7m привет</code> — свой текст перед //, фраза из файла после //

<blockquote><b>〈 УПРАВЛЕНИЕ 〉</b></blockquote>
▸ <code>.sp</code> — стоп в этом чате
▸ <code>.sp &lt;id&gt;</code> — стоп по id чата
▸ <code>.sp &lt;#&gt;</code> — стоп по номеру цикла
▸ <code>.ss</code> — статус активных чатов

<i>Реплай на сообщение — бот отвечает реплаем.
Без реплая — обычным сообщением.</i>
"""

HELP_R = """<b>Панхрония бот</b>

<blockquote><b>〈 АВТО-ОТВЕТЫ 〉</b></blockquote>
▸ <code>.r &lt;id&gt;</code> — вкл. в указанном чате
▸ <code>.r off &lt;id&gt;</code> — выкл. в указанном чате
▸ <code>.r ignore &lt;user_id&gt;</code> — не отвечать пользователю
▸ <code>.r unignore &lt;user_id&gt;</code> — снять игнор
▸ <code>.r list</code> — список триггер-слов
▸ <code>.r add слово - ответ</code> — добавить
▸ <code>.r del N</code> — удалить по номеру
▸ кулдаун: 5 сек на чат
"""

HELP_T = """<b>Панхрония бот</b>

<blockquote><b>〈 ТАЙМЕР МОЛЧАНИЯ 〉</b></blockquote>
▸ <code>.timer 30m</code> — 30 минут
▸ <code>.timer 2h</code> — 2 часа
▸ <code>.timer 0</code> — сброс на дефолт (1 час)
▸ <code>.timer off &lt;id&gt;</code> — выкл. в указанном чате
▸ <code>.timer</code> — показать текущий
▸ <code>.tz</code> — вкл/выкл закрепление
"""

HELP_I = """<b>Панхрония бот</b>

<blockquote><b>〈 ИНФОРМАЦИЯ 〉</b></blockquote>
▸ <code>.id</code> / <code>.айди</code> — реплай → данные человека
▸ <code>.id</code> без реплая → ID чата
▸ <code>.ss</code> — статус активных чатов
▸ <code>.upt</code> — пинг, uptime, record, last deploy
"""

class BotInstance:
    def __init__(self, name, client):
        self.name = name
        self.client = client
        self.active_chats = {}
        self.suffix_queue = []
        self.reply_chats = set()
        self.reply_ignore = set()
        self.reply_cooldown_until = {}
        self.last_opponent_msg = {}
        self.hour_notified = {}
        self.timer_seconds = {}
        self.inject_enabled = False
        self.pin_timer = False
        self.reply_map = dict(DEFAULT_REPLY_MAP)
        self.worker_tasks = {}
        self.cycle_counter = 0
        self._register_handlers()

    def log(self, msg):
        print(f"[{self.name}] {msg}")

    def _to_seconds(self, s):
        s = s.strip().lower()
        if not s:
            return None
        if s.endswith('s') and s[:-1].isdigit():
            return int(s[:-1])
        if s.endswith('m') and s[:-1].isdigit():
            return int(s[:-1]) * 60
        if s.endswith('h') and s[:-1].isdigit():
            return int(s[:-1]) * 3600
        if s.isdigit():
            return int(s)
        return None

    def parse_delay_token(self, token):
        t = token.strip().lower()
        if '-' in t and not t.startswith('-'):
            parts = t.split('-', 1)
            if len(parts) == 2:
                a = self._to_seconds(parts[0])
                b = self._to_seconds(parts[1])
                if a is not None and b is not None:
                    if a > b:
                        a, b = b, a
                    return (a, b)
        v = self._to_seconds(t)
        return v

    def get_delay(self, delay_val):
        if delay_val is None:
            return random.uniform(DEFAULT_DELAY_MIN, DEFAULT_DELAY_MAX)
        if isinstance(delay_val, tuple):
            return random.uniform(delay_val[0], delay_val[1])
        return delay_val

    def format_delay(self, delay_val):
        if delay_val is None:
            return "по умолчанию (5–15 сек)"
        if isinstance(delay_val, tuple):
            return f"{delay_val[0]}–{delay_val[1]} сек"
        return f"{delay_val} сек"

    def next_suffix(self):
        if not self.suffix_queue:
            items = load_suffixes()
            if not items:
                return None
            self.suffix_queue = items[:]
            random.shuffle(self.suffix_queue)
        return self.suffix_queue.pop(0)

    async def make_target(self, raw):
        if raw.startswith('@'):
            uname = raw[1:]
            try:
                user = await self.client.get_entity(raw)
                name = user.first_name or user.username or uname
                return user.id, escape_html(name), False, user.username or uname
            except Exception:
                return None, escape_html(uname), False, uname
        try:
            uid = int(raw)
            user = await self.client.get_entity(uid)
            name = user.first_name or user.username or str(uid)
            return uid, escape_html(name), True, None
        except Exception:
            uid = int(raw)
            return uid, str(uid), True, None

    async def parse_st_args(self, raw, allow_prefix=False):
        targets = []
        delay_val = None
        custom_prefix = None

        if raw:
            tokens = raw.split()
            i = 0
            while i < len(tokens):
                t = tokens[i]

                if t.startswith('@'):
                    targets.append(await self.make_target(t))
                    i += 1
                    continue

                if t.lstrip('-').isdigit():
                    if t.startswith('-') or len(t) >= 7:
                        targets.append(await self.make_target(t))
                        i += 1
                        continue

                d = self.parse_delay_token(t)
                if d is not None:
                    delay_val = d
                    i += 1
                    continue

                if allow_prefix:
                    custom_prefix = ' '.join(tokens[i:])
                    break
                i += 1

        return targets, delay_val, custom_prefix

    def format_targets(self, targets):
        return ", ".join(name for _, name, _, _ in targets)

    def build_full_text(self, left, right, targets, custom_prefix=None):
        mentions = []
        for uid, name, is_id, uname in targets:
            if is_id and uid:
                continue
            elif uname:
                mentions.append(f"@{uname}")
            else:
                mentions.append(name)

        if custom_prefix:
            left = custom_prefix

        body = build_message(
            inject_text(left, self.inject_enabled),
            inject_text(right, self.inject_enabled),
            mentions,
        )

        if len(targets) == 1 and targets[0][2] and targets[0][0]:
            uid = targets[0][0]
            return f'<a href="tg://openmessage?user_id={uid}">{body}</a>'
        return body

    def build_suffix_only(self, targets):
        right_clean = inject_text(self.next_suffix() or "", self.inject_enabled)
        mentions = []
        for uid, name, is_id, uname in targets:
            if is_id and uid:
                continue
            elif uname:
                mentions.append(f"@{uname}")
            else:
                mentions.append(name)
        body = f"{' '.join(mentions)} {right_clean}".strip() if mentions else right_clean
        if len(targets) == 1 and targets[0][2] and targets[0][0]:
            uid = targets[0][0]
            return f'<a href="tg://openmessage?user_id={uid}">{body}</a>'
        return body

    def build_jm_text(self, phrases, targets, custom_prefix=None):
        mentions = []
        for uid, name, is_id, uname in targets:
            if is_id and uid:
                continue
            elif uname:
                mentions.append(f"@{uname}")

        if custom_prefix:
            if phrases:
                tail = random.choice(phrases)
                body = build_message(
                    inject_text(custom_prefix, self.inject_enabled),
                    inject_text(tail, self.inject_enabled),
                    mentions,
                )
            else:
                body = custom_prefix
                if mentions:
                    body = f"{body} {' '.join(mentions)}"
        else:
            if not phrases:
                return None
            phrase = random.choice(phrases)
            if mentions:
                body = f"{' '.join(mentions)} {phrase}"
            else:
                body = phrase

        if len(targets) == 1 and targets[0][2] and targets[0][0]:
            uid = targets[0][0]
            return f'<a href="tg://openmessage?user_id={uid}">{body}</a>'
        return body.strip()

    async def send_help(self, event, text, prefix='help'):
        media = help_media(prefix)
        if media and len(text) <= 1024:
            await self.client.send_file(event.chat_id, media, caption=text, parse_mode='html')
            await event.delete()
        elif media:
            await self.client.send_file(event.chat_id, media)
            await self.client.send_message(event.chat_id, text, parse_mode='html')
            await event.delete()
        else:
            await event.edit(text, parse_mode='html')

    def _register_handlers(self):
        c = self.client

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.help$'))
        async def cmd_help(event):
            await self.send_help(event, HELP_MAIN, 'help')

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.st\s+help$'))
        async def cmd_st_help(event):
            await self.send_help(event, HELP_ST, 'sthelp')

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+help$'))
        async def cmd_r_help(event):
            await self.send_help(event, HELP_R, 'rhelp')

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.t\s+help$'))
        async def cmd_t_help(event):
            await self.send_help(event, HELP_T, 'thelp')

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.i\s+help$'))
        async def cmd_i_help(event):
            await self.send_help(event, HELP_I, 'ihelp')

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.st(?:\s+(.*))?$'))
        async def cmd_start(event):
            raw = event.pattern_match.group(1)
            if raw and raw.strip() == 'help':
                return
            chat_id = event.chat_id
            targets, timer_val, custom_prefix = await self.parse_st_args(raw, allow_prefix=True)
            if not targets:
                await event.edit("Укажи цели: .st @user1 или .st @user1 45")
                return
            reply_msg = await event.get_reply_message()
            message_id = reply_msg.id if reply_msg else None
            use_reply = reply_msg is not None
            self.cycle_counter += 1
            cycle_id = self.cycle_counter
            self.active_chats[chat_id] = {
                "cycle_id": cycle_id, "targets": targets, "mode": "prefix_suffix",
                "reply": use_reply, "message_id": message_id, "delay": timer_val,
                "custom_prefix": custom_prefix,
            }
            delay_msg = self.format_delay(timer_val)
            lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
            reply_str = "с реплаем" if use_reply else "без реплая"
            status_text = f"<b>Цикл #{cycle_id}</b>\nЦели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: prefix + suffix, {reply_str}"
            media = st_media()
            if media:
                kwargs = {'caption': status_text, 'parse_mode': 'html'}
                if use_reply and message_id:
                    kwargs['reply_to'] = message_id
                await self.client.send_file(chat_id, media, **kwargs)
                await event.delete()
            else:
                await event.edit(status_text)

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.stl(?:\s+(.*))?$'))
        async def cmd_start_l(event):
            raw = event.pattern_match.group(1)
            chat_id = event.chat_id
            targets, timer_val, _ = await self.parse_st_args(raw, allow_prefix=False)
            if not targets:
                await event.edit("Укажи цели: .stl @user1 или .stl @user1 45")
                return
            reply_msg = await event.get_reply_message()
            message_id = reply_msg.id if reply_msg else None
            use_reply = reply_msg is not None
            self.cycle_counter += 1
            cycle_id = self.cycle_counter
            self.active_chats[chat_id] = {
                "cycle_id": cycle_id, "targets": targets, "mode": "suffix_only",
                "reply": use_reply, "message_id": message_id, "delay": timer_val,
            }
            delay_msg = self.format_delay(timer_val)
            lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
            reply_str = "с реплаем" if use_reply else "без реплая"
            status_text = f"<b>Цикл #{cycle_id}</b>\nЦели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: только suffix, {reply_str}"
            media = st_media()
            if media:
                kwargs = {'caption': status_text, 'parse_mode': 'html'}
                if use_reply and message_id:
                    kwargs['reply_to'] = message_id
                await self.client.send_file(chat_id, media, **kwargs)
                await event.delete()
            else:
                await event.edit(status_text)

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.stph(?:\s+(.*))?$'))
        async def cmd_start_ph(event):
            if not event.photo:
                await event.edit("Отправь ФОТО с подписью .stph @user (команда должна быть в подписи к фото).")
                return
            raw = event.pattern_match.group(1)
            chat_id = event.chat_id
            targets, timer_val, custom_prefix = await self.parse_st_args(raw, allow_prefix=True)
            if not targets:
                await event.edit("Укажи цель: .stph @user1 [n]")
                return
            reply_msg = await event.get_reply_message()
            message_id = reply_msg.id if reply_msg else None
            use_reply = reply_msg is not None
            self.cycle_counter += 1
            cycle_id = self.cycle_counter
            self.active_chats[chat_id] = {
                "cycle_id": cycle_id, "targets": targets, "mode": "prefix_suffix",
                "reply": use_reply, "message_id": message_id, "delay": timer_val,
                "photo": event.photo, "custom_prefix": custom_prefix,
            }
            delay_msg = self.format_delay(timer_val)
            lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
            reply_str = "с реплаем" if use_reply else "без реплая"
            status_text = f"<b>Цикл #{cycle_id}</b>\nЦели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: prefix + suffix, с фото, {reply_str}"
            await event.edit(status_text)

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.stphl(?:\s+(.*))?$'))
        async def cmd_start_phl(event):
            if not event.photo:
                await event.edit("Отправь ФОТО с подписью .stphl @user (команда должна быть в подписи к фото).")
                return
            raw = event.pattern_match.group(1)
            chat_id = event.chat_id
            targets, timer_val, _ = await self.parse_st_args(raw, allow_prefix=False)
            if not targets:
                await event.edit("Укажи цель: .stphl @user1 [n]")
                return
            reply_msg = await event.get_reply_message()
            message_id = reply_msg.id if reply_msg else None
            use_reply = reply_msg is not None
            self.cycle_counter += 1
            cycle_id = self.cycle_counter
            self.active_chats[chat_id] = {
                "cycle_id": cycle_id, "targets": targets, "mode": "suffix_only",
                "reply": use_reply, "message_id": message_id, "delay": timer_val,
                "photo": event.photo,
            }
            delay_msg = self.format_delay(timer_val)
            lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
            reply_str = "с реплаем" if use_reply else "без реплая"
            status_text = f"<b>Цикл #{cycle_id}</b>\nЦели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\nРежим: только suffix, с фото, {reply_str}"
            await event.edit(status_text)

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.jm(?:\s+(.*))?$'))
        async def cmd_jm(event):
            raw = event.pattern_match.group(1)
            chat_id = event.chat_id
            targets, timer_val, custom_prefix = await self.parse_st_args(raw, allow_prefix=True)
            if not targets:
                await event.edit("Укажи цель: .jm @user1 [n] или .jm 123456 [n]")
                return
            reply_msg = await event.get_reply_message()
            message_id = reply_msg.id if reply_msg else None
            use_reply = reply_msg is not None
            self.cycle_counter += 1
            cycle_id = self.cycle_counter
            self.active_chats[chat_id] = {
                "cycle_id": cycle_id, "targets": targets, "mode": "japan_mode",
                "reply": use_reply, "message_id": message_id, "delay": timer_val,
                "custom_prefix": custom_prefix,
            }
            delay_msg = self.format_delay(timer_val)
            lines = "\n".join(f"{i+1}. {name}" for i, (_, name, _, _) in enumerate(targets))
            reply_str = "с реплаем" if use_reply else "без реплая"
            status_text = f"<b>Цикл #{cycle_id}</b>\nJapan Mode\nЦели ({len(targets)}):\n{lines}\n\nЗадержка: {delay_msg}.\n{reply_str}"
            await event.edit(status_text)

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.sp(?:\s+(-?\d+))?$'))
        async def cmd_stop(event):
            arg = event.pattern_match.group(1)
            if not arg:
                chat_id = event.chat_id
                if chat_id in self.active_chats:
                    del self.active_chats[chat_id]
                    self.last_opponent_msg.pop(chat_id, None)
                    self.hour_notified.pop(chat_id, None)
                    await event.edit("Цикл отправки остановлен в этом чате.")
                else:
                    await event.edit("В этом чате цикл не запущен.")
                return

            val = int(arg)
            if val in self.active_chats:
                del self.active_chats[val]
                self.last_opponent_msg.pop(val, None)
                self.hour_notified.pop(val, None)
                await event.edit(f"Цикл отправки остановлен в чате {val}.")
                return

            for chat_id, data in list(self.active_chats.items()):
                if data.get("cycle_id") == val:
                    del self.active_chats[chat_id]
                    self.last_opponent_msg.pop(chat_id, None)
                    self.hour_notified.pop(chat_id, None)
                    await event.edit(f"Цикл #{val} остановлен (чат {chat_id}).")
                    return

            await event.edit(f"Цикл #{val} не найден.")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.ss$'))
        async def cmd_status(event):
            if not self.active_chats:
                text = "Статус: нет активных чатов."
            else:
                text = "<b>Статус</b>\nАктивные чаты:\n"
                for cid, data in self.active_chats.items():
                    delay_str = self.format_delay(data['delay'])
                    targets_str = self.format_targets(data['targets'])
                    mode = data.get("mode")
                    if mode == "japan_mode":
                        mode_str = "jm"
                    elif mode == "suffix_only":
                        mode_str = "suffix"
                    else:
                        mode_str = "prefix+suffix"
                    reply_str = "реплай" if data.get("reply") else "без реплая"
                    cp = data.get("custom_prefix")
                    cp_str = f" | prefix: «{cp}»" if cp else ""
                    text += f"• #{data.get('cycle_id', '?')} | {cid} | {mode_str} | {reply_str} | {delay_str} | {targets_str}{cp_str}\n"
            media = None
            if os.path.exists('ss.gif'):
                media = 'ss.gif'
            elif os.path.exists('ss.mp4'):
                media = 'ss.mp4'
            if media:
                await self.client.send_file(event.chat_id, media, caption=text, parse_mode='html')
                await event.delete()
            else:
                await event.edit(text, parse_mode='html')

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.(id|айди)$'))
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
                f"<b>Данные пользователя</b>\n"
                f"Имя: {escape_html(first_name)}\n"
                f"Юзернейм: {username}\n"
                f"ID: {user_id}\n"
                f"ID чата: {event.chat_id}"
            )
            await event.edit(text, parse_mode='html')

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.zs$'))
        async def cmd_zs(event):
            self.inject_enabled = not self.inject_enabled
            state = "включена" if self.inject_enabled else "выключена"
            await event.edit(f"Замена букв: {state}")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.tz$'))
        async def cmd_tz(event):
            self.pin_timer = not self.pin_timer
            state = "включено" if self.pin_timer else "выключено"
            await event.edit(f"Закрепление таймера: {state}")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.upt$'))
        async def cmd_upt(event):
            global UPTIME_RECORD
            t0 = time.time()
            current = time.time() - START_TIME
            if current > UPTIME_RECORD:
                UPTIME_RECORD = current
                _save_uptime_record(UPTIME_RECORD)
            try:
                await event.edit("ping...")
            except Exception:
                pass
            ping_ms = int((time.time() - t0) * 1000)
            text = (
                f"<b>Панхрония бот</b>\n\n"
                f"<code>ping</code>: {ping_ms} ms\n"
                f"<code>uptime</code>: {_fmt_uptime(current)}\n"
                f"<code>record</code>: {_fmt_uptime(UPTIME_RECORD)}\n"
                f"<code>last deploy</code>: {LAST_DEPLOY_DT.strftime('%d.%m.%Y %H:%M:%S')}"
            )
            await event.edit(text, parse_mode='html')

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.uptR\s+(.+)$'))
        async def cmd_uptR(event):
            global UPTIME_RECORD
            raw = event.pattern_match.group(1).strip()
            sec = _parse_uptime_str(raw)
            if sec <= 0:
                await event.edit("Укажи время: 5d 2h 30m")
                return
            UPTIME_RECORD = sec
            _save_uptime_record(sec)
            await event.edit(f"Рекорд установлен: {_fmt_uptime(sec)}")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.timer(?:\s+(.*))?$'))
        async def cmd_timer(event):
            raw = event.pattern_match.group(1)
            chat_id = event.chat_id

            if raw:
                parts = raw.strip().split()
                if parts and parts[0].lower() == "off":
                    if len(parts) < 2:
                        await event.edit("Укажи id чата: .timer off <id>")
                        return
                    try:
                        target_chat = int(parts[1])
                    except ValueError:
                        await event.edit("Неверный id чата.")
                        return
                    self.timer_seconds.pop(target_chat, None)
                    self.last_opponent_msg.pop(target_chat, None)
                    self.hour_notified.pop(target_chat, None)
                    await event.edit(f"Таймер молчания выключен в чате {target_chat}.")
                    return

            if not raw:
                current = self.timer_seconds.get(chat_id, 3600)
                await event.edit(f"Текущий таймер молчания: {current} сек.")
                return

            tokens = raw.strip().split()
            token = tokens[0].lower()
            seconds = self._to_seconds(token)
            if seconds is None:
                await event.edit("Используй: .timer 30m / .timer 2h / .timer 0 / .timer off <id>")
                return

            if seconds <= 0:
                self.timer_seconds.pop(chat_id, None)
                self.last_opponent_msg.pop(chat_id, None)
                self.hour_notified.pop(chat_id, None)
                await event.edit("Таймер молчания сброшен на дефолт (3600 сек).")
            else:
                self.timer_seconds[chat_id] = seconds
                await event.edit(f"Таймер молчания установлен: {seconds} сек.")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.r(?:\s+(off)\s+(-?\d+)|(?:\s+(-?\d+)))?$'))
        async def cmd_r(event):
            off = event.pattern_match.group(1)
            off_id = event.pattern_match.group(2)
            on_id = event.pattern_match.group(3)
            if off == 'off' and off_id:
                chat_id = int(off_id)
                self.reply_chats.discard(chat_id)
                await event.edit(f"Авто-ответы выключены в чате {chat_id}")
            elif on_id:
                chat_id = int(on_id)
                self.reply_chats.add(chat_id)
                await event.edit(f"Авто-ответы включены в чате {chat_id}")
            else:
                await event.edit("Используй: .r <id> или .r off <id>")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+ignore\s+(-?\d+)$'))
        async def cmd_reply_ignore(event):
            uid = int(event.pattern_match.group(1))
            self.reply_ignore.add(uid)
            await event.edit(f"Авто-ответы игнорируют пользователя {uid}")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+unignore\s+(-?\d+)$'))
        async def cmd_reply_unignore(event):
            uid = int(event.pattern_match.group(1))
            self.reply_ignore.discard(uid)
            await event.edit(f"Авто-ответы снова реагируют на {uid}")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+list$'))
        async def cmd_reply_list(event):
            if not self.reply_map:
                await event.edit("Список авто-ответов пуст.")
                return
            lines = []
            for i, (word, answer) in enumerate(self.reply_map.items(), 1):
                lines.append(f"{i}. «{word}» → «{answer}»")
            text = "Авто-ответы:\n" + "\n".join(lines)
            await event.edit(text)

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+add\s+(.+?)\s*-\s*(.+)$'))
        async def cmd_reply_add(event):
            word = event.pattern_match.group(1).strip().lower()
            answer = event.pattern_match.group(2).strip()
            self.reply_map[word] = answer
            await event.edit(f"Добавлено: «{word}» → «{answer}»")

        @c.on(events.NewMessage(outgoing=True, pattern=r'^\.r\s+del\s+(\d+)$'))
        async def cmd_reply_del(event):
            idx = int(event.pattern_match.group(1)) - 1
            keys = list(self.reply_map.keys())
            if 0 <= idx < len(keys):
                word = keys[idx]
                del self.reply_map[word]
                await event.edit(f"Удалено: «{word}»")
            else:
                await event.edit(f"Нет записи с номером {idx + 1}. Смотри .r list")

        @c.on(events.NewMessage(incoming=True))
        async def auto_reply(event):
            if event.chat_id not in self.reply_chats:
                return
            if event.sender_id in self.reply_ignore:
                return
            if not event.text:
                return

            now = time.time()
            if now < self.reply_cooldown_until.get(event.chat_id, 0):
                return

            text = event.text.strip().lower()
            for key, reply in self.reply_map.items():
                if text == key:
                    self.reply_cooldown_until[event.chat_id] = now + 5
                    try:
                        await event.reply(reply)
                    except Exception as e:
                        self.log(f"Авто-ответ ошибка: {e}")
                    return

        @c.on(events.NewMessage(incoming=True))
        async def track_opponent(event):
            chat_id = event.chat_id
            if chat_id not in self.active_chats:
                return
            if not event.text and not event.media:
                return
            sender = await event.get_sender()
            if not sender:
                return
            targets = self.active_chats[chat_id].get("targets", [])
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
            self.last_opponent_msg[chat_id] = {
                "time": now,
                "link": msg_link,
                "user": user_link,
                "msg_id": event.id,
                "target_id": sender.id,
            }
            self.hour_notified[chat_id] = False

    async def chat_worker(self, chat_id):
        while True:
            try:
                data = self.active_chats.get(chat_id)
                if not data:
                    self.log(f"Воркер чата {chat_id} остановлен")
                    return

                targets = data["targets"]
                delay = data["delay"]
                mode = data.get("mode", "prefix_suffix")
                use_reply = data.get("reply", False)
                message_id = data.get("message_id")

                last = self.last_opponent_msg.get(chat_id)
                if last and not self.hour_notified.get(chat_id, False):
                    target_ids = {uid for uid, _, _, _ in targets if uid}
                    if last.get("target_id") in target_ids:
                        elapsed = (datetime.datetime.now() - last["time"]).total_seconds()
                        threshold = self.timer_seconds.get(chat_id, 3600)
                        if elapsed >= threshold:
                            time_str = last["time"].strftime("%Y-%m-%d %H:%M:%S")
                            link = last.get("link", "")
                            link_part = f' | <a href="{link}">ссылка</a>' if link else ""
                            if threshold == 3600:
                                title = "Час молчания"
                            elif threshold == 60:
                                title = "Минута молчания"
                            else:
                                title = f"Молчание {threshold} сек."
                            text_silence = (
                                f"<b>{title}</b>\n"
                                f"Цель — {last['user']}\n"
                                f"Последнее сообщение — {time_str}{link_part}"
                            )
                            media = timer_media()
                            try:
                                if media:
                                    sent = await self.client.send_file(chat_id, media, caption=text_silence, parse_mode='html')
                                else:
                                    sent = await self.client.send_message(chat_id, text_silence, parse_mode='html')
                                self.log(f"Чат {chat_id}: уведомление о молчании")
                                if self.pin_timer:
                                    try:
                                        await self.client.pin_message(chat_id, sent.id, notify=False)
                                    except errors.ChatAdminRequiredError:
                                        self.log(f"Чат {chat_id}: нет прав на закрепление")
                                    except Exception as e:
                                        self.log(f"Чат {chat_id}: ошибка закрепления {e}")
                            except Exception as e:
                                self.log(f"Чат {chat_id}: ошибка уведомления {e}")
                            self.hour_notified[chat_id] = True

                if mode == "japan_mode":
                    phrases = load_jm_phrases()
                    custom_prefix = data.get("custom_prefix")
                    text = self.build_jm_text(phrases, targets, custom_prefix)
                    if text is None:
                        self.log("Ожидание: нет фраз в japanMode.txt")
                        await asyncio.sleep(5)
                        continue
                elif mode == "suffix_only":
                    right = self.next_suffix()
                    if right is None:
                        self.log("Ожидание: нет фраз в suffix.txt")
                        await asyncio.sleep(5)
                        continue
                    text = self.build_suffix_only(targets)
                else:
                    right = self.next_suffix()
                    if right is None:
                        self.log("Ожидание: нет фраз в suffix.txt")
                        await asyncio.sleep(5)
                        continue
                    custom_prefix = data.get("custom_prefix")
                    if custom_prefix:
                        left = custom_prefix
                    else:
                        left = next_prefix(len(targets))
                        if left is None:
                            self.log("Ожидание: нет фраз в prefix.txt")
                            await asyncio.sleep(5)
                            continue
                    text = self.build_full_text(left, right, targets, custom_prefix)

                photo = data.get("photo")
                try:
                    if photo is not None:
                        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                            tmp_path = tmp.name
                        try:
                            await self.client.download_media(photo, file=tmp_path)
                            await self.client.send_file(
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
                        await self.client.send_message(chat_id, text, reply_to=message_id, parse_mode='html')
                    else:
                        await self.client.send_message(chat_id, text, parse_mode='html')
                    self.log(f"Чат {chat_id}: отправлено {text[:50]}...")
                except errors.FloodWaitError as e:
                    self.log(f"Чат {chat_id}: FloodWait {e.seconds} сек.")
                    await asyncio.sleep(e.seconds + 5)
                    continue
                except Exception as e:
                    self.log(f"Чат {chat_id}: ошибка отправки {e}")

                await asyncio.sleep(self.get_delay(delay))
            except asyncio.CancelledError:
                return
            except Exception as e:
                self.log(f"Чат {chat_id}: ошибка воркера {e}")
                await asyncio.sleep(5)

    async def manager_loop(self):
        while True:
            try:
                for chat_id in list(self.active_chats.keys()):
                    if chat_id not in self.worker_tasks or self.worker_tasks[chat_id].done():
                        self.worker_tasks[chat_id] = asyncio.create_task(self.chat_worker(chat_id))
                for chat_id in list(self.worker_tasks.keys()):
                    if chat_id not in self.active_chats:
                        self.worker_tasks[chat_id].cancel()
                        del self.worker_tasks[chat_id]
                await asyncio.sleep(1)
            except Exception as e:
                self.log(f"Ошибка менеджера задач: {e}")
                await asyncio.sleep(5)


async def run_account(acc):
    name = acc["name"]
    session_path = acc["session"] + ".session"

    if not os.path.exists(session_path):
        print(f"[{name}] Файл сессии {session_path} не найден — аккаунт пропущен.")
        return

    client = TelegramClient(acc["session"], acc["api_id"], acc["api_hash"])
    client.parse_mode = 'html'

    try:
        print(f"[{name}] Подключение...")
        await client.connect()
        if await client.is_user_authorized():
            print(f"[{name}] Сессия найдена.")
        else:
            print(f"[{name}] Сессия не авторизована — аккаунт пропущен.")
            await client.disconnect()
            return
    except errors.ApiIdInvalidError:
        print(f"[{name}] ОШИБКА: неверные api_id/api_hash — аккаунт пропущен.")
        return
    except Exception as e:
        print(f"[{name}] ОШИБКА подключения: {e} — аккаунт пропущен.")
        return

    bot = BotInstance(name, client)
    await bot.manager_loop()


async def main():
    await asyncio.gather(*(run_account(acc) for acc in ACCOUNTS), return_exceptions=True)

if __name__ == '__main__':
    while True:
        try:
            asyncio.run(main())
        except Exception as e:
            print(f"Критическая ошибка: {e}. Перезапуск через 60 сек.")
            import time
            time.sleep(60)
