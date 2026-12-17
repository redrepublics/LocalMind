 <div align="center">
  <table>
    <tr>
      <td width="170" align="center" valign="middle">
        <img src="https://raw.githubusercontent.com/redrepublics/LocalMind/master/assets/images/localmind-logo.png" width="140" alt="LocalMind logo">
      </td>
      <td align="left" valign="middle">
        <h1>LocalMind</h1>
        <h3>Локальный ИИ. Твои правила. Твой компьютер.</h3>
        <p>Минималистичный интерфейс для работы с локальными языковыми моделями через Ollama.</p>
        <p><strong>Без облака. Без лишней сложности. Под твоим контролем.</strong></p>
      </td>
    </tr>
  </table>
</div>

<p align="center">
  <a href="https://github.com/redrepublics/LocalMind/releases/latest/download/LocalMind.exe">
    <img src="https://img.shields.io/badge/DOWNLOAD-Windows%20EXE-20B486?style=for-the-badge&logo=windows&logoColor=white" alt="Download LocalMind">
  </a>
  <a href="https://github.com/redrepublics/LocalMind">
    <img src="https://img.shields.io/badge/SOURCE-GitHub-24292F?style=for-the-badge&logo=github&logoColor=white" alt="Source code">
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/Ollama-000000?style=flat-square&logo=ollama&logoColor=white" alt="Ollama">
  <img src="https://img.shields.io/badge/Qwen3-8B-6E56CF?style=flat-square" alt="Qwen3">
  <img src="https://img.shields.io/badge/Windows-0078D4?style=flat-square&logo=windows&logoColor=white" alt="Windows">
</p>

---

## 📥 Скачать LocalMind

