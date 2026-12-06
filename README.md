# Система планирования культурного досуга

Проект ПР1 → ПР2 → ПР3 → ПР5 → ПР6 → ПР7 → ПР9 → ПР10 → ПР11 → ПР13 → ПР14 → ПР15: подбор культурных
мероприятий и сохранение записей посетителей. Консольное приложение (ПР3)
дополнено веб-интерфейсом на Django (ПР5), страницы которого в ПР6 переведены
на шаблоны Django, в ПР7 получили базу SQLite и SQL-запросы, а в ПР9 слой
доступа к данным переведён на Django ORM: модели, связи, миграции и
ORM-запросы; в ПР10 настроены административная панель Django, статусы
записей, менеджеры запросов, адреса по slug и Django Debug Toolbar, а в
ПР11 добавлены формы Django: фильтрация, создание, редактирование и отмена
записей, добавление мероприятий с загрузкой постера. ПР13 переводит
страницы на CBV, ПР14 добавляет учётные записи и личный список записей,
а ПР15 развивает автоматизированное тестирование.
Исходные проверки возраста, категории, бюджета, даты и свободных
мест сохранены и по-прежнему работают в консольной версии.

## Назначение

Приложение помогает посетителю выбрать мероприятие по категории, дате,
стоимости билета и возрастному ограничению и записаться на него.

**Консольная версия** (`python main.py`): просмотр, поиск по названию,
фильтрация по категории и сортировка по цене; проверка пригодности
мероприятия для посетителя; добавление и отмена записи; история записей,
посетители и статистика; добавление посетителя и нового мероприятия.

**Веб-интерфейс**: каталог с поиском и фильтрами, карточки с числом
свободных мест, подбор мероприятий и общая статистика. В личном разделе
можно создавать, изменять и отменять свои записи, фильтровать их по
дате, мероприятию и статусу. Доступны регистрация, вход, выход, профиль,
смена и восстановление пароля.

## Используемые технологии

* Python 3.10+;
* Django 5.2 — веб-фреймворк, Django ORM — доступ к данным;
* Django Template Language — шаблоны страниц;
* HTML5, CSS3, JavaScript — разметка, собственные стили и скрипт;
* Bootstrap 5.3 — базовое оформление;
* SQLite — база данных (`db.sqlite3` для Django, `data/culture.sqlite` — исходная база ПР7);
* JSON — исходные данные и хранилище консольной версии;
* pytest, pytest-django — автоматизированные тесты; flake8 — проверка качества кода.

## Объектная модель консольной версии

| Класс | Данные | Основное поведение |
| --- | --- | --- |
| `Event` | `id`, `name`, `category`, `event_date`, `age_limit`, `ticket_price`, `capacity` | проверка возраста, цены и вместимости, `__str__` |
| `User` | `id`, `name`, `age`, `preferred_category`, `budget` | проверка интереса, `from_data`, `__str__` |
| `Plan` | `id`, ссылки на `Event` и `User`, `is_cancelled` | `cancel`, сериализация, `__str__` |

Классы пакета `models/` используются только консольной версией; веб-часть
работает с моделями Django (раздел «Модели Django ORM»).

## Веб-интерфейс

Django-проект называется `leisure`, веб-часть разделена на приложения по
сущностям предметной области:

| Приложение | Назначение | Модель |
| --- | --- | --- |
| `homepage` | главная страница, страница ошибки 404, общие статические файлы | — |
| `catalog` | каталог мероприятий | `Event` |
| `visitors` | посетители (ПР9) | `User` |
| `planner` | записи посетителей на мероприятия | `Plan` |
| `accounts` | аутентификация и профиль | `User` |

Приложения названы `catalog` и `planner`, а не `events` и `plans`: пакеты с
такими именами скрыли бы модули `events.py` и `plans.py` консольной версии.
`visitors.User` хранит возраст и параметры подбора. `accounts.User`
хранит учётные данные, имя для отображения и связь с посетителем.

