# Развёртывание на PythonAnywhere (бесплатно, работает постоянно)

Цель: демо автосервиса доступно по постоянной HTTPS-ссылке `https://<username>.pythonanywhere.com`.
Подходит для показа клиенту: сайт записи, админка, панель, страница КП.
Ограничение бесплатного плана: исходящие запросы из кода закрыты, поэтому Telegram/MAX-боты на этом хостинге не запускаются (демо-превью сообщений работают).

## Шаг 1. Создать аккаунт (5 минут)

1. Открой `https://www.pythonanywhere.com/registration/register/beginner/`.
2. Заполни: username (латиница), пароль, email. Подтверди почту.
3. Войди в аккаунт.

## Шаг 2. Загрузить проект

1. Файл `autoclub8-pythonanywhere.zip` (упакован заранее) — находится рядом с этой инструкцией / я передам путь.
2. В панели слева открой **Files** (файлы).
3. Зайди в папку `/home/<username>/`.
4. Нажми **Upload a file** и выбери zip (или перетащи).
5. ZIP появится в списке. Справа от него — кнопка **`…` → Extract here** (распаковать здесь). Появится папка `autoclub8-demo`.

## Шаг 3. Создать веб-приложение (ASGI/uvicorn)

1. Слева открой **Web**.
2. Нажми **Add a new web app** → **Next** → выбери **Manual configuration** → **Python 3.12** → **Next**.
3. В блоке **Code**:
   - Source directory: `/home/<username>/autoclub8-demo`
   - Working directory: `/home/<username>/autoclub8-demo`
   - **WSGI configuration file НЕ используется** — хостинг ASGI через uvicorn (см. п. 5).
4. В блоке **Virtualenv** нажми **Create a virtualenv** (Python 3.12). После создания нажми на ссылку виртуального окружения, откроется консоль, в ней выполни:
   ```
   pip install -r /home/<username>/autoclub8-demo/requirements.txt
   ```
5. Создай ASGI-сайт через API (или `pa website create`):
   ```
   pa website create --domain <username>.pythonanywhere.com --command '/home/<username>/.venv/bin/uvicorn --uds ${DOMAIN_SOCKET} --app-dir /home/<username>/autoclub8-demo app:app'
   ```
   (Внимание: `${DOMAIN_SOCKET}` должен попасть в команду буквально, без раскрытия.)
6. Reload и проверка: `https://<username>.pythonanywhere.com/api/health` → `{"ok":true}`.

## Шаг 4. База данных

База создаётся автоматически при первом запросе (`db.init()`). Если нужно пересоздать демо-данные:
1. Открой консоль: **Consoles → Bash**.
2. Выполни:
   ```
   cd /home/<username>/autoclub8-demo
   python db.py
   ```
3. Вернись на Web → Reload.

## Шаг 5. Полезное

- Страница КП: `https://<username>.pythonanywhere.com/kp`
- Панель для монитора: `https://<username>.pythonanywhere.com/panel`
- Проверка здоровья: `https://<username>.pythonanywhere.com/api/health`
- Кнопка «Демо» на витрине и в КП уже переведена на этот постоянный адрес (04.12.2026).

## Что НЕ работает на бесплатном плане

- Исходящие запросы из кода (bot.py, max_bot.py не смогут ходить к Telegram/MAX).
- Полноценные фоновые задачи и серверные кроны не нужны для демо.

Если позже понадобится полная «боевая мощь» (реальные боты, MAX webhook):
- Переезд на VPS + Docker (комплект готов: `Dockerfile`, `docker-compose.yml`, `deploy/`), либо
- платный план PythonAnywhere (убирает ограничение исходящих).
