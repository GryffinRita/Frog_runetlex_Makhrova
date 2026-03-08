\# 🐸 Frog Runetlex — Конвертер и суммаризатор DOCX (Махрова, практика недели 1)



Веб-приложение для пакетной обработки документов `.docx`: конвертации в текст и автоматической суммаризации с помощью Google Gemini AI.



---



\## Возможности



\- \*\*Конвертация в текст\*\* — извлекает текст из одного или нескольких `.docx` файлов и возвращает архив `.zip` с `.txt` файлами

\- \*\*Суммаризация\*\* — отправляет содержимое документов в Google Gemini и возвращает краткое изложение каждого файла в виде таблицы `.csv`

\- До \*\*20 файлов\*\* за один запрос

\- Обработка файлов \*\*параллельно\*\* для экономии времени

\- Корректная поддержка кириллицы (UTF-8 BOM для Excel и Блокнота)



---



\## Требования



\- Python 3.10+

\- API-ключ \[Google AI Studio](https://aistudio.google.com/app/apikey) (бесплатно)



---



\## Установка



1\. Клонируйте репозиторий:



```bash

git clone https://github.com/GryffinRita/Frog\_runetlex\_Makhrova.git

cd Frog\_runetlex\_Makhrova

```



2\. Создайте и активируйте виртуальное окружение:



```bash

python -m venv .venv



\# Windows:

.venv\\Scripts\\activate



\# macOS / Linux:

source .venv/bin/activate

```



3\. Установите зависимости:



```bash

pip install -r requirements.txt

```



4\. Создайте файл `.env` в корне проекта и добавьте в него ваш API-ключ:



```

GEMINI\_API\_KEY=ваш\_ключ\_здесь

```



> Ключ можно получить бесплатно на \[aistudio.google.com](https://aistudio.google.com/app/apikey)



---



\## Запуск



```bash

uvicorn main:app --reload

```



Или через скрипт:



```bash

./start.sh

```



После запуска откройте браузер и перейдите по адресу: \[http://127.0.0.1:8000](http://127.0.0.1:8000)



---



\## Использование



1\. Вставьте Google API Key в поле на странице (или он будет подхвачен автоматически из `.env`)

2\. Выберите один или несколько `.docx` файлов

3\. Нажмите:

&nbsp;  - \*\*«В текст (ZIP)»\*\* — чтобы получить архив с `.txt` файлами

&nbsp;  - \*\*«Суммаризировать (CSV)»\*\* — чтобы получить таблицу с кратким изложением каждого документа



---



\## Структура проекта



```

Frog\_runetlex\_Makhrova/

├── main.py           # Бэкенд на FastAPI

├── static/

│   └── index.html    # Фронтенд

├── requirements.txt  # Зависимости

├── start.sh          # Скрипт быстрого запуска

├── .env              # API-ключ (не хранится в репозитории)

└── .gitignore

```



---



\## Стек технологий



\- \[FastAPI](https://fastapi.tiangolo.com/) — бэкенд

\- \[python-docx](https://python-docx.readthedocs.io/) — чтение `.docx`

\- \[httpx](https://www.python-httpx.org/) — асинхронные запросы к API

\- \[Google Gemini API](https://ai.google.dev/) — суммаризация текста