### Страницы и маршруты

| URL | Имя маршрута | Представление | Данные |
| --- | --- | --- | --- |
| `/` | `homepage:index` | `homepage.views.HomeView` | — |
| `/events/` (`?q=&category=&sort=`) | `catalog:list` | `catalog.views.event_list` | ORM |
| `/events/search/` | `catalog:search` | `catalog.views.event_search` | ORM |
| `/events/recommend/` | `catalog:recommend` | `catalog.views.event_recommend` | ORM |
| `/events/<int:event_id>/` | `catalog:detail_by_id` | `catalog.views.event_redirect` | 301 на адрес по slug |
| `/events/<slug:slug>/` | `catalog:detail` | `catalog.views.EventDetailView` | ORM |
| `/admin/` | — | Django Admin | ORM |
| `/plans/` (`?date=&event=&status=&sort=&page=`) | `planner:list` | `planner.views.PlanListView` | ORM |
| `/plans/statistics/` | `planner:statistics` | `planner.views.statistics` | ORM |
| `/plans/create/` (`?event=`) | `planner:create` | `planner.views.PlanCreateView` | GET – форма, POST – сохранение |
| `/plans/<int:plan_id>/edit/` | `planner:update` | `planner.views.PlanUpdateView` | GET/POST, только активные записи |
| `/plans/<int:plan_id>/cancel/` | `planner:cancel` | `planner.views.plan_cancel` | только POST (`@require_POST`) |
| `/events/create/` | `catalog:create` | `catalog.views.event_create` | GET/POST, загрузка постера |
| `/events/<slug:slug>/edit/` | `catalog:update` | `catalog.views.event_update` | GET/POST, замена постера |
| `/plans/<int:plan_id>/` | `planner:detail` | `planner.views.PlanDetailView` | ORM |

Страницы аккаунта: /accounts/register/, /accounts/login/, /accounts/profile/,
/accounts/password/change/ и /accounts/password/reset/. Выход выполняется
формой POST /accounts/logout/. Личные записи доступны после входа.

Пространства имён задаются переменной `app_name` в `urls.py` приложений.
Карточки мероприятия и записи получают объект через `get_object_or_404()`:
при отсутствии объекта возвращается ответ 404. Любой неизвестный адрес
обрабатывает `handler404` (`homepage.views.page_not_found`, шаблон
`homepage/404.html`); собственная страница видна при `DEBUG = False`.

### Шаблоны Django

* `templates/base.html` — базовый шаблон: кодировка, Bootstrap, собственный
  CSS, логотип, навигация, подвал, JavaScript; блоки `title` и `content`;
* `templates/includes/navigation.html` — навигация со ссылками `{% url %}`;
* `templates/includes/pagination.html` — навигация по страницам: `page_obj`,
  `has_previous`, `has_next`, ссылки `{% querystring page=... %}`
  сохраняют параметры фильтрации и сортировки;
* `catalog/includes/event_card.html` — карточка мероприятия;
  `planner/includes/plan_status.html` — статус записи;
* фильтры шаблонов: `length`, `default`, `date`, `floatformat`, `linebreaksbr`.

### Статические файлы

Каталог `homepage/static/homepage/`: `css/style.css`, `js/main.js` и
`img/logo.png`. Подключаются тегами `{% load static %}` и `{% static %}`.

## Модели Django ORM (ПР9)

| Модель | Приложение | Поля | Связи |
| --- | --- | --- | --- |
| `Event` — мероприятие | `catalog` | `name`, `slug`, `category`, `event_date` (DateField), `age_limit`, `is_family` (GeneratedField), `ticket_price` (DecimalField, ≥ 0), `capacity` | обратная связь `event.plans` |
| `User` — посетитель | `visitors` | `name`, `age`, `preferred_category`, `budget` | обратная связь `user.plans` |
| `Plan` — запись | `planner` | `event`, `user`, `status` (TextChoices), `comment`, `created_at` | `ForeignKey` на `Event` и `User` |

