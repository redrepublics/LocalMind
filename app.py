import streamlit as st
import requests
import json
from io import BytesIO

# =========================
# CONFIG
# =========================

OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen3:8b"

st.set_page_config(
    page_title="LocalMind",
    page_icon="✦",
    layout="centered"
)

# =========================
# SESSION STATE
# =========================

defaults = {
    "messages": [],
    "temperature": 0.7,
    "max_tokens": 2048,
    "system_prompt": (
        "Ты полезный AI-ассистент. "
        "Отвечай на русском языке, понятно и по существу."
    )
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================
# OLLAMA
# =========================

def get_models():
    try:
        response = requests.get(
            f"{OLLAMA_URL}/api/tags",
            timeout=5
        )
        response.raise_for_status()

        return [
            model["name"]
            for model in response.json().get("models", [])
        ]

    except requests.RequestException:
        return []


# =========================
# FILE READING
# =========================

def extract_file(uploaded_file):
    filename = uploaded_file.name.lower()
    file_bytes = uploaded_file.getvalue()

    # PDF
    if filename.endswith(".pdf"):
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(file_bytes))
            return "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

        except ImportError:
            raise ValueError(
                "Для чтения PDF установи библиотеку: pip install pypdf"
            )

    # DOCX
    elif filename.endswith(".docx"):
        try:
            from docx import Document

            document = Document(BytesIO(file_bytes))
            return "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )

        except ImportError:
            raise ValueError(
                "Для чтения DOCX установи библиотеку: pip install python-docx"
            )

    # Text and code files
    else:
        try:
            return file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            return file_bytes.decode("cp1251", errors="replace")


def normalize_markdown(text):
    """Remove an outer Markdown code fence if the whole answer is wrapped in one."""
    text = text.strip()
    lines = text.splitlines()
    if (
        len(lines) >= 2
        and lines[0].strip().lower() in ("```", "```md", "```markdown")
        and lines[-1].strip() == "```"
    ):
        return "\n".join(lines[1:-1]).strip()
    return text


def is_markdown_request(prompt):
    value = prompt.lower()
    markers = (
        "markdown", "формат md", "в формате md", "сделай md",
        "оформи в md", "файл md", "разметке md"
    )
    return any(marker in value for marker in markers)


# =========================
# LIGHT UI
# =========================

st.markdown("""
<style>
    .stApp {
        background: #f5f8fc;
        color: #26364a;
    }

    .block-container {
        max-width: 1050px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    h1 {
        color: #263b55;
        font-weight: 750;
        letter-spacing: -1px;
    }

    .subtitle {
        color: #8495a9;
        font-size: 14px;
        margin-bottom: 25px;
    }

    .top-panel {
        background: white;
        border: 1px solid #e6edf5;
        border-radius: 16px;
        padding: 16px 20px;
        margin-bottom: 20px;
    }

    div[data-testid="stChatMessage"] {
        background: white;
        border: 1px solid #e8eef5;
        border-radius: 16px;
        padding: 14px 18px;
        margin-bottom: 12px;
    }

    div[data-testid="stChatInput"] {
        border-radius: 16px;
    }

    .stButton button {
        border-radius: 12px;
    }

    div[data-testid="stFileUploader"] {
        background: white;
        border: 1px dashed #b9cde2;
        border-radius: 14px;
        padding: 10px;
    }

    div[data-testid="stExpander"] {
        background: white;
        border: 1px solid #e6edf5;
        border-radius: 14px;
    }

    .footer {
        text-align: center;
        color: #9aabba;
        font-size: 12px;
        padding: 20px 0 5px 0;
    }
</style>
""", unsafe_allow_html=True)


# =========================
# HEADER
# =========================

st.markdown(
    '<h1>✦ LocalMind</h1>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Твой персональный AI-помощник. Работает локально.'
    '</div>',
    unsafe_allow_html=True
)


# =========================
# MODEL SELECT
# =========================

models = get_models()

if models:
    if "model_selection" not in st.session_state:
        st.session_state.model_selection = (
            DEFAULT_MODEL if DEFAULT_MODEL in models
            else models[0]
        )

    if st.session_state.model_selection not in models:
        st.session_state.model_selection = models[0]

    selected_model = st.selectbox(
        "Модель",
        options=models,
        key="model_selection"
    )
else:
    selected_model = DEFAULT_MODEL
    st.warning(
        "Не удалось получить список моделей Ollama. "
        "Проверь, запущена ли Ollama."
    )


# =========================
# SETTINGS
# =========================

with st.expander("⚙️ Настройки модели"):

    st.text_area(
        "System Prompt",
        key="system_prompt",
        height=120
    )

    col1, col2 = st.columns(2)

    with col1:
        st.slider(
            "Temperature",
            min_value=0.0,
            max_value=2.0,
            step=0.05,
            key="temperature",
            help="Управляет разнообразием ответов."
        )

    with col2:
        st.slider(
            "Максимум токенов",
            min_value=128,
            max_value=8192,
            step=128,
            key="max_tokens",
            help="Максимальная длина ответа модели."
        )


# =========================
# CHAT HISTORY
# =========================

st.markdown("### Диалог")

