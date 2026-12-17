
import sys
import os
import socket
import ctypes
import threading
import time
import subprocess
import logging
import traceback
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

HOST = "127.0.0.1"
PORT = 8501
OLLAMA_PORT = 11434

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

def start_ollama():
    logger.info("Проверка Ollama.")

    if port_is_open(OLLAMA_PORT):
        logger.info("Ollama уже запущена.")
        return

    logger.info("Попытка запуска Ollama.")

    try:
        subprocess.Popen(
            ["ollama", "serve"],
            creationflags=subprocess.CREATE_NO_WINDOW
        )
    except FileNotFoundError:
        raise RuntimeError("Ollama не найдена.")

    for attempt in range(15):
        if port_is_open(OLLAMA_PORT):
            logger.info("Ollama успешно запущена.")
            return

        time.sleep(1)

    raise RuntimeError("Ollama не запустилась за 15 секунд.")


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

    os.environ["STREAMLIT_GLOBAL_DEVELOPMENT_MODE"] = "false"

    start_ollama()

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
