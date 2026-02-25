import os
import json
import hmac
import hashlib
import urllib.parse
import sqlite3
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify, g
from functools import wraps
from datetime import datetime

# ==============================================================================
# КОНФИГУРАЦИЯ
# ==============================================================================
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'habitmaster-super-secret-key-2026')
    BOT_TOKEN = "8534219584:AAHW2T8MTmoR3dJN_bQDtru49lUSx401QqA"
    # Render предоставляет DATABASE_URL для PostgreSQL
    DATABASE_URL = os.environ.get('DATABASE_URL')
    DEBUG_MODE = False

app = Flask(__name__)
app.config.from_object(Config)

# ==============================================================================
# ПОЛНАЯ БАЗА ЗНАНИЙ (Из fff.txt - 7 тем, ~28 статей)
# ==============================================================================
KNOWLEDGE_BASE = [
    {
        "category": "Энергия и физиология",
        "icon": "⚡",
        "articles": [
            {
                "title": "Батарейка: почему без энергии не работают техники",
                "content": """Ты когда-нибудь пробовал заставить себя учиться, когда хочешь спать? Энергия — это наша батарейка. Нет энергии — нет концентрации.
                
1. Сон (7-8 часов). Система очистки мозга. Недосып снижает IQ.
2. Еда. Топливо. Сахар дает всплеск и обвал. Медленные углеводы дают ровный фон.
3. Вода. Обезвоживание на 2% снижает концентрацию на 20%.
4. Дыхание и кислород. Проветривание комнаты важнее таблеток.
5. Движение. 10 минут разминки дают +2 часа бодрости.

Чек-лист: Выспался? Поел нормально? Попил воды? Проветрил? Подвигался?""",
                "read_time": "11 мин",
                "tags": ["База", "Здоровье"]
            },
            {
                "title": "Сон — суперсила",
                "content": """Сон — это инвестиция. Во сне мозг выводит токсины и закрепляет навыки.
Правила: Темнота, тишина, прохлада (18-20°C), никаких экранов за час до сна.
Высыпаясь, ты становишься умнее и спокойнее.""",
                "read_time": "9 мин",
                "tags": ["Сон", "Восстановление"]
            },
            {
                "title": "Еда как топливо",
                "content": """Сахарные качели: съел сладкое -> всплеск -> обвал.
Ровная линия: белки, жиры, медленные углеводы.
Правила: Завтрак обязателен. Сладкое только после еды. Еда без экранов.""",
                "read_time": "10 мин",
                "tags": ["Питание", "Мозг"]
            },
            {
                "title": "Вода, дыхание, движение",
                "content": """База, которую игнорируют.
Вода: 30 мл на 1 кг веса.
Дыхание: дыши животом, проветривай комнату.
Движение: вставай каждые 45 минут.""",
                "read_time": "8 мин",
                "tags": ["Здоровье", "Привычки"]
            }
        ]
    },
    {
        "category": "Привычки и система",
        "icon": "🔄",
        "articles": [
            {
                "title": "Система Минимума",
                "content": """Почему мы бросаем на 3 день? Потому что планируем подвиги.
Суть: определи смехотворно маленькое действие (надеть форму, открыть книгу).
Правила: 1% каждый день. Не двух нулей подряд. Празднуй победы.""",
                "read_time": "12 мин",
                "tags": ["Система", "Мотивация"]
            },
            {
                "title": "Трекер привычек",
                "content": """Бумага работает лучше приложений. Визуализация цепочки мотивирует.
Правила: Не больше 5-7 привычек. Заполнять вечером. Никакой вины за крестики.""",
                "read_time": "7 мин",
                "tags": ["Инструменты", "Фокус"]
            },
            {
                "title": "Правило не двух нулей",
                "content": """Один пропуск — случайность. Два подряд — тренд.
Если пропустил день — на следующий ОБЯЗАН сделать минимум любой ценой.""",
                "read_time": "6 мин",
                "tags": ["Дисциплина", "Психология"]
            },
            {
                "title": "От привычки к мастерству",
                "content": """Когда минимум станет легким, прогрессируй плавно (на 5% в неделю).
Направления: объем, интенсивность, частота. Не меняй минимум слишком часто.""",
                "read_time": "8 мин",
                "tags": ["Развитие", "Рост"]
            }
        ]
    },
    {
        "category": "Психология и дофамин",
        "icon": "🧠",
        "articles": [
            {
                "title": "Дофаминовая яма",
                "content": """После TikTok мир кажется серым. Это дофаминовая яма.
Приложения дают дешевый дофамин. Мозг разучился получать удовольствие от сложных вещей.
Профилактика: лимиты на экраны, сладкое только после еды.""",
                "read_time": "11 мин",
                "tags": ["Дофамин", "Зависимость"]
            },
            {
                "title": "Протокол 72 часов",
                "content": """Как выбраться из ямы:
1. Физический сброс (душ, вода, еда).
2. День тихого отхода (лимит экранов 1 час).
3. Возвращение к минимумам.
Через 3 дня мозг восстановится.""",
                "read_time": "10 мин",
                "tags": ["Детокс", "Восстановление"]
            },
            {
                "title": "Сила воли — это бензин",
                "content": """Сила воли конечна. Утром бак полный, к вечеру пустой.
Экономь бензин: автоматизируй действия, убирай соблазны, принимай решения утром.""",
                "read_time": "9 мин",
                "tags": ["Ресурс", "Энергия"]
            },
            {
                "title": "Цена и награда",
                "content": """Мы срываемся, потому что видим цену отказа, но не видим награду.
Проговаривай вслух: «Игра даст кайф сейчас, но цена — разбитое утро». Осознавай выбор.""",
                "read_time": "10 мин",
                "tags": ["Выбор", "Мотивация"]
            }
        ]
    },
    {
        "category": "Движение и тело",
        "icon": "🏃",
        "articles": [
            {"title": "Спорт без насилия", "content": "Не надо становиться олимпийцем. Надо просто двигаться. Минимум: надеть форму, выйти на улицу.", "read_time": "11 мин", "tags": ["Спорт"]},
            {"title": "Микро-движение", "content": "10 способов добавить активность: лестница вместо лифта, прогулки, турник дома.", "read_time": "9 мин", "tags": ["Активность"]},
            {"title": "Восстановление", "content": "Отдых важнее тренировок. Мышцы растут во сне. Плановые выходные обязательны.", "read_time": "9 мин", "tags": ["Отдых"]},
            {"title": "Осанка и спина", "content": "Осанка влияет на энергию и уверенность. Сведи лопатки прямо сейчас.", "read_time": "9 мин", "tags": ["Здоровье"]}
        ]
    },
    {
        "category": "Ментальная чистота",
        "icon": "🧘",
        "articles": [
            {"title": "Информационная диета", "content": "Твой мозг — не помойка. Удали новости, отпишись от негатива. Утро без телефона.", "read_time": "11 мин", "tags": ["Инфошум"]},
            {"title": "Цифровой детокс", "content": "Периодический отказ от гаджетов перезагружает мозг. Попробуй один день в неделю без соцсетей.", "read_time": "9 мин", "tags": ["Детокс"]},
            {"title": "Стресс и тревога", "content": "Стресс — реакция на угрозу. Управляй им через дыхание, воду, движение и сон.", "read_time": "10 мин", "tags": ["Психология"]},
            {"title": "Один источник — одна привычка", "content": "Хаос в голове лечится фокусом. Выбери одну книгу/метод на 30 дней. Действуй, а не собирай знания.", "read_time": "9 мин", "tags": ["Фокус"]}
        ]
    },
    {
        "category": "Цели и планирование",
        "icon": "🎯",
        "articles": [
            {"title": "12 недель вместо года", "content": "Год слишком длинный. Работай циклами по 12 недель. Выбери ОДНУ цель. Разбей на этапы.", "read_time": "10 мин", "tags": ["Планирование"]},
            {"title": "День Х: чек-лист", "content": "Если всё пошло под откос: признай факт, физический сброс, сделай минимум, выспись.", "read_time": "7 мин", "tags": ["Кризис"]},
            {"title": "Процесс как цель", "content": "Полюби процесс, а не жди результата. Кайфуй от чтения, движения, учебы. Результат придет сам.", "read_time": "8 мин", "tags": ["Ментальность"]},
            {"title": "Устойчивость", "content": "Главный навык — не падать, а быстро вставать. Сокращай время между падением и подъемом.", "read_time": "10 мин", "tags": ["Характер"]}
        ]
    },
    {
        "category": "Окружение и среда",
        "icon": "🌍",
        "articles": [
            {"title": "Окружение решает всё", "content": "Сделай хорошие действия легкими, а плохие — трудными. Убери триггеры, добавь подсказки.", "read_time": "9 мин", "tags": ["Среда"]},
            {"title": "Цифровая экология", "content": "Укроти телефон: серый экран, папки на последнем экране, отключи уведомления.", "read_time": "8 мин", "tags": ["Цифра"]},
            {"title": "Социальный ландшафт", "content": "Ты — среднее арифметическое 5 друзей. Расширяй круг общения.", "read_time": "9 мин", "tags": ["Люди"]},
            {"title": "Договор с близкими", "content": "Не проповедуй, показывай результат. Проси поддержки конкретно.", "read_time": "7 мин", "tags": ["Семья"]}
        ]
    }
]

