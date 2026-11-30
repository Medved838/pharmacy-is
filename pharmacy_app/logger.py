from datetime import datetime
from pathlib import Path

class DebugLogger:
    """Отладочный класс для записи событий, интеграционных вызовов и ошибок"""

    def __init__(self, log_file: str = "pharmacy_debug.log", debug: bool = True) -> None:
        self.log_file = Path(log_file)
        self.debug = debug
    def log(self, level: str, module: str, message: str) -> None:
        if not self.debug and level == "DEBUG":
            return
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{timestamp}] [{level}] [{module}] {message}"
        print(line)
        with self.log_file.open("a", encoding="utf-8") as f:
            f.write(line + "\n")