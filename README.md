&#x20;\<div align="center">   \<table>     \<tr>       \<td width="150" align="center" valign="middle">         \<img src="assets/images/localmind-logo.png" width="130" alt="LocalMind logo">       \</td>       \<td align="left" valign="middle">         \<h1>LocalMind\</h1>         \<h3>Локальный ИИ. Твои правила. Твой компьютер.\</h3>         \<p>Минималистичный интерфейс для общения с локальными языковыми моделями через Ollama.\</p>         \<p>\<strong>Без облака. Без лишней сложности. Под твоим контролем.\</strong>\</p>       \</td>     \</tr>   \</table> \</div>

\<p align="center">   \<a href="[https://github.com/redrepublics/LocalMind/releases/latest/download/LocalMind.exe](https://github.com/redrepublics/LocalMind/releases/latest/download/LocalMind.exe)">     \<img src="[https://img.shields.io/badge/⬇\_Скачать-Windows%20EXE-20B486?style=for-the-badge](https://img.shields.io/badge/⬇_Скачать-Windows%20EXE-20B486?style=for-the-badge)" alt="Download LocalMind">   \</a>   \<a href="[https://github.com/redrepublics/LocalMind](https://github.com/redrepublics/LocalMind)">     \<img src="[https://img.shields.io/badge/Исходный_код-GitHub-24292F?style=for-the-badge&logo=github](https://img.shields.io/badge/Исходный_код-GitHub-24292F?style=for-the-badge\&logo=github)" alt="Source code">   \</a> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white](https://img.shields.io/badge/Python-3776AB?style=flat-square\&logo=python\&logoColor=white)" alt="Python">   \<img src="[https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square\&logo=streamlit\&logoColor=white)" alt="Streamlit">   \<img src="[https://img.shields.io/badge/Ollama-000000?style=flat-square&logo=ollama&logoColor=white](https://img.shields.io/badge/Ollama-000000?style=flat-square\&logo=ollama\&logoColor=white)" alt="Ollama">   \<img src="[https://img.shields.io/badge/Qwen3-8B-6E56CF?style=flat-square](https://img.shields.io/badge/Qwen3-8B-6E56CF?style=flat-square)" alt="Qwen3">   \<img src="[https://img.shields.io/badge/Platform-Windows-0078D4?style=flat-square&logo=windows&logoColor=white](https://img.shields.io/badge/Platform-Windows-0078D4?style=flat-square\&logo=windows\&logoColor=white)" alt="Windows"> \</p>

---

## ✦ О проекте

**LocalMind** — лёгкий локальный AI-чат, который превращает Ollama в удобное рабочее пространство.

Выбирай модель, общайся с ней, загружай документы и настраивай параметры генерации — всё через простой веб-интерфейс на своём компьютере.

## ✨ Возможности

| Функция       | Описание                                   |
| ------------- | ------------------------------------------ |
| 💬 Чат        | Общение с локальной языковой моделью       |
| 🧠 Модели     | Выбор установленных моделей Ollama         |
| 📎 Документы  | Загрузка и извлечение текста из файлов     |
| ⚡ Streaming   | Постепенное отображение ответов            |
| 🎛️ Настройки | System Prompt, Temperature и лимит токенов |
| 📝 Markdown   | Форматирование ответов и экспорт в `.md`   |
| 📦 Экспорт    | Сохранение переписки в JSON                |
| 🎨 Интерфейс  | Чистый и минималистичный дизайн            |

## 🖥️ Быстрый запуск — Windows

1. Установи [Ollama](https://ollama.com/).

2. Загрузи модель:

   ```bash
   ollama pull qwen3:8b
   ```

3. Скачай [**LocalMind.exe**](https://github.com/redrepublics/LocalMind/releases/latest/download/LocalMind.exe).

4. Запусти приложение двойным щелчком.

LocalMind проверит доступность Ollama и модели, затем откроет интерфейс в браузере.

> Ollama и языковая модель устанавливаются отдельно. LocalMind не скачивает и не устанавливает их автоматически.

## 🧩 Технологии

- **Python** — основа приложения.
- **Streamlit** — веб-интерфейс.
- **Ollama API** — взаимодействие с локальными моделями.
- **Requests** — HTTP-запросы.
- **pypdf / python-docx** — извлечение текста из документов.

## 🛠️ Запуск из исходного кода

Требуется Python 3.10+ и установленная Ollama.

```bash
git clone https://github.com/redrepublics/LocalMind.git
cd LocalMind
```

Установи зависимости:

```bash
python -m pip install streamlit requests pypdf python-docx
```

Запусти приложение:

```bash
streamlit run app.py
```

Открой адрес, который появится в терминале.

## 📎 Поддерживаемые файлы

| Форматы                                      | Обработка                     |
| -------------------------------------------- | ----------------------------- |
| TXT, MD, LOG                                 | Обычный текст                 |
| PDF                                          | Извлечение текста через pypdf |
| DOCX                                         | Извлечение текста абзацев     |
| CSV, JSON, PY, JS, HTML, CSS, XML, YAML, SQL | Чтение как текст              |

**Ограничения:** сканированные PDF требуют OCR. Таблицы и изображения внутри DOCX пока не извлекаются. Объём извлекаемого текста ограничен 40 000 символами.

## 🔒 Локальная работа

LocalMind взаимодействует с Ollama через локальный API `http://localhost:11434`.

- Запросы отправляются локальной модели.
- Загруженные документы обрабатываются приложением.
- История чата хранится в состоянии сессии Streamlit.
- Постоянная база данных и пользовательская авторизация пока не предусмотрены.

## 🗺️ Roadmap

- [ ] Сохранение истории чатов.
- [ ] Несколько независимых диалогов.
- [ ] Улучшенная обработка документов.
- [ ] OCR для сканированных файлов.
- [ ] Drag & Drop вложений.
- [ ] Копирование и повторная генерация ответов.
- [ ] Поддержка мультимодальных моделей.

## 🤝 Участие в проекте

Нашёл ошибку или есть идея? Создай [Issue](https://github.com/redrepublics/LocalMind/issues) — предложения и обратная связь приветствуются.

---

\<div align="center">

**LocalMind**

*Think local. Create freely.*

\</div>