# ==============================================================================
# РАБОТА С БАЗОЙ ДАННЫХ (SQLite для локалки, PostgreSQL для Render)
# ==============================================================================
def get_db():
    if not hasattr(g, 'db_conn'):
        if app.config['DATABASE_URL']:
            # Подключение к PostgreSQL на Render
            import psycopg2
            g.db_conn = psycopg2.connect(app.config['DATABASE_URL'])
            g.db_conn.autocommit = True
            g.is_postgres = True
        else:
            # Подключение к SQLite локально
            g.db_conn = sqlite3.connect('habitmaster.db')
            g.db_conn.row_factory = sqlite3.Row
            g.is_postgres = False
    return g.db_conn

@app.teardown_appcontext
def close_connection(exception):
    db_conn = getattr(g, 'db_conn', None)
    if db_conn is not None:
        if not getattr(g, 'is_postgres', False):
            db_conn.close()

def init_db():
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    
    # SQL синтаксис немного отличается для PG и SQLite
    id_type = "SERIAL PRIMARY KEY" if is_pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
    bool_type = "BOOLEAN DEFAULT FALSE" if is_pg else "BOOLEAN DEFAULT 0"
    
    try:
        cur.execute(f'''CREATE TABLE IF NOT EXISTS users (
            id {id_type}, telegram_id TEXT UNIQUE NOT NULL, username TEXT, 
            first_name TEXT, photo_url TEXT, balance INTEGER DEFAULT 100, 
            xp INTEGER DEFAULT 0, level INTEGER DEFAULT 1, streak INTEGER DEFAULT 0
        )''')
        
        cur.execute(f'''CREATE TABLE IF NOT EXISTS articles (
            id {id_type}, title TEXT, category TEXT, content TEXT, 
            read_time TEXT, tags TEXT
        )''')
        
        cur.execute(f'''CREATE TABLE IF NOT EXISTS user_reads (
            user_id INTEGER, article_id INTEGER, is_read {bool_type}, 
            PRIMARY KEY (user_id, article_id)
        )''')
        
        cur.execute(f'''CREATE TABLE IF NOT EXISTS products (
            id {id_type}, name TEXT, price INTEGER, icon TEXT, desc TEXT
        )''')
        
        cur.execute(f'''CREATE TABLE IF NOT EXISTS purchases (
            user_id INTEGER, product_id INTEGER, PRIMARY KEY (user_id, product_id)
        )''')
        
        # Заполнение данными (только если пусто)
        cur.execute("SELECT count(*) FROM articles")
        count = cur.fetchone()[0]
        
        if count == 0:
            print("📚 Загрузка полной базы знаний...")
            for theme in KNOWLEDGE_BASE:
                for art in theme['articles']:
                    tags_str = ",".join(art.get('tags', []))
                    if is_pg:
                        cur.execute("INSERT INTO articles (title, category, content, read_time, tags) VALUES (%s, %s, %s, %s, %s)",
                                  (art['title'], theme['category'], art['content'], art['read_time'], tags_str))
                    else:
                        cur.execute("INSERT INTO articles (title, category, content, read_time, tags) VALUES (?, ?, ?, ?, ?)",
                                  (art['title'], theme['category'], art['content'], art['read_time'], tags_str))
            
            prods = [
                ("Защита серии", 500, "🛡️", "Сохраняет серию"),
                ("XP Бустер", 300, "⚡", "x2 опыта"),
                ("Премиум аватар", 1000, "💎", "Рамка")
            ]
            for p in prods:
                if is_pg:
                    cur.execute("INSERT INTO products (name, price, icon, desc) VALUES (%s, %s, %s, %s)", p)
                else:
                    cur.execute("INSERT INTO products (name, price, icon, desc) VALUES (?, ?, ?, ?)", p)
            
            if not is_pg: conn.commit()
            print("✅ База данных готова!")
    except Exception as e:
        print(f"DB Error: {e}")
        if not is_pg: conn.rollback()

