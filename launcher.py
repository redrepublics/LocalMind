
import sys
import os
import socket
import ctypes
import threading
import time
import subprocess
import logging
import traceback
import shutil
import urllib.request
from pathlib import Path
from logging.handlers import RotatingFileHandler

# Папка приложения
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
    RESOURCE_DIR = Path(sys._MEIPASS)
else:
    APP_DIR = Path(__file__).resolve().parent
    RESOURCE_DIR = APP_DIR

APP_FILE = RESOURCE_DIR / "app.py"
VERSION_FILE = RESOURCE_DIR / "version.txt"
OLLAMA_DOWNLOAD_URL = "https://ollama.com/download"
try:
    APP_VERSION = VERSION_FILE.read_text(encoding="utf-8").strip()
except Exception:
    APP_VERSION = "0.0.0"

HOST = "127.0.0.1"
PORT = 8501
OLLAMA_PORT = 11434
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").strip().rstrip("/")

mutex_handle = None


# =========================
# LOGGING
# =========================

LOG_DIR = APP_DIR / "LOGS"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "localmind.log"

logger = logging.getLogger("LocalMind")
logger.setLevel(logging.DEBUG)

file_handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=5 * 1024 * 1024,
    backupCount=5,
    encoding="utf-8"
)

formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

file_handler.setFormatter(formatter)
logger.addHandler(file_handler)


def log_exception(message):
    logger.exception(message)


def show_error(message):
    logger.error(message)

    ctypes.windll.user32.MessageBoxW(
        None,
        str(message),
        "LocalMind — ошибка",
        0x10
    )


# =========================
# SINGLE INSTANCE
# =========================

def acquire_single_instance():
    global mutex_handle

    mutex_handle = ctypes.windll.kernel32.CreateMutexW(
        None, True, "LocalMind_Single_Instance"
    )

    if not mutex_handle:
        raise RuntimeError("Не удалось создать системную блокировку.")

    if ctypes.windll.kernel32.GetLastError() == 183:
        return False

    logger.info("Экземпляр LocalMind зарегистрирован.")
    return True


# =========================
# PORT CHECK
# =========================

def port_is_open(port):
    try:
        with socket.create_connection((HOST, port), timeout=1):
            return True
    except OSError:
        return False


# =========================
# OLLAMA
# =========================


