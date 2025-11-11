"""
Декоратор который показывает окно прогресса во время выполнения функции
Основное окно продолжает работать
"""

from PySide6.QtWidgets import (QApplication, QMainWindow, QPushButton, QDialog,
                               QVBoxLayout, QLabel, QProgressBar, QTextEdit, QWidget)
from PySide6.QtCore import Qt, QTimer, QRunnable, QThreadPool, Signal, QObject, Slot
from typing import Callable, Any, Optional
import time
import sys
import traceback


class WorkerSignals(QObject):
    """Сигналы для Worker"""
    finished = Signal(object)
    error = Signal(str)
    progress = Signal(int)  # Прогресс 0-100


class Worker(QRunnable):
    """Worker для выполнения функции"""
    
    def __init__(self, func: Callable, args, kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()
    
    @Slot()
    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            self.signals.finished.emit(result)
        except Exception as e:
            error_msg = f"{str(e)}\n\n{traceback.format_exc()}"
            self.signals.error.emit(error_msg)


class ProgressWindow(QDialog):
    """
    Окно прогресса которое показывается во время выполнения функции
    """
    
    def __init__(self, parent=None, title="Обработка", message="Пожалуйста, подождите..."):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(False)  # НЕ модальное - основное окно работает!
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.CustomizeWindowHint)
        self.resize(400, 150)
        
        layout = QVBoxLayout()
        
        # Сообщение
        self.message_label = QLabel(message)
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label)
        
        # Прогресс бар
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Бесконечная анимация
        layout.addWidget(self.progress_bar)
        
        # Статус
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(self.status_label)
        
        self.setLayout(layout)
        
        # Центрируем относительно родителя
        if parent:
            parent_geo = parent.geometry()
            self.move(
                parent_geo.center().x() - self.width() // 2,
                parent_geo.center().y() - self.height() // 2
            )
    
    def update_message(self, message: str):
        """Обновляет текст сообщения"""
        self.message_label.setText(message)
    
    def update_status(self, status: str):
        """Обновляет текст статуса"""
        self.status_label.setText(status)
    
    def set_progress(self, value: int):
        """Устанавливает прогресс (0-100)"""
        if self.progress_bar.maximum() == 0:
            self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(value)


def run_with_progress(
    func: Callable,
    *args,
    parent=None,
    title: str = "Обработка",
    message: str = "Пожалуйста, подождите...",
    on_success: Optional[Callable[[Any], None]] = None,
    on_error: Optional[Callable[[str], None]] = None,
    on_finally: Optional[Callable[[], None]] = None,
    **kwargs
):
    """
    Запускает функцию в потоке и показывает окно прогресса
    
    Использование:
        run_with_progress(
            parser.run,
            parent=self,
            title="Парсинг видео",
            message="Загружаю плейлисты...",
            on_success=lambda data: self.process_data(data),
            on_error=lambda err: QMessageBox.critical(self, "Ошибка", err)
        )
    
    Args:
        func: Функция для выполнения
        *args: Позиционные аргументы
        parent: Родительское окно
        title: Заголовок окна прогресса
        message: Сообщение в окне
        on_success: Callback при успехе
        on_error: Callback при ошибке
        on_finally: Callback в любом случае
        **kwargs: Именованные аргументы
    """
    
    # Создаём окно прогресса
    progress_window = ProgressWindow(parent, title, message)
    
    # Создаём worker
    worker = Worker(func, args, kwargs)
    
    # Обработчики
    def on_finished(result):
        progress_window.close()
        if on_success:
            on_success(result)
        if on_finally:
            on_finally()
    
    def on_error_handler(error_msg):
        progress_window.close()
        if on_error:
            on_error(error_msg)
        if on_finally:
            on_finally()
    
    # Подключаем сигналы
    worker.signals.finished.connect(on_finished)
    worker.signals.error.connect(on_error_handler)
    worker.signals.progress.connect(progress_window.set_progress)
    
    # Запускаем worker
    QThreadPool.globalInstance().start(worker)
    
    # Показываем окно
    progress_window.show()
    
    return progress_window


# ============================================
# КЛАСС-ДЕКОРАТОР (более удобный вариант)
# ============================================

class ProgressDecorator:
    """
    Класс-декоратор для автоматического показа окна прогресса
    
    Использование:
        progress = ProgressDecorator(parent=self)
        
        # Вариант 1: Как функция
        progress(
            parser.run,
            title="Парсинг",
            on_success=lambda data: print(data)
        )
        
        # Вариант 2: Inline
        progress(parser.run, title="Загрузка").then(обработка)
    """
    
    def __init__(self, parent=None):
        self.parent = parent
    
    def __call__(
        self,
        func: Callable,
        *args,
        title: str = "Обработка",
        message: str = "Пожалуйста, подождите...",
        on_success: Optional[Callable] = None,
        on_error: Optional[Callable] = None,
        on_finally: Optional[Callable] = None,
        **kwargs
    ):
        return run_with_progress(
            func, *args,
            parent=self.parent,
            title=title,
            message=message,
            on_success=on_success,
            on_error=on_error,
            on_finally=on_finally,
            **kwargs
        )


# ============================================
# ПРИМЕРЫ ИСПОЛЬЗОВАНИЯ
# ============================================