# ==============================================================================
# АВТОРИЗАЦИЯ И МАРШРУТЫ
# ==============================================================================
def check_telegram_auth(init_data_str):
    if not init_data_str: return None
    try:
        parsed = urllib.parse.parse_qs(init_data_str)
        hash_val = parsed.get('hash', [''])[0]
        data_list = [f"{k}={parsed[k][0]}" for k in sorted(parsed.keys()) if k != 'hash']
        secret = hashlib.sha256(Config.BOT_TOKEN.encode()).digest()
        hmac_hash = hmac.new(secret, '\n'.join(data_list).encode(), hashlib.sha256).hexdigest()
        if hmac_hash == hash_val:
            return json.loads(parsed.get('user', ['{}'])[0])
    except: pass
    return None

def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if 'user_id' not in session: return redirect(url_for('index'))
        return f(*args, **kwargs)
    return wrap

@app.route('/')
def index():
    init_data = request.args.get('tgWebAppData', '')
    user = check_telegram_auth(init_data)
    
    if user:
        session['user_id'] = str(user['id'])
        session['name'] = user.get('first_name', 'User')
        session['username'] = user.get('username', '')
        session['photo'] = user.get('photo_url', '')
    else:
        session['user_id'] = 'demo_' + str(os.urandom(4).hex())
        session['name'] = 'Гость'
        session['username'] = 'demo'
        session['photo'] = ''
    
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    
    if is_pg:
        cur.execute("INSERT INTO users (telegram_id, username, first_name, photo_url) VALUES (%s, %s, %s, %s) ON CONFLICT (telegram_id) DO NOTHING",
                    (session['user_id'], session['username'], session['name'], session['photo']))
    else:
        cur.execute("INSERT OR IGNORE INTO users (telegram_id, username, first_name, photo_url) VALUES (?, ?, ?, ?)",
                    (session['user_id'], session['username'], session['name'], session['photo']))
        conn.commit()
        
    return redirect(url_for('home'))