* первичные ключи `id` (BigAutoField) создаёт Django;
* `Plan.event` и `Plan.user` — `ForeignKey(on_delete=models.PROTECT,
  related_name="plans")`: мероприятие или посетителя с записями удалить
  нельзя, история записей сохраняется; столбцы `event_id` и `user_id`
  создаются автоматически;
* `Meta`: сортировка по умолчанию, `verbose_name`, ограничение
  `CheckConstraint` на неотрицательную цену билета;
* методы моделей: `Event.is_age_allowed()`, `Event.is_budget_enough()`,
  `User.is_interested_in()`, `Plan.cancel()`, `Plan.complete()`,
  `Event.get_absolute_url()`; категории при сохранении приводятся к
  строчным буквам.

### Статусы, менеджеры, slug и вычисляемое поле (ПР10)

* `Plan.Status` (TextChoices): `ACTIVE` — «Активна», `CANCELLED` —
  «Отменена», `COMPLETED` — «Посещена». Место на мероприятии занимает
  только активная запись; отмена и посещение не удаляют запись из истории.
  Переход с `is_cancelled`: миграции `planner/0002_plan_status` (новое поле),
  `0003_migrate_plan_statuses` (RunPython: `True → cancelled`,
  `False → active`, есть обратная функция) и `0004_remove_plan_is_cancelled`.
* `PlanQuerySet` / `PlanManager`: `Plan.objects.active()`, `cancelled()`,
  `completed()`, `for_date(date)`, `with_details()`
  (`select_related("event", "user")`); методы работают и через обратную
  связь: `event.plans.active()`.
* `EventQuerySet` / `EventManager`: `Event.objects.with_seats()` (активные
  записи и свободные места через `annotate()`), `upcoming(today)`.
* `Event.slug` — транслитерация названия библиотекой Unidecode и
  `slugify()`, уникальность (`-2`, `-3`); миграции `catalog/0002` (поле),
  `0003_fill_event_slugs` (заполнение существующих записей),
  `0004_event_slug_unique`. Карточка открывается по `/events/<slug>/`,
  ссылки строятся через `get_absolute_url()` (`reverse("catalog:detail")`).
* `Event.is_family` — `GeneratedField` (`Case/When`, `db_persist=True`):
  база данных сама вычисляет признак «возрастное ограничение не выше 6+».
* `Event.capacity` получил `help_text` (подсказка в формах и админке).
* Контекстный процессор `catalog.context_processors.leisure_context`
  передаёт во все шаблоны `site_name`, `events_count` и `plan_status`
  (константы `Plan.Status` для сравнения в шаблонах).

## Формы Django (ПР11)

| Форма | Файл | Тип | Назначение |
| --- | --- | --- | --- |
| `PlanFilterForm` | `planner/forms.py` | `forms.Form` | GET-фильтры списка записей: `date` (DateField), `event` (ModelChoiceField), `status`, `sort` (ChoiceField) |
| `PlanForm` | `planner/forms.py` | `forms.ModelForm` | создание и изменение записи: поля `event`, `user`, `comment`; `labels`, `help_texts`, `widgets` (Textarea), `error_messages` |
| `EventSearchForm` | `catalog/forms.py` | `forms.Form` | поиск по датам и цене: `clean_max_price()`, `clean()` проверяет период |
| `EventForm` | `catalog/forms.py` | `forms.ModelForm` | мероприятие и постер (`ImageField`), `clean_event_date()`, валидатор категории |

* `homepage/forms.py` — миксин `BootstrapFormMixin`: классы `form-control`,
  `form-select` и подсветка ошибок `is-invalid`;
* `templates/includes/form_fields.html` — общий вывод формы:
  `form.non_field_errors`, `field.label_tag`, `field.help_text`, `field.errors`.

Валидация записи (`PlanForm`):