class RutubePlaylistParser:
    """Имитация твоего парсера"""
    def __init__(self, playlists):
        self.playlists = playlists
    
    def run(self):
        print("Парсер: начинаю работу...")
        time.sleep(3)  # Имитация долгой работы
        print("Парсер: завершил работу")
        return [f"video_{i}" for i in range(10)]


class ExampleWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Примеры окна прогресса")
        self.resize(600, 400)
        
        # Создаём декоратор прогресса
        self.progress = ProgressDecorator(parent=self)
        
        layout = QVBoxLayout()
        
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        
        btn1 = QPushButton("Пример 1: Простой вызов")
        btn1.clicked.connect(self.example_simple)
        
        btn2 = QPushButton("Пример 2: Как в твоём коде")
        btn2.clicked.connect(self.example_your_code)
        
        btn3 = QPushButton("Пример 3: С ошибкой")
        btn3.clicked.connect(self.example_error)
        
        btn4 = QPushButton("Тест UI (должен работать)")
        btn4.clicked.connect(self.test_ui)
        
        layout.addWidget(QLabel("Окно прогресса НЕ блокирует основное окно!"))
        layout.addWidget(self.output)
        layout.addWidget(btn1)
        layout.addWidget(btn2)
        layout.addWidget(btn3)
        layout.addWidget(btn4)
        
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
    
    def example_simple(self):
        """Простой пример"""
        self.output.append("🔄 Запускаю простую задачу...")
        
        def simple_task():
            time.sleep(2)
            return "Готово!"
        
        self.progress(
            simple_task,
            title="Простая задача",
            message="Выполняется работа...",
            on_success=lambda result: self.output.append(f"✅ Результат: {result}"),
            on_error=lambda err: self.output.append(f"❌ Ошибка: {err}")
        )
        
        self.output.append("⚡ UI продолжает работать!")
    
    def example_your_code(self):
        """Твой реальный случай"""
        self.output.append("🔄 Запускаю парсинг...")
        
        playlists = ["playlist1", "playlist2"]
        parser = RutubePlaylistParser(playlists)
        
        # ===== ВОТ ТАК ПРОСТО! =====
        self.progress(
            parser.run,
            title="Парсинг плейлистов",
            message="Загружаю видео с Rutube...",
            on_success=self._process_videos,
            on_error=lambda err: self.output.append(f"❌ Ошибка: {err}")
        )
        
        self.output.append("⚡ Парсер запущен, можешь пользоваться UI!")
    
    def _process_videos(self, video_links):
        """Обработка результата"""
        self.output.append(f"✅ Найдено {len(video_links)} видео")
        self.output.append(f"Первые 3: {video_links[:3]}")
    
    def example_error(self):
        """Пример с ошибкой"""
        self.output.append("🔄 Запускаю задачу с ошибкой...")
        
        def failing_task():
            time.sleep(1)
            raise ValueError("Что-то пошло не так!")
        
        self.progress(
            failing_task,
            title="Задача с ошибкой",
            message="Выполняется...",
            on_error=lambda err: self.output.append(f"❌ Ошибка поймана:\n{err[:100]}...")
        )
    
    def test_ui(self):
        """Проверка что UI работает"""
        self.output.append("🎉 UI откликается! Основное окно работает!")


# ============================================
# ТВОЙ РЕАЛЬНЫЙ КОД
# ============================================

class YourRealCode:
    """Так будет выглядеть твой код"""
    
    def __init__(self):
        # В __init__ создаёшь декоратор
        self.progress = ProgressDecorator(parent=self)
    
    def get_video_links(self):
        """Твоя функция с МИНИМАЛЬНЫМИ изменениями"""
        
        # Проверки
        if self.selected_list.count() == 0:
            QMessageBox.warning(self, "Ошибка", "Выберите плейлист.")
            return
        
        self.logger.info("НАЧИНАЕМ ПАРСИНГ")
        
        # Собираем данные
        playlists = [
            self.selected_list.item(i).data(Qt.UserRole)
            for i in range(self.selected_list.count())
        ]
        
        if not playlists:
            QMessageBox.warning(self, "Ошибка", "Нет ссылок.")
            return
        
        # Создаём парсер
        parser = RutubePlaylistParser(playlists)
        
        # ===== ЕДИНСТВЕННОЕ ИЗМЕНЕНИЕ =====
        # БЫЛО:
        #   try:
        #       video_links = parser.run()
        #       self._process_videos(video_links)
        #   except Exception as e:
        #       self._handle_error(e)
        
        # СТАЛО:
        self.progress(
            parser.run,
            title="Парсинг видео",
            message="Загружаю плейлисты с Rutube...",
            on_success=self._on_videos_loaded,
            on_error=self._on_videos_error
        )
    
    def _on_videos_loaded(self, video_links):
        """Весь код обработки результата"""
        self.logger.info(f"найдено: {len(video_links)} ссылок")
        self.logger.info("парсинг завершен успешно")
        
        if not video_links:
            self.links_output.setPlainText("Нет видео для отображения.")
        else:
            self.links_output.setPlainText('\n'.join(str(x) for x in video_links))
    
    def _on_videos_error(self, error_msg):
        """Весь код обработки ошибки"""
        self.logger.error("Парсинг завершен с ошибкой")
        self.logger.error(error_msg)
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.critical(self, "Ошибка", f"Ошибка при получении ссылок:\n{error_msg}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ExampleWindow()
    window.show()
    sys.exit(app.exec())