def find_ollama():
    """Find an installed Ollama executable without installing anything."""
    found = shutil.which("ollama")
    if found:
        return found
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Ollama" / "ollama.exe",
        Path(r"C:\Program Files\Ollama\ollama.exe"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def offer_ollama_install():
    message = (
        "LocalMind не может запуститься: Ollama не установлена.\n\n"
        "Установи Ollama с официального сайта:\n"
        f"{OLLAMA_DOWNLOAD_URL}\n\n"
        "LocalMind ничего не скачивает и не устанавливает самостоятельно."
    )
    result = ctypes.windll.user32.MessageBoxW(
        None, message, "LocalMind — требуется Ollama", 0x24
    )
    if result == 6:
        import webbrowser
        webbrowser.open(OLLAMA_DOWNLOAD_URL)


def check_model(ollama_exe):
    """Ensure the configured Ollama endpoint responds and has at least one model."""
    from urllib.parse import urlparse

    parsed = urlparse(OLLAMA_URL)
    is_local = parsed.hostname in ("127.0.0.1", "localhost", "::1")
    local_port = parsed.port or 11434

    if is_local and not port_is_open(local_port):
        if not ollama_exe:
            raise RuntimeError(
                "Локальная Ollama не запущена и исполняемый файл Ollama не найден. "
                "Запусти Ollama или укажи доступный OLLAMA_URL."
            )
        logger.info("Локальная служба Ollama не запущена; запускается установленная служба.")
        try:
            subprocess.Popen(
                [ollama_exe, "serve"],
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as error:
            raise RuntimeError(
                "Ollama установлена, но её службу не удалось запустить. "
                "Запусти Ollama вручную и повтори запуск."
            ) from error
        for _ in range(20):
            if port_is_open(local_port):
                break
            time.sleep(1)

    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=5) as response:
            payload = response.read().decode("utf-8")
        installed_models = [
            item.get("name", "")
            for item in __import__("json").loads(payload).get("models", [])
            if item.get("name")
        ]
    except Exception as error:
        raise RuntimeError(
            f"Не удалось подключиться к Ollama: {OLLAMA_URL}. "
            "Проверь адрес сервиса и повтори запуск."
        ) from error

    if not installed_models:
        ctypes.windll.user32.MessageBoxW(
            None,
            "Ollama доступна, но в ней пока нет установленных моделей. "
            "Добавь модель через Ollama и повтори запуск.",
            "LocalMind — модели не найдены",
            0x40,
        )
        return False

    logger.info("Ollama доступна: %s. Найдено моделей: %s",
                OLLAMA_URL, len(installed_models))
    return True


def check_ollama_and_model():
    logger.info("Проверка Ollama по адресу %s.", OLLAMA_URL)
    ollama_exe = find_ollama()
    try:
        return check_model(ollama_exe)
    except RuntimeError:
        if not ollama_exe and OLLAMA_URL in (
            "http://127.0.0.1:11434", "http://localhost:11434"
        ):
            logger.warning("Локальная Ollama не найдена.")
            offer_ollama_install()
            return False
        raise


# =========================
# BROWSER
# =========================

def open_browser():
    time.sleep(2)

    try:
        import webbrowser
        webbrowser.open(f"http://{HOST}:{PORT}")
        logger.info("Отправлена команда открытия браузера.")
    except Exception:
        logger.exception("Ошибка открытия браузера.")


# =========================
# LOCALMIND
# =========================

def run_localmind():
    logger.info("Проверка файлов приложения.")

    if not APP_FILE.exists():
        raise RuntimeError(f"Не найден файл: {APP_FILE}")

    if port_is_open(PORT):
        raise RuntimeError(
            f"Порт {PORT} уже занят. "
            "Возможно, LocalMind уже запущен."
        )

    os.environ["STREAMLIT_GLOBAL_DEVELOPMENTMODE"] = "false"

    if not check_ollama_and_model():
        return

    os.environ["LOCALMIND_VERSION"] = APP_VERSION

    logger.info("Подготовка Streamlit.")

    threading.Thread(
        target=open_browser,
        daemon=True
    ).start()

    import streamlit.web.cli as stcli

    sys.argv = [
        "streamlit",
        "run",
        str(APP_FILE),
        "--server.address=127.0.0.1",
        "--server.port=8501",
        "--server.headless=true",
        "--global.developmentMode=false",
        "--browser.gatherUsageStats=false",
        "--server.fileWatcherType=none"
    ]

    logger.info("Запуск Streamlit.")

    stcli.main()

    logger.info("Streamlit завершил работу.")


# =========================
# MAIN
# =========================

def main():
    logger.info("=" * 50)
    logger.info("Запуск LocalMind.")
    logger.info(f"Версия Python: {sys.version}")
    logger.info(f"Путь приложения: {APP_DIR}")
    logger.info(f"Версия LocalMind: {APP_VERSION}")

    try:
        if not acquire_single_instance():
            show_error("LocalMind уже запущен.")
            return

        run_localmind()

    except SystemExit as error:
        logger.info(f"SystemExit: {error.code}")

        if error.code not in (0, None):
            show_error(f"LocalMind завершился с кодом {error.code}.")

    except Exception:
        error_text = traceback.format_exc()
        logger.critical(
            "КРИТИЧЕСКАЯ ОШИБКА:\n%s",
            error_text
        )
        show_error(
            "LocalMind аварийно завершился.\n\n"
            "Подробности находятся в папке LOGS."
        )

    finally:
        if mutex_handle:
            ctypes.windll.kernel32.ReleaseMutex(mutex_handle)
            ctypes.windll.kernel32.CloseHandle(mutex_handle)

        logger.info("Завершение LocalMind.")
        logger.info("=" * 50)


if __name__ == "__main__":
    main()
