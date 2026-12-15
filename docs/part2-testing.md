# ServiceTrack Tesla. Перевірки другої частини практики

Використовуйте гілку `practice/part-2`. Стабільний тег першої частини не містить цих перевірок.

## Тести та форма користувача

У новому віртуальному середовищі Python 3.12 виконайте:

```sh
python -m pip install -r requirements-test.txt
python -m pytest -v
python manage.py test workshop
node --test tests/*.test.js
```

Два параметризовані тести охоплюють вісім наборів аргументів для `parse_identifier` без створення БД. Для форми Django Admin у локальному демо використайте адміністратора, створеного через `seed_demo` без параметра `--no-admin-site`. На сторінці `/admin/auth/user/add/` виберіть створення без пароля для тестових записів. Перевірте створення унікального логіна, надсилання порожньої форми та межу 150/151 символ. Довше ім’я перевіряйте на рівні обробника форми, якщо браузер обмежує введення.

## Локальна перевірка навантаження

Потрібна нова локальна копія із SQLite, без виробничих даних. Зробіть міграції та створіть навчальні записи. Запустіть один процес Gunicorn в окремому терміналі.

```sh
python -m pip install -r requirements-container.txt -r requirements-load.txt
python manage.py migrate
DEMO_PASSWORD="$(openssl rand -hex 20)" python manage.py seed_demo
gunicorn config.wsgi:application --workers 1 --bind 127.0.0.1:18224
```

У другому терміналі активуйте те саме середовище. Для моделювання однієї сесії механіка створіть тестову сесію у цій одноразовій базі.

```sh
export LOCAL_SESSION="$(python manage.py shell -v 0 -c 'from django.test import Client; from django.contrib.auth import get_user_model; c=Client(); c.force_login(get_user_model().objects.get(username="mechanic")); print(c.cookies["sessionid"].value)')"
locust -f locustfile.py --web-host 127.0.0.1 --csv /tmp/st-local --csv-full-history
unset LOCAL_SESSION
```

Відкрийте http://127.0.0.1:8089 і натисніть Start. Один цикл за дві секунди включає головну сторінку і список замовлень. Початок із 10 користувачів, приріст 1/с, наступна ціль 50. Сценарій зупиняється після першого інтервалу з помилкою. На тесті 15 грудня перші 600 звернень до API пройшли, далі спрацювало обмеження DRF (HTTP 429). Пікові 50 запитів/с до першої відмови характеризують лише цей короткий прогін. Після перевірки зупиніть обидва процеси.

## Журнал і запуск у контейнерах

Події HTTP пишуться у stderr як JSON Lines. Пов'язуйте INFO та ERROR за `request_id`. Для перевірки відкрийте з навчальної сесії відсутнє замовлення `/api/orders/999999/`. При перенаправленні потоку ANSI-кольори вимикаються. Параметри пошуку, заголовки, тіла запитів і значення винятків у журнал не вносяться.

Для чистого запуску використайте [інструкцію Compose](../deploy/README.md), окремий проєкт і новий том. Задайте випадкові значення в локальному .env за зразком .env.example, зокрема DEMO_PASSWORD. База PostgreSQL доступна лише у внутрішній мережі Compose.

```sh
export COMPOSE_PROJECT_NAME=servicetrack_check
docker compose up --build --wait --wait-timeout 150
docker compose ps
```

Імпортуйте [колекцію Postman](../tests/customers.postman_collection.json) і передайте DEMO_PASSWORD у приватному середовищі. Вона перевіряє отримання CSRF, вхід і відповідь реального довідника клієнтів. Для командного запуску з Node.js та Newman передайте DEMO_PASSWORD і HTTP_PORT з того самого тестового оточення.

```sh
npm install --prefix /tmp/st-newman --ignore-scripts newman@6.2.1
export NODE_PATH=/tmp/st-newman/node_modules
node tests/run-postman.cjs
sh deploy/smoke-test.sh
node tests/run-postman.cjs
docker compose down
```

Перевірка перезапускає web і очікує готовності сервісів. Після зупинки іменований том зберігається.