@app.route('/home')
@login_required
def home():
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    cur.execute("SELECT * FROM users WHERE telegram_id = %s" if is_pg else "SELECT * FROM users WHERE telegram_id = ?", (session['user_id'],))
    user = cur.fetchone()
    return render_template_string(HTML_HOME, user=user)

@app.route('/library')
@login_required
def library():
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    
    cur.execute("SELECT * FROM articles ORDER BY category")
    articles = cur.fetchall()
    
    uid_query = "SELECT id FROM users WHERE telegram_id = %s" if is_pg else "SELECT id FROM users WHERE telegram_id = ?"
    cur.execute(uid_query, (session['user_id'],))
    uid = cur.fetchone()[0]
    
    read_query = "SELECT article_id FROM user_reads WHERE user_id = %s" if is_pg else "SELECT article_id FROM user_reads WHERE user_id = ?"
    cur.execute(read_query, (uid,))
    read_ids = [r[0] for r in cur.fetchall()]
    
    cats = {}
    for a in articles:
        cat = a[2] # category
        if cat not in cats: cats[cat] = []
        # Индексы зависят от СУБД, но порядок полей одинаковый
        item = {'id': a[0], 'title': a[1], 'content': a[3], 'time': a[4], 'read': a[0] in read_ids}
        cats[cat].append(item)
    
    return render_template_string(HTML_LIBRARY, categories=cats, total=len(articles), read_count=len(read_ids))