* встроенная — обязательность, существование выбранных объектов,
  длина комментария (до 500 символов);
* валидатор-функция `planner/validators.py::validate_no_links` — без ссылок
  в комментарии;
* `clean_event()` — нельзя записаться на прошедшее мероприятие;
* `clean()` — повторная активная запись запрещена, свободные места и правила
  ПР1 (возраст, любимая категория, бюджет) проверяются функцией
  `events.get_recommendation()` с прежними текстами причин; места считаются
  по `Plan.objects.active()` — отменённая запись место не занимает; при
  редактировании текущая запись исключается `exclude(pk=self.instance.pk)`.

GET открывает форму, POST передаёт поля в OwnedPlanForm. Форма личного
раздела скрывает выбор посетителя и получает его из аккаунта или записи.
При ошибке возвращается заполненная форма. После сохранения открывается
карточка. Отмена через POST с CSRF-токеном сохраняет запись со статусом
cancelled. Для вошедшего владельца GET на адрес отмены возвращает 405.

Загрузка постера: поле `Event.poster` (`ImageField(upload_to="events/")`,
нужна библиотека Pillow), `MEDIA_URL = "/media/"`, `MEDIA_ROOT = BASE_DIR /
"media"`, раздача файлов в режиме разработки — `static()` в `leisure/urls.py`,
форма с `enctype="multipart/form-data"`, в представлении
`EventForm(request.POST, request.FILES)`; изображение выводится через
`{{ event.poster.url }}`. Постер можно загрузить и заменить также в
административной панели. Каталог `media/` в репозиторий не входит.

## Классовые представления (ПР13)

- Главная — TemplateView. Список записей — ListView, карточки записи
  и мероприятия — DetailView, создание и редактирование записи —
  CreateView и UpdateView с существующей PlanForm.
- DataMixin формирует заголовки и настраивает пагинацию. Список показывает
  до пяти записей на страницу, сохраняет фильтры в ссылках через
  {% querystring %} и отдельно показывает число активных записей в выборке.
  Нецифровой номер открывает первую страницу, номер вне диапазона — последнюю.
- Отмена остаётся POST-операцией с CSRF-защитой и сохраняет запись в истории.
  На этапе ПР13 посетитель выбирается в форме, как в ПР11.

## Пользователи и доступ (ПР14)

- Пользовательская модель accounts.User наследует AbstractUser и подключена
  через AUTH_USER_MODEL. Админка использует CustomUserAdmin и показывает
  связанные записи владельца. Старые посетители получили связанные аккаунты
  с непригодными для входа паролями. Администратор может настроить такой
  аккаунт, сохранив связь с историей записей.
- Регистрация создаёт аккаунт и профиль посетителя одной транзакцией.
  Профиль позволяет менять отображаемое имя и почту. Для входа, выхода,
  смены и сброса пароля используются представления Django Auth.
- Письма сброса сохраняются в локальный каталог sent_emails.
  DJANGO_SECRET_KEY задаёт секрет из окружения. При локальном запуске
  без этой переменной ключ генерируется в .django-secret-key.
- Сервер назначает владельца по request.user. Доступ из веб-интерфейса
  к карточке, редактированию и отмене проверяется по владельцу.
  Чужой и отсутствующий ID дают одинаковый 404. Каталог и агрегированная
  статистика доступны до входа.
- Группа «Менеджеры записей» получает planner.view_plan, planner.change_plan
  и planner.cancel_plan. Для управления через админку участнику группы
  дополнительно нужен статус персонала. Обычные маршруты /plans/ остаются
  личными. Разрешение planner.cancel_plan открывает отмену в админке.

## Административная панель (ПР10)

Адрес `/admin/`. Учётная запись администратора создаётся командой
`python manage.py createsuperuser` (в репозиторий не входит).