| Параметр | Описание |
|---|---|
| **Последняя версия** | 0.0.3 |
| **Платформа** | Windows 10 / 11 |
| **Формат** | `LocalMind.exe` |
| **ИИ-движок** | Ollama |
| **Рекомендуемая модель** | Qwen3 8B (`qwen3:8b`) |
| **Скачать** | [⬇️ LocalMind.exe — последняя версия](https://github.com/redrepublics/LocalMind/releases/latest/download/LocalMind.exe) |
| **Исходный код** | [GitHub — redrepublics/LocalMind](https://github.com/redrepublics/LocalMind) |

> **Важно:** Ollama и языковые модели устанавливаются отдельно. Они не входят в EXE-файл и не скачиваются автоматически.

## ✨ Возможности

| Возможность | Описание |
|---|---|
| 💬 Чат | Общение с локальными языковыми моделями |
| 🧠 Выбор модели | Выбор установленных моделей Ollama |
| 📎 Работа с файлами | Загрузка документов и извлечение текста |
| ⚡ Streaming | Постепенное отображение ответов |
| 🎛️ Настройки | System Prompt, Temperature и лимит токенов |
| 📝 Markdown | Форматирование ответов и экспорт в `.md` |
| 📦 Экспорт | Сохранение переписки в JSON |
| 🎨 Интерфейс | Минималистичный дизайн без лишних элементов |

## 🧩 Технологии и инструменты

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/Ollama-000000?style=for-the-badge&logo=ollama&logoColor=white" alt="Ollama">
</p>
<p align="center">
  <img src="https://img.shields.io/badge/Requests-2CA5E0?style=for-the-badge&logo=python&logoColor=white" alt="Requests">
  <img src="https://img.shields.io/badge/PyInstaller-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="PyInstaller">
  <img src="https://img.shields.io/badge/Markdown-000000?style=for-the-badge&logo=markdown&logoColor=white" alt="Markdown">
</p>

## 🧠 Языковые модели

LocalMind использует Ollama для запуска моделей непосредственно на компьютере.

**Рекомендуемая модель:**

<p align="center">
  <img src="https://img.shields.io/badge/Qwen3-8B-6E56CF?style=for-the-badge" alt="Qwen3 8B">
  <img src="https://img.shields.io/badge/LOCAL%20AI-PRIVATE-16A34A?style=for-the-badge" alt="Local AI">
  <img src="https://img.shields.io/badge/POWERED%20BY-Ollama-000000?style=for-the-badge&logo=ollama&logoColor=white" alt="Ollama">
</p>

- **Qwen3 8B (`qwen3:8b`)** — рекомендуемая модель для начала работы.
- Также доступны другие модели, установленные через Ollama.

---

## 🧩 Как это устроено

LocalMind выступает интерфейсом между пользователем и Ollama:

```text
┌─────────────────────────────┐
│           Браузер           │
│                             │
│       Чат на Streamlit      │
│       Настройки модели      │
│       Загрузка файлов       │
└──────────────┬──────────────┘
               │ HTTP
               ▼
┌─────────────────────────────┐
│          LocalMind          │
│            app.py           │
│                             │
│       История сессии        │
│       Извлечение текста     │
│       Подготовка промпта    │
│       Отображение ответов   │
└──────────────┬──────────────┘
               │ Ollama API
               ▼
┌─────────────────────────────┐
│           Ollama            │
│      localhost:11434        │
│                             │
│       Локальная LLM         │
│          qwen3:8b           │
└─────────────────────────────┘
```

Браузер взаимодействует с приложением Streamlit, а LocalMind отправляет запросы в локальный API Ollama. Модель генерирует ответ, который постепенно отображается в интерфейсе.

---

## 🚀 Быстрый старт — готовый EXE

### 1. Установи Ollama

Скачать программу можно с официального сайта:

[https://ollama.com/](https://ollama.com/)

### 2. Загрузи языковую модель

Открой терминал и выполни:

```bash
ollama pull qwen3:8b
```

Проверить установленные модели:

```bash
ollama list
```

### 3. Скачай LocalMind

[⬇️ Скачать LocalMind.exe](https://github.com/redrepublics/LocalMind/releases/latest/download/LocalMind.exe)

### 4. Запусти приложение

Дважды щёлкни по `LocalMind.exe`.

Приложение проверит доступность Ollama и модели, затем откроет интерфейс в браузере.

Если Ollama не установлена или модель отсутствует, LocalMind сообщит об этом и подскажет дальнейшие действия.

> LocalMind не устанавливает Ollama и не загружает модели автоматически.

## 🛠️ Запуск из исходного кода

Для разработки и самостоятельного запуска потребуется Python 3.10+ и установленная Ollama.

### 1. Клонирование репозитория

```bash
git clone https://github.com/redrepublics/LocalMind.git
cd LocalMind
```

### 2. Установка зависимостей

```bash
python -m pip install streamlit requests pypdf python-docx
```

### 3. Загрузка модели

```bash
ollama pull qwen3:8b
```

### 4. Запуск

```bash
streamlit run app.py
```

Открой локальный адрес, который появится в терминале.

---

## 📎 Поддерживаемые форматы файлов

LocalMind извлекает текст из документов и добавляет его в запрос к выбранной модели.

| Формат | Обработка |
|---|---|
| `.txt`, `.md`, `.log` | Чтение текста |
| `.pdf` | Извлечение текста через pypdf |
| `.docx` | Извлечение текста абзацев |
| `.csv`, `.json` | Чтение данных как текста |
| `.py`, `.js`, `.html`, `.css` | Чтение исходного кода |
| `.xml`, `.yaml`, `.yml`, `.sql` | Чтение текста |

**Ограничения:**
- Сканированные PDF требуют OCR.
- Таблицы и изображения внутри DOCX пока не извлекаются.
- Объём текста ограничен 40 000 символами.

## 🎛️ Настройки генерации

| Параметр | Назначение |
|---|---|
| System Prompt | Инструкции и роль ассистента |
| Temperature | Степень разнообразия ответов |
| Максимум токенов | Ограничение длины ответа |

Доступность и влияние настроек могут зависеть от выбранной модели.

## 📝 Markdown и экспорт

Ответы отображаются с форматированием Markdown.

Можно использовать LocalMind для создания:
- технической документации;
- инструкций и заметок;
- таблиц и сравнений;
- примеров кода;
- README-файлов.

Предусмотрен экспорт ответов в Markdown и переписки в JSON.

## 🔒 Локальная работа

LocalMind взаимодействует с Ollama через локальный API:

`http://localhost:11434`

- Запросы передаются локальной модели.
- Загруженные документы обрабатываются приложением.
- История чата хранится в состоянии сессии Streamlit.
- Постоянная база данных и авторизация пока не реализованы.

Приложение рассчитано на локальное использование. Если открываешь его для других устройств в сети, учитывай отсутствие встроенной авторизации.

## 🛠️ Структура проекта

```text
LocalMind/
│
├── app.py          # Основное приложение Streamlit
└── README.md       # Документация проекта
```

## 🗺️ Roadmap

Планы развития проекта:

- [ ] Постоянное хранение истории чатов в SQLite.
- [ ] Несколько независимых диалогов.
- [ ] Улучшенная обработка документов.
- [ ] OCR для сканированных файлов.
- [ ] Drag & Drop вложений.
- [ ] Копирование и повторная генерация ответов.
- [ ] Улучшенное отображение Markdown.
- [ ] Поддержка мультимодальных моделей.

## 🤝 Обратная связь

Нашёл ошибку или хочешь предложить улучшение?

Создай [Issue](https://github.com/redrepublics/LocalMind/issues) — предложения и конструктивная критика приветствуются.

---

<div align="center">
  <strong>✦ LocalMind</strong>
  <br>
  <em>Think local. Create freely.</em>
</div>