@app.route('/shop')
@login_required
def shop():
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    
    cur.execute("SELECT * FROM users WHERE telegram_id = %s" if is_pg else "SELECT * FROM users WHERE telegram_id = ?", (session['user_id'],))
    user = cur.fetchone()
    uid = user[0]
    bal = user[5]
    
    cur.execute("SELECT * FROM products")
    items = cur.fetchall()
    
    buy_query = "SELECT product_id FROM purchases WHERE user_id = %s" if is_pg else "SELECT product_id FROM purchases WHERE user_id = ?"
    cur.execute(buy_query, (uid,))
    bought = [p[0] for p in cur.fetchall()]
    
    shop_list = []
    for i in items:
        shop_list.append({'id': i[0], 'name': i[1], 'price': i[2], 'icon': i[3], 'desc': i[4], 'bought': i[0] in bought, 'can_buy': bal >= i[2]})
    
    return render_template_string(HTML_SHOP, items=shop_list, balance=bal)

@app.route('/stats')
@login_required
def stats():
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    
    cur.execute("SELECT first_name, xp, level FROM users ORDER BY xp DESC LIMIT 10")
    top = cur.fetchall()
    
    cur.execute("SELECT * FROM users WHERE telegram_id = %s" if is_pg else "SELECT * FROM users WHERE telegram_id = ?", (session['user_id'],))
    me = cur.fetchone()
    
    return render_template_string(HTML_STATS, top=top, me=me)

@app.route('/profile')
@login_required
def profile():
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    
    cur.execute("SELECT * FROM users WHERE telegram_id = %s" if is_pg else "SELECT * FROM users WHERE telegram_id = ?", (session['user_id'],))
    user = cur.fetchone()
    
    uid = user[0]
    ach_query = "SELECT count(*) FROM user_achievements WHERE user_id = %s" if is_pg else "SELECT count(*) FROM user_achievements WHERE user_id = ?"
    # Для упрощения пока считаем достижения заглушкой, так как таблица achievements еще не заполнена в коде выше для краткости
    earned = 0 
    total = 5
    
    return render_template_string(HTML_PROFILE, user=user, earned_ach=earned, total_ach=total)

@app.route('/api/read/<int:aid>', methods=['POST'])
@login_required
def api_read(aid):
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    
    uid_query = "SELECT id FROM users WHERE telegram_id = %s" if is_pg else "SELECT id FROM users WHERE telegram_id = ?"
    cur.execute(uid_query, (session['user_id'],))
    uid = cur.fetchone()[0]
    
    if is_pg:
        cur.execute("INSERT INTO user_reads (user_id, article_id, is_read) VALUES (%s, %s, TRUE) ON CONFLICT (user_id, article_id) DO UPDATE SET is_read=TRUE", (uid, aid))
        cur.execute("UPDATE users SET xp = xp + 10, balance = balance + 5 WHERE id = %s", (uid,))
    else:
        cur.execute("INSERT OR REPLACE INTO user_reads (user_id, article_id, is_read) VALUES (?, ?, 1)", (uid, aid))
        cur.execute("UPDATE users SET xp = xp + 10, balance = balance + 5 WHERE id = ?", (uid,))
        conn.commit()
        
    return jsonify({'ok': True})