| Модель | Настройки `ModelAdmin` |
| --- | --- |
| `Event` | постер и его предпросмотр (ПР11), `list_display` (в т. ч. вычисляемый столбец «Активных записей» через `annotate()` в `get_queryset()`), `list_editable` (цена, вместимость), `list_filter`, `search_fields`, `date_hierarchy`, `readonly_fields` (slug, is_family), `fieldsets`, inline записей |
| `User` | столбцы, фильтр по категории, поиск, число записей, inline записей |
| `Plan` | `list_display`, `list_editable` (статус), `list_filter` (статус, категория мероприятия), поиск по `event__name` и `user__name`, `list_select_related`, `autocomplete_fields`, `date_hierarchy`, действия «Отменить», «Вернуть в активные», «Отметить как посещённые» |

Названия приложений задаются `verbose_name` в `apps.py`, моделей и полей —
`verbose_name` в моделях, заголовки панели — `admin.site.site_header`.
Административная панель не заменяет правила предметной области: проверка
свободных мест выполняется формой `PlanForm` в пользовательской части.

## Django Debug Toolbar (ПР10)

Подключается в `settings.py` только при `DEBUG = True` и установленном
пакете (`INSTALLED_APPS`, `DebugToolbarMiddleware`, `INTERNAL_IPS`), маршруты —
`debug_toolbar_urls()` в `leisure/urls.py`. Результаты анализа вкладки SQL:

| Страница | Запросов | Комментарий |
| --- | --- | --- |
| `/plans/` (с фильтрами и страницей) | 5 | `COUNT(*)` для пагинатора, страница записей одним `JOIN` (`annotate(F())` + `values()`), справочники мероприятий и посетителей, число мероприятий (контекстный процессор) |
| `/plans/<id>/` | 2 | запись с мероприятием и посетителем одним запросом (`select_related`) |
| `/events/<slug>/` | 3 | мероприятие с `COUNT` записей, записи с посетителями, контекстный процессор |
| `/plans/statistics/` | 7 | по одному запросу на каждый блок статистики |

Повторных запросов к связанным объектам (N+1) нет, поэтому
`prefetch_related()` не требуется.

### Миграции

Файлы миграций (`catalog/migrations/0001…0004`, `visitors/migrations/0001`,
`planner/migrations/0001…0004`) хранятся в репозитории. Порядок работы:

```powershell
python manage.py makemigrations        # создать миграции по изменениям моделей
python manage.py showmigrations        # состояние миграций ([X] — применена)
python manage.py sqlmigrate planner 0001   # SQL миграции
python manage.py migrate               # применить к db.sqlite3
```

### Перенос данных из базы ПР7

Выбран вариант «таблицы, управляемые Django, и перенос данных»: исходная
база `data/culture.sqlite` не изменяется и служит источником, Django работает
с `db.sqlite3`.

```powershell
python -m db.inspect_source_db      # таблицы, столбцы, число записей, проверка ссылок
python manage.py migrate
python -m db.import_sqlite_to_orm   # перенос с сохранением id и связей
```

Скрипт `db/import_sqlite_to_orm.py` переносит сначала мероприятия и
посетителей, затем записи (`update_or_create(pk=...)` в
`transaction.atomic()`), преобразует даты в `date`, цены в `Decimal`,
`is_cancelled` в статус `cancelled`/`active`. Повторный запуск не создаёт дублей. Ожидаемый
результат: 5 мероприятий, 7 посетителей, 6 записей.

### ORM-запросы проекта