if st.session_state.messages:
    for index, message in enumerate(st.session_state.messages):
        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                # Render the complete answer as one formatted Markdown document.
                with st.container(border=True):
                    st.markdown(message["display"])
                    st.download_button(
                        "📥 Скачать .md",
                        data=message["display"],
                        file_name="localmind_answer.md",
                        mime="text/markdown",
                        key=f"download_md_{index}"
                    )
            else:
                st.markdown(message["display"])
else:
    st.markdown("""
    <div style="
        background:white;
        border:1px solid #e8eef5;
        border-radius:18px;
        padding:35px 20px;
        text-align:center;
        color:#8495a9;
        margin:20px 0;
    ">
        <div style="font-size:35px;">✦</div>
        <div style="font-size:18px;color:#405873;font-weight:600;">
            Привет! Я LocalMind
        </div>
        <div style="font-size:14px;margin-top:8px;">
            Задай вопрос или загрузи файл для анализа.
        </div>
    </div>
    """, unsafe_allow_html=True)


# =========================
# FILE UPLOAD
# =========================

uploaded_file = st.file_uploader(
    "📎 Прикрепить файл для анализа",
    type=[
        "txt", "md", "pdf", "docx", "csv",
        "json", "log", "py", "js", "html",
        "css", "xml", "yaml", "yml", "sql"
    ],
    accept_multiple_files=False
)

if uploaded_file:
    st.caption(f"Выбран файл: {uploaded_file.name}")


# =========================
# CHAT INPUT
# =========================

prompt = st.chat_input("Напиши сообщение...")

if prompt or (uploaded_file and st.button("Проанализировать файл")):

    if not models:
        st.error("Ollama недоступна. Проверь её работу.")
        st.stop()

    user_prompt = prompt or "Проанализируй загруженный файл и подробно объясни его содержание."

    display_text = user_prompt
    api_text = user_prompt

    if prompt and is_markdown_request(prompt):
        api_text += (
            "\n\nФормат ответа: выведи весь результат как единый Markdown-документ. "
            "Используй заголовки, списки, таблицы и блоки кода по необходимости. "
            "Не оборачивай весь документ во внешний блок ```markdown. "
            "Не разбивай документ на несколько отдельных сообщений."
        )

    # Read uploaded file
    if uploaded_file:
        try:
            file_text = extract_file(uploaded_file)

            if not file_text.strip():
                st.error("В файле не удалось найти текст.")
                st.stop()

            # Limit input size
            max_chars = 40000

            if len(file_text) > max_chars:
                file_text = file_text[:max_chars]
                st.warning(
                    "Файл большой. Для анализа использована "
                    "только первая часть текста (40 000 символов)."
                )

            api_text += (
                f"\n\nСодержимое файла {uploaded_file.name}:\n"
                f"```text\n{file_text}\n```"
            )

            display_text += f"\n\n📎 **Файл:** {uploaded_file.name}"

        except Exception as e:
            st.error(f"Ошибка чтения файла: {e}")
            st.stop()

    # Save user message
    st.session_state.messages.append({
        "role": "user",
        "content": api_text,
        "display": display_text
    })

    with st.chat_message("user"):
        st.markdown(display_text)

    # Prepare conversation for Ollama
    api_messages = []

    if st.session_state.system_prompt.strip():
        api_messages.append({
            "role": "system",
            "content": st.session_state.system_prompt
        })

    for message in st.session_state.messages:
        api_messages.append({
            "role": message["role"],
            "content": message["content"]
        })

    # Generate answer
    with st.chat_message("assistant"):
        try:
            response = requests.post(
                f"{OLLAMA_URL}/api/chat",
                json={
                    "model": selected_model,
                    "messages": api_messages,
                    "options": {
                        "temperature": st.session_state.temperature,
                        "num_predict": st.session_state.max_tokens
                    },
                    "stream": True
                },
                stream=True,
                timeout=(10, 600)
            )

            response.raise_for_status()

            def generate():
                for line in response.iter_lines():
                    if line:
                        data = json.loads(line)

                        text = data.get(
                            "message", {}
                        ).get("content", "")

                        if text:
                            yield text

            answer = st.write_stream(generate())
            answer = normalize_markdown(answer)

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "display": answer
            })

        except requests.exceptions.ConnectionError:
            st.error("Не удалось подключиться к Ollama.")

        except requests.exceptions.Timeout:
            st.error("Время ожидания ответа истекло.")

        except requests.exceptions.RequestException as e:
            st.error(f"Ошибка Ollama: {e}")

        except Exception as e:
            st.error(f"Ошибка: {e}")


# =========================
# BOTTOM
# =========================

st.divider()

col1, col2 = st.columns(2)

with col1:
    if st.button("🗑 Очистить диалог"):
        st.session_state.messages = []
        st.rerun()

with col2:
    if st.session_state.messages:
        export = json.dumps(
            st.session_state.messages,
            ensure_ascii=False,
            indent=2
        )

        st.download_button(
            "📥 Экспорт переписки",
            data=export,
            file_name="localmind.json",
            mime="application/json"
        )

st.markdown(
    '<div class="footer">LocalMind · Powered by Ollama · Local AI</div>',
    unsafe_allow_html=True
)