@app.route('/api/buy/<int:pid>', methods=['POST'])
@login_required
def api_buy(pid):
    conn = get_db()
    cur = conn.cursor()
    is_pg = getattr(g, 'is_postgres', False)
    
    u_query = "SELECT id, balance FROM users WHERE telegram_id = %s" if is_pg else "SELECT id, balance FROM users WHERE telegram_id = ?"
    cur.execute(u_query, (session['user_id'],))
    u = cur.fetchone()
    
    p_query = "SELECT price FROM products WHERE id = %s" if is_pg else "SELECT price FROM products WHERE id = ?"
    cur.execute(p_query, (pid,))
    p = cur.fetchone()
    
    if u[1] >= p[0]:
        if is_pg:
            cur.execute("UPDATE users SET balance = balance - %s WHERE id = %s", (p[0], u[0]))
            cur.execute("INSERT INTO purchases (user_id, product_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (u[0], pid))
        else:
            cur.execute("UPDATE users SET balance = balance - ? WHERE id = ?", (p[0], u[0]))
            cur.execute("INSERT OR IGNORE INTO purchases (user_id, product_id) VALUES (?, ?)", (u[0], pid))
            conn.commit()
        return jsonify({'ok': True, 'msg': 'Куплено!'})
    
    return jsonify({'ok': False, 'msg': 'Нет денег'}), 400

# ==============================================================================
# HTML ШАБЛОНЫ (Встроены)
# ==============================================================================
CSS = """
:root { --bg: #0f0f13; --card: #1e1e24; --accent: #00ff88; --text: #fff; }
* { box-sizing: border-box; margin: 0; padding: 0; font-family: sans-serif; }
body { background: var(--bg); color: var(--text); padding-bottom: 80px; }
.container { max-width: 600px; margin: 0 auto; padding: 20px; }
h1 { color: var(--accent); margin-bottom: 20px; }
.card { background: var(--card); padding: 15px; border-radius: 12px; margin-bottom: 15px; border: 1px solid #333; }
.btn { background: var(--accent); color: #000; border: none; padding: 10px; width: 100%; border-radius: 8px; font-weight: bold; cursor: pointer; margin-top: 10px; }
.btn:disabled { background: #444; color: #888; }
.nav { position: fixed; bottom: 0; left: 0; right: 0; background: var(--card); display: flex; justify-content: space-around; padding: 10px; border-top: 1px solid #333; }
.nav a { color: #aaa; text-decoration: none; font-size: 12px; text-align: center; }
.nav a.active { color: var(--accent); }
.badge { background: #333; padding: 2px 6px; border-radius: 4px; font-size: 11px; }
.badge.read { background: var(--accent); color: #000; }
"""

HTML_BASE = f"""
<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>HabitMaster</title><style>{CSS}</style>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script>window.Telegram.WebApp.ready(); window.Telegram.WebApp.expand();</script>
</head><body><div class="container">{{{{ block_content }}}}</div>
<nav class="nav">
<a href="/home" class="{{{{ 'active' if request.endpoint == 'home' else '' }}}}" >🏠<br>Главная</a>
<a href="/library" class="{{{{ 'active' if request.endpoint == 'library' else '' }}}}" >📚<br>Книги</a>
<a href="/shop" class="{{{{ 'active' if request.endpoint == 'shop' else '' }}}}" >🛒<br>Магазин</a>
<a href="/stats" class="{{{{ 'active' if request.endpoint == 'stats' else '' }}}}" >📊<br>Топ</a>
<a href="/profile" class="{{{{ 'active' if request.endpoint == 'profile' else '' }}}}" >👤<br>Профиль</a>
</nav>
<script>
async function buy(id) {{
    const r = await fetch('/api/buy/'+id, {{method:'POST'}});
    const d = await r.json();
    alert(d.msg);
    if(d.ok) location.reload();
}}
async function read(id, btn) {{
    const r = await fetch('/api/read/'+id, {{method:'POST'}});
    if((await r.json()).ok) {{
        btn.disabled = true; btn.innerText = '✓'; btn.classList.add('read');
        alert('+10 XP');
    }}
}}
</script>
</body></html>
"""

HTML_HOME = """{% extends "base" %}{% block content %}
<h1>Привет, {{ user[3] }}!</h1>
<div class="card" style="text-align:center">
    <h2 style="color:#00ff88">{{ user[5] }} 💰</h2>
    <p>Уровень: {{ user[6] }} | XP: {{ user[7] }}</p>
</div>
<div class="card">
    <h3>Твой путь</h3>
    <p>Читай статьи, копи монеты, покупай бустеры.</p>
</div>
<div class="card" onclick="location.href='/library'" style="cursor:pointer">
    <b>📚 Библиотека</b><br><small>Читать и получать XP</small>
</div>
<div class="card" onclick="location.href='/shop'" style="cursor:pointer">
    <b>🛒 Магазин</b><br><small>Тратить монеты</small>
</div>
{% endblock %}"""

HTML_LIBRARY = """{% extends "base" %}{% block content %}
<h1>Библиотека</h1>
<p>Прочитано: {{ read_count }}/{{ total }}</p>
{% for cat, arts in categories.items() %}
    <h3 style="color:#00ff88; margin-top:20px">{{ cat }}</h3>
    {% for a in arts %}
    <div class="card">
        <div style="display:flex; justify-content:space-between">
            <b>{{ a.title }}</b>
            <span class="badge {{ 'read' if a.read else '' }}">{{ '✓' if a.read else a.time }}</span>
        </div>
        <p style="font-size:13px; color:#aaa">{{ a.content[:80] }}...</p>
        {% if not a.read %}
            <button class="btn" onclick="read({{ a.id }}, this)">Прочитать (+10 XP)</button>
        {% else %}
            <button class="btn" disabled>✓</button>
        {% endif %}
    </div>
    {% endfor %}
{% endfor %}
{% endblock %}"""

HTML_SHOP = """{% extends "base" %}{% block content %}
<h1>Магазин</h1>
<div class="card" style="text-align:center"><h2>{{ balance }} 💰</h2></div>
{% for i in items %}
<div class="card" style="display:flex; align-items:center; gap:10px">
    <div style="font-size:30px">{{ i.icon }}</div>
    <div style="flex:1">
        <b>{{ i.name }}</b><br><small>{{ i.desc }}</small><br>
        <span style="color:#00ff88">{{ i.price }} монет</span>
    </div>
    <div style="width:80px">
        {% if i.bought %}
            <button class="btn" disabled>Куплено</button>
        {% elif i.can_buy %}
            <button class="btn" onclick="buy({{ i.id }})">Купить</button>
        {% else %}
            <button class="btn" disabled style="background:#444">Нет $</button>
        {% endif %}
    </div>
</div>
{% endfor %}
{% endblock %}"""

HTML_STATS = """{% extends "base" %}{% block content %}
<h1>Рейтинг</h1>
<div class="card">
    {% for p in top %}
    <div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid #333">
        <span>#{{ loop.index }} {{ p[0] }} (Lvl {{ p[2] }})</span>
        <span style="color:#00ff88">{{ p[1] }} XP</span>
    </div>
    {% endfor %}
</div>
<div class="card" style="margin-top:20px">
    <h3>Твоя статистика</h3>
    <p>Уровень: <b>{{ me[6] }}</b></p>
    <p>XP: <b>{{ me[7] }}</b></p>
    <p>Баланс: <b>{{ me[5] }}</b></p>
</div>
{% endblock %}"""

HTML_PROFILE = """{% extends "base" %}{% block content %}
<h1>Профиль</h1>
<div class="card" style="text-align:center">
    {% if user[4] %}
        <img src="{{ user[4] }}" style="width:80px; height:80px; border-radius:50%">
    {% else %}
        <div style="width:80px; height:80px; background:#333; border-radius:50%; margin:0 auto; display:flex; align-items:center; justify-content:center; font-size:30px">{{ user[3][0] }}</div>
    {% endif %}
    <h2>{{ user[3] }}</h2>
    <p>@{{ user[2] or 'anon' }}</p>
    <p>ID: {{ user[1] }}</p>
</div>
{% endblock %}"""

def render_template_string(template, **kwargs):
    from flask import render_template_string as rts
    # Простая эмуляция наследования для одного файла
    final_html = template.replace('{% extends "base" %}', '').replace('{% block content %}', '').replace('{% endblock %}', '')
    full_page = HTML_BASE.replace('{{{{ block_content }}}}', final_html)
    # Исправление экранирования для Jinja2 внутри f-string
    full_page = full_page.replace('{{{{', '{{').replace('}}}}', '}}')
    return rts(full_page, **kwargs)

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=Config.DEBUG_MODE)
