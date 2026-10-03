# API Yatube

Учебный REST API для постов, групп и комментариев на Django 3.2 и
Django REST Framework 3.12.4. Для запуска используйте Python 3.10:
версии зависимостей закреплены в `requirements.txt`.

## Установка и запуск

Из корня репозитория создайте виртуальное окружение:

```bash
python -m venv venv
```

Активация в PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Активация в Linux/macOS:

```bash
source venv/bin/activate
```

Установите зависимости и подготовьте базу данных:

```bash
python -m pip install setuptools==68.2.2 wheel==0.41.3
python -m pip install -r requirements.txt
python yatube_api/manage.py migrate
python yatube_api/manage.py createsuperuser
python yatube_api/manage.py runserver
```

Версии инструментов сборки указаны для совместимости с закреплёнными
`packaging==21.3` и `pytest-pythonpath==0.7.3`.

Админка доступна по адресу `http://127.0.0.1:8000/admin/`.
В ней можно создавать группы и управлять постами и комментариями.
Для локальной разработки задан открытый демонстрационный `SECRET_KEY`;
собственный ключ передавайте через переменную окружения `DJANGO_SECRET_KEY`.

## Аутентификация и права

Отправьте POST-запрос на
`http://127.0.0.1:8000/api/v1/api-token-auth/` с JSON:

```json
{
  "username": "your_username",
  "password": "your_password"
}
```

Ответ содержит `token`. Для всех ресурсных запросов передавайте заголовок:

```text
Authorization: Token <token>
```

Без действительного токена ресурсные эндпоинты возвращают 401.
Любой аутентифицированный пользователь может читать контент.
Изменять и удалять посты и комментарии может только их автор;
попытка изменить чужой контент возвращает 403.
Группы доступны через API только для чтения.

## Эндпоинты

| URL | Методы |
| --- | --- |
| `/api/v1/api-token-auth/` | POST |
| `/api/v1/posts/` | GET, POST |
| `/api/v1/posts/{post_id}/` | GET, PUT, PATCH, DELETE |
| `/api/v1/groups/` | GET |
| `/api/v1/groups/{group_id}/` | GET |
| `/api/v1/posts/{post_id}/comments/` | GET, POST |
| `/api/v1/posts/{post_id}/comments/{comment_id}/` | GET, PUT, PATCH, DELETE |

Создание поста: `{"text": "Новый пост", "group": 1}`.
Поле `group` необязательно; изображение можно передать как multipart/form-data.
Создание комментария: `{"text": "Новый комментарий"}`.
Автор назначается по токену, а пост комментария — по URL.
Поля `author` и `post` комментария доступны только для чтения.

POST возвращает созданный объект с кодом 201; PUT и PATCH —
обновлённый объект с кодом 200; DELETE — пустой ответ с кодом 204.
Отсутствующие ресурсы, включая комментарий по URL другого поста,
возвращают 404; ошибки входных данных — 400.

## Проверки

Из корня репозитория с активным окружением:

```bash
python -m pytest
python yatube_api/manage.py check
python yatube_api/manage.py makemigrations --check --dry-run
```

Исходные тесты дополнены проверками неизменности автора и родительского
поста, границ вложенных URL, прав автора комментария и запрета изменения групп.

Коллекция Postman находится в
`postman_collection/CRUD_for_yatube.postman_collection.json`.
Инструкции по подготовке данных и запуску — в `postman_collection/README.md`.
Скрипт `set_up_data.sh` очищает базу, поэтому используйте его только
с отдельной тестовой базой. Коллекцию можно запускать в Postman или Newman;
она дополняет автотесты.
