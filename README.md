# LMS — Learning Management System

Backend-приложение образовательной платформы,
разработанное на Django REST Framework.

Учебный проект курса «Python-разработчик» Skypro.

## Выполненные домашние задания

- 30.1 — ViewSets и Generics
- 30.2 — Сериализаторы и фильтрация
- 31.1 — Права доступа и JWT-аутентификация

## Стек технологий

- Python 3.12
- Django 5.2
- Django REST Framework
- PostgreSQL
- Poetry
- Django Filter
- Simple JWT
- Pillow
- python-dotenv

## Функциональность

### Курсы и уроки

- CRUD курсов через ModelViewSet.
- CRUD уроков через GenericAPIView.
- Связь уроков с курсами.
- Подсчёт количества уроков через SerializerMethodField.
- Вложенная сериализация уроков.
- Автоматическое назначение владельца при создании.
- Ограничение доступа к чужим объектам.
- Защита оплаченных курсов и уроков от удаления.

### Пользователи

- Кастомная модель пользователя.
- Авторизация по email.
- Регистрация пользователей.
- Просмотр, редактирование и удаление профиля.
- Безопасное хеширование паролей.
- JWT-аутентификация.
- Получение и обновление токенов.
- Разграничение публичной и приватной информации.
- История платежей в собственном профиле.

### Платежи

- Оплата курса или отдельного урока.
- Оплата наличными или переводом на счёт.
- Фильтрация по курсу, уроку и способу оплаты.
- Сортировка по дате оплаты.
- Проверка положительной суммы платежа.
- Ограничение доступа к чужим платежам.
- Фикстура и команда создания демонстрационных данных.

## Права доступа

| Действие | Владелец | Модератор |
|---|---|---|
| Просмотр своих объектов | Да | Да |
| Просмотр чужих объектов | Нет | Да |
| Создание объектов | Да | Нет |
| Редактирование своих объектов | Да | Да |
| Редактирование чужих объектов | Нет | Да |
| Удаление своих объектов | Да | Нет |
| Удаление чужих объектов | Нет | Нет |

Неавторизованные пользователи не имеют доступа
к защищённым эндпоинтам.

Модераторы определяются через группу Moderators.

Пользователь может просматривать чужие профили,
но редактировать и удалять только собственный.

Приватная информация и история платежей
других пользователей недоступны.

## API

### Курсы

| Метод | URL | Описание |
|---|---|---|
| GET | /api/courses/ | Список курсов |
| POST | /api/courses/ | Создание курса |
| GET | /api/courses/{id}/ | Просмотр курса |
| PUT | /api/courses/{id}/ | Обновление курса |
| PATCH | /api/courses/{id}/ | Частичное обновление |
| DELETE | /api/courses/{id}/ | Удаление курса |

### Уроки

| Метод | URL | Описание |
|---|---|---|
| GET | /api/lessons/ | Список уроков |
| POST | /api/lessons/create/ | Создание урока |
| GET | /api/lessons/{id}/ | Просмотр урока |
| PUT | /api/lessons/{id}/update/ | Обновление урока |
| PATCH | /api/lessons/{id}/update/ | Частичное обновление |
| DELETE | /api/lessons/{id}/delete/ | Удаление урока |

### Пользователи

| Метод | URL | Описание |
|---|---|---|
| GET | /api/users/ | Список пользователей |
| POST | /api/users/register/ | Регистрация |
| GET | /api/users/{id}/ | Просмотр профиля |
| PUT | /api/users/{id}/ | Обновление профиля |
| PATCH | /api/users/{id}/ | Частичное обновление |
| DELETE | /api/users/{id}/ | Удаление профиля |

### JWT-аутентификация

| Метод | URL | Описание |
|---|---|---|
| POST | /api/token/ | Получение пары токенов |
| POST | /api/token/refresh/ | Обновление access-токена |

Для получения токена необходимо передать email и пароль:

```json
{
    "email": "user@example.com",
    "password": "your_password"
}
```

Для доступа к защищённым эндпоинтам используется
HTTP-заголовок:

```text
Authorization: Bearer <access_token>
```

### Платежи

| Метод | URL | Описание |
|---|---|---|
| GET | /api/users/payments/ | Список платежей |

Доступные параметры фильтрации:

- course — ID курса.
- lesson — ID урока.
- payment_method — cash или transfer.
- ordering — payment_date или -payment_date.

Примеры запросов:

```text
/api/users/payments/?payment_method=cash
/api/users/payments/?course=1
/api/users/payments/?lesson=1
/api/users/payments/?ordering=payment_date
/api/users/payments/?ordering=-payment_date
```

ID объектов необходимо заменять на существующие
значения из базы данных.

## Установка и запуск

### 1. Клонирование репозитория

```bash
git clone git@github.com:oxtishina-svg/Module_7.git
cd Module_7
```

### 2. Установка зависимостей

```bash
poetry install
```

### 3. Настройка окружения

Создайте файл .env на основе .env.example.

Укажите параметры подключения к PostgreSQL
и секретный ключ Django.

```env
SECRET_KEY=your_secret_key
DEBUG=True
DB_NAME=homework_30_1
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

Предварительно создайте соответствующую базу данных
в PostgreSQL.

### 4. Применение миграций

```bash
poetry run python manage.py migrate
```

### 5. Создание суперпользователя

```bash
poetry run python manage.py createsuperuser
```

### 6. Демонстрационные данные

Создание пользователей, модератора, курсов и уроков:

```bash
poetry run python manage.py create_demo_users
```

Создание демонстрационных платежей:

```bash
poetry run python manage.py create_payments
```

### 7. Запуск сервера

```bash
poetry run python manage.py runserver
```

API:

http://127.0.0.1:8000/api/

Административная панель:

http://127.0.0.1:8000/admin/

## Тестирование

Проект содержит 74 автоматических теста.

| Категория | Количество |
|---|---:|
| Курсы, уроки и права доступа | 32 |
| Вложенные сериализаторы | 4 |
| Пользователи и JWT | 23 |
| Платежи | 15 |
| Всего | 74 |

Проверяются:

- CRUD-операции.
- JWT-аутентификация.
- Обновление токенов.
- Регистрация пользователей.
- Хеширование паролей.
- Права владельцев и модераторов.
- Защита приватных данных.
- Вложенная сериализация.
- Фильтрация и сортировка платежей.
- Защита оплаченных объектов от удаления.

Запуск тестов:

```bash
poetry run python manage.py test
```

Результат: 74 теста успешно пройдены.

Основные сценарии API также проверены через Postman.

## Качество кода

Форматирование:

```bash
poetry run python -m isort users lms config
poetry run python -m black users lms config
```

Проверка линтером:

```bash
poetry run python -m flake8 users lms config
```

Проверка Django:

```bash
poetry run python manage.py check
poetry run python manage.py makemigrations --check --dry-run
```

## Автор

**Оксана Тишина (Oksana Tishina)**

- GitHub: [oxtishina-svg](https://github.com/oxtishina-svg)
- Репозиторий: [Module_7](https://github.com/oxtishina-svg/Module_7)

## Образовательный контекст

Проект разработан в учебных целях в рамках обучения Skypro.
