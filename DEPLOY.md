# Развёртывание журнала посещаемости

Инструкция для первого запуска на macOS или Linux. Django обслуживает HTML и REST API в контейнере web. База PostgreSQL работает в db. Отдельная сборка интерфейса не нужна.

1. Установите Git и Docker Desktop с Compose, запустите Docker. Проверьте доступность движка командами `docker info` и `docker compose version`. Освободите порт 8000.
2. Получите версию четвёртого этапа.

   ```sh
   git clone -b feature/stage-4-deployment https://github.com/s1ntacs/attendance-system.git
   cd attendance-system
   ```

3. Создайте локальный файл конфигурации командой `cp -n .env.example .env`. В новом файле замените DJANGO_SECRET_KEY и POSTGRES_PASSWORD двумя разными случайными строками, например результатами двух вызовов `openssl rand -hex 32`. Не публикуйте файл. Сохраните параметры существующей базы при повторном запуске.
4. Соберите образ и дождитесь готовности обоих сервисов. При старте web автоматически применяет миграции, собирает статику и запускает Gunicorn.

   ```sh
   docker compose config --quiet
   docker compose up -d --build --wait
   docker compose ps
   ```

5. Для локальной демонстрации создайте тестовые записи. Замените пример пароля своим значением от 12 символов. Повторный запуск сохраняет пароли существующих пользователей.

   ```sh
   docker compose exec -e DEMO_PASSWORD='DemoAttendance!2026' web python manage.py seed_demo
   ```

6. Откройте http://localhost:8000/health/ и проверьте значения `ok` и `connected`. На http://localhost:8000/ войдите как teacher, выберите период с занятиями, выгрузите CSV и измените отметку. Под admin проверьте историю изменений, под student — доступ только к своим отметкам. Второй учебный аккаунт студента — student2.
7. Выполните проверки. После перезапуска проверьте сохранность изменения в журнале.

   ```sh
   docker compose exec web python manage.py check
   docker compose exec web python manage.py makemigrations --check --dry-run
   docker compose exec web python manage.py test
   docker compose restart web
   docker compose ps
   ```

При ошибке запуска изучите `docker compose logs --tail=80 web db`. Если порт 8000 занят, измените порт хоста в compose.yaml и адрес в браузере. Для остановки используйте `docker compose down`. Флаг -v удаляет том с данными, для обычной остановки его применять нельзя.