| Направление | Где используется | ORM-выражение |
| --- | --- | --- |
| получение набора | все списки | `Event.objects.all()`, `User.objects.order_by("name")` |
| отдельный объект | карточки | `get_object_or_404(Plan.objects.select_related("event", "user"), pk=...)` |
| фильтрация по одному условию | `/events/?category=` | `filter(category__iexact=category)` |
| несколько условий | `/events/search/`, `/events/recommend/` | `filter(event_date__range=..., ticket_price__lte=...)` |
| поле связанной модели | `/plans/?date=` | `filter(event__event_date=selected_date)` |
| исключение | `/events/recommend/` | `exclude(pk__in=booked)` |
| поиск по строке и нескольким полям | `/events/?q=` | `filter(Q(name__icontains=q) \| Q(category__icontains=q))` |
| сортировка | `/events/?sort=`, `/plans/?sort=` | `order_by(*EVENT_SORT_FIELDS[sort])`, `order_by("event__name", "id")` |
| связанные данные | `/plans/` | `annotate(event_name=F("event__name"), user_name=F("user__name")).values(...)` |
| сокращённый набор полей | `/events/recommend/`, `/events/` | `values_list("event_id", flat=True)`, `values_list("category", flat=True).distinct()` |
| агрегирование | статистика | `aggregate(Count("id"), Sum(...), Avg(...), Min(...), Max(...))` |
| аннотирование и группировка | статистика, списки | `annotate(active_plans=Count("plans", filter=Q(...)))`, `values("category").annotate(...)` |
| условие на агрегат (HAVING) | статистика | `annotate(...).filter(active_plans__gte=2)` |
| постраничный вывод | `/plans/` | `Paginator(plans, 5).get_page(request.GET.get("page"))` |

Пользовательские параметры проверяются: сортировка выбирается только из
словарей `EVENT_SORT_FIELDS` и `PLAN_SORT_FIELDS`, идентификаторы — через
`isdigit()`, даты — `date.fromisoformat()` с сообщением об ошибке, номер
страницы — `get_page()` (некорректное значение даёт первую страницу).
Отменённые записи не учитываются в свободных местах, подборе и статистике;
статистика строится от `Event` и `User`, поэтому объекты без записей
остаются в результате со значением 0.

Поиск без учёта регистра по кириллице: встроенные `LIKE`/`lower()` SQLite
работают только с латиницей, поэтому `catalog/sqlite_functions.py` при
открытии соединения подключает Unicode-версии этих функций
(`icontains`, `iexact` находят «Гамлет» по запросу «гамлет»).

### Слой SQL ПР7

Файлы `sql/schema.sql`, `sql/queries.sql`, `db/database.py`,
`db/import_json.py` и `data/culture.sqlite` сохранены как предыдущая
реализация и источник данных переноса; представления их больше не
используют. Обновить исходную базу из JSON можно командой
`python -m db.import_json`.

## Файлы и данные

```text
TRPF_Project/
├── manage.py            # управление Django-проектом
├── leisure/             # настройки проекта (settings.py, urls.py, wsgi.py, asgi.py)
├── templates/           # base.html, includes/navigation.html, includes/pagination.html
├── homepage/            # приложение: главная, 404, статические файлы, forms.py (миксин Bootstrap)
├── catalog/             # модель Event, admin.py, context_processors.py, представления, шаблоны
│   └── migrations/
├── visitors/            # приложение: модель User (посетитель)
│   └── migrations/
├── planner/             # модель Plan, forms.py, validators.py, список, карточка, формы, статистика
│   └── migrations/
├── db/                  # import_sqlite_to_orm.py, inspect_source_db.py (ПР9); database.py, import_json.py (ПР7)
├── sql/                 # schema.sql, queries.sql (ПР7)
├── main.py              # консольное меню (ПР3)
├── models/              # классы Event, User и Plan консольной версии
├── events.py            # поиск, фильтрация, сортировка и проверки ПР1
├── plans.py             # доступность, создание, отмена и статистика
├── storage.py           # загрузка и сохранение объектов в JSON
├── utils.py             # безопасный ввод
├── data/                # events.json, users.json, plans.json, culture.sqlite (ПР7)
├── tests/               # проверки pytest (консоль, SQL-слой, модели, веб)
├── media/               # загруженные постеры (создаётся автоматически, не в репозитории)
└── requirements.txt     # Django, Pillow, Unidecode, django-debug-toolbar, pytest, pytest-django, flake8
```

