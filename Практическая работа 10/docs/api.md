# API событий

Адрес сервера — `http://127.0.0.1:3008`. Тела запросов и ответов записываются в JSON.

| Метод | Путь | Результат |
|---|---|---|
| GET | /events | 200, список в поле items |
| GET | /events/{id} | 200, запись или 404 |
| POST | /events | 201, созданная запись или 400 |
| PATCH | /events/{id} | 200, изменённая запись, 400 или 404 |

Для POST нужны title, subject, type и dueAt. Тип может быть assignment, test или exam.
Срок передаётся в формате ISO 8601. Сервер назначает id и статус open.
PATCH принимает dueAt и/или status. Допустимые статусы — open и done.

Функция validate_event проверяет поля события и срок. Обработчик PATCH проверяет статус.
Функции load_events и save_events читают и записывают data/events.json.
