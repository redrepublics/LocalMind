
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
DEFAULT_MODEL = "qwen3:8b"
OLLAMA_DOWNLOAD_URL = "https://ollama.com/download"
try:
    APP_VERSION = VERSION_FILE.read_text(encoding="utf-8").strip()
except Exception:
    APP_VERSION = "0.0.0"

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
    """Start an installed Ollama service if needed, then check local model tags."""
    logger.info("Проверка установленной модели %s.", DEFAULT_MODEL)
    if not port_is_open(OLLAMA_PORT):
        logger.info("Служба Ollama не запущена; запускается установленная служба.")
        try:
            subprocess.Popen(
                [ollama_exe, "serve"],
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as error:
            raise RuntimeError(
                "Ollama установлена, но её службу не удалось запустить.\n\n"
                "Запусти Ollama вручную и повтори запуск LocalMind."
            ) from error
        for _ in range(20):
            if port_is_open(OLLAMA_PORT):
                break
            time.sleep(1)

    if not port_is_open(OLLAMA_PORT):
        raise RuntimeError(
            "Ollama установлена, но локальный сервис недоступен.\n\n"
            "Запусти Ollama вручную и повтори запуск LocalMind."
        )

    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{OLLAMA_PORT}/api/tags", timeout=5
        ) as response:
            payload = response.read().decode("utf-8")
        installed_models = [
            item.get("name", "")
            for item in __import__("json").loads(payload).get("models", [])
        ]
    except Exception as error:
        raise RuntimeError(
            "Не удалось проверить список моделей Ollama.\n\n"
            "Проверь, что Ollama работает, и повтори запуск."
        ) from error

    if DEFAULT_MODEL not in installed_models:
        message = (
            f"LocalMind не может запуститься: модель {DEFAULT_MODEL} не установлена.\n\n"
            "Чтобы установить её самостоятельно, открой PowerShell и выполни:\n\n"
            f"ollama pull {DEFAULT_MODEL}\n\n"
            "LocalMind не скачивает и не устанавливает модели автоматически."
        )
        ctypes.windll.user32.MessageBoxW(
            None, message, "LocalMind — модель не найдена", 0x40
        )
        return False

    logger.info("Модель %s найдена.", DEFAULT_MODEL)
    return True


def check_ollama_and_model():
    logger.info("Проверка установки Ollama.")
    ollama_exe = find_ollama()
    if not ollama_exe:
        logger.warning("Ollama не найдена.")
        offer_ollama_install()
        return False
    logger.info("Ollama найдена: %s", ollama_exe)
    return check_model(ollama_exe)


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