В репозитории лежат демонстрационные данные: пять мероприятий, семь
посетителей и шесть записей (одна из них отменена). База Django `db.sqlite3`
в репозиторий не входит: после клонирования она создаётся миграциями и
заполняется скриптом переноса.

## Запуск и проверка

В каталоге `TRPF_Project` (PowerShell):

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python -m db.import_sqlite_to_orm
python manage.py createsuperuser   # для входа в /admin/
python manage.py check
python manage.py runserver
```

При переходе с существующей SQLite-базы ПР13 остановите сервер, сохраните
копию файла db.sqlite3 и выполните python manage.py upgrade_legacy_auth.
Команда подключит новую модель к прежней таблице auth_user и применит
остальные миграции. Для пустой базы подходит обычный migrate.

После запуска откройте `http://127.0.0.1:8000/`. Консольная версия запускается
командой `python main.py`. Проверка кода:

```powershell
python manage.py makemigrations --check
python manage.py showmigrations
pytest -v
flake8 . --extend-exclude=venv
```

## Автоматизированное тестирование (ПР15)

Конфигурация pytest.ini загружает настройки Django leisure.settings,
подробный вывод и обнаружение test_*.py в tests, accounts/tests,
catalog/tests и planner/tests. Режим importlib позволяет использовать
одноимённые тестовые модули в разных приложениях. Корневой conftest.py
содержит фабрики пользователей, мероприятий и записей, а также
авторизованный клиент с отдельными данными для каждого теста.

Проверки приложений покрывают ORM-связи, статусы и фильтрацию по дате,
маршруты, контекст списка и карточки, статистику, формы регистрации
и записи, вход, выход, редактирование профиля и разграничение
доступа. Для комментария проверена серверная граница 500/501 символ.

Из корня проекта можно выбрать нужный объём проверки:

    python -m pytest --collect-only
    python -m pytest planner/tests
    python -m pytest planner/tests/test_views.py -k ownership
    python -m pytest planner/tests/test_urls.py -x --tb=short
    python -m pytest -v
    python manage.py makemigrations --check --dry-run

Прикладные тесты используют отдельную SQLite-базу pytest-django.
Исторические тесты tests продолжают проверять импорт и сквозные
сценарии предыдущих работ.

## Текущее состояние

На ПР9 веб-интерфейс переведён на Django ORM:

* описаны модели `Event`, `User`, `Plan` и связи «многие к одному»;
* созданы и применены миграции, данные перенесены из базы ПР7 без потери
  идентификаторов и связей;
* представления получают данные через ORM (не менее 15 различных
  ORM-выражений: фильтрация, `exclude()`, поиск `icontains`, `Q`, сортировка,
  `select_related()`, `values()`, `aggregate()`, `annotate()`, `Paginator`);
* список записей поддерживает фильтрацию, сортировку и пагинацию с
  сохранением параметров;
* консольная версия по-прежнему работает с JSON.

На ПР10:

* настроена административная панель для `Event`, `User`, `Plan`
  (столбцы, поиск, фильтры, сортировка, inline, действия, автодополнение);
* `is_cancelled` заменён статусом `Plan.Status` с переносом данных миграцией;
* созданы менеджеры `PlanQuerySet` и `EventQuerySet`, представления
  используют `Plan.objects.active()`, `for_date()`, `with_details()`;
* добавлены `GeneratedField`, адреса по slug и `get_absolute_url()`,
  контекстный процессор, Django Debug Toolbar.

На ПР11:

* созданы формы `PlanFilterForm`, `PlanForm`, `EventSearchForm`, `EventForm`;
* реализованы создание, редактирование и отмена записи с проверкой даты,
  свободных мест, дублей и правил ПР1; CSRF-защита всех POST-форм;
* добавлены создание и изменение мероприятия с загрузкой постера;
* фильтрация, сортировка и пагинация списка записей сохранены и работают
  через форму.

## Автор

Пшеничнов Александр Андреевич, группа ЭФБО-11-24.
