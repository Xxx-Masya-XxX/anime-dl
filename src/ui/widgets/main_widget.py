
import json
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton,
    QLineEdit, QLabel, QListWidgetItem, QFrame, QScrollArea,
    QTextEdit, QMessageBox
)
from PySide6.QtCore import Qt
from .playlist_widget import PlaylistItemWidget
from ...features.get_urls_for_download import RutubePlaylistParser
from ...features.parse_playlists_rutube import RutubePlaylistScraper 
from src.core.logger import AppLogger
DATA_DIR = "data"
AUTHORS_FILE = os.path.join(DATA_DIR, "authors.txt")
PLAYLISTS_FILE = os.path.join(DATA_DIR, "playlists.json")


class MainWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = AppLogger()
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLabel, 
                               QPushButton, QLineEdit, QListWidget, QFrame,
                               QTextEdit, QListWidgetItem)
from PySide6.QtCore import Qt, QTimer

class PlaylistItemWidget(QWidget):
    """Виджет для одного плейлиста"""
    def __init__(self, title: str, url: str, on_add_callback=None, parent=None):
        super().__init__(parent)
        self.title = title
        self.url = url
        self.on_add_callback = on_add_callback
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)
        
        # Название плейлиста
        self.title_label = QLabel(title)
        self.title_label.setWordWrap(True)
        self.title_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.title_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.title_label.setMaximumWidth(400)
        
        # Кнопка "Добавить"
        self.add_button = QPushButton("Добавить")
        self.add_button.setFixedWidth(100)
        self.add_button.clicked.connect(self.add_to_selected)
        
        layout.addWidget(self.title_label, stretch=1)
        layout.addWidget(self.add_button, alignment=Qt.AlignTop)
    
    def add_to_selected(self):
        """Добавляет плейлист в список выбранных"""
        if callable(self.on_add_callback):
            self.on_add_callback(self.title, self.url)


class MainWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = AppLogger()
        
        # Главный layout
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # ====== БЛОК АВТОРОВ ======
        authors_layout = QVBoxLayout()
        authors_label = QLabel("Авторы")
        self.authors_list = QListWidget()
        self.add_author_input = QLineEdit()
        self.add_author_input.setPlaceholderText("Новый автор...")
        self.add_author_btn = QPushButton("Добавить автора")
        self.add_author_btn.clicked.connect(self.add_author)

        authors_layout.addWidget(authors_label)
        authors_layout.addWidget(self.authors_list)
        authors_layout.addWidget(self.add_author_input)
        authors_layout.addWidget(self.add_author_btn)

        authors_frame = QFrame()
        authors_frame.setLayout(authors_layout)
        authors_frame.setFrameShape(QFrame.StyledPanel)

        # ====== БЛОК ПЛЕЙЛИСТОВ ======
        playlists_layout = QVBoxLayout()

        header_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию...")
        self.refresh_btn = QPushButton("Обновить")
        
        # ✅ Таймер для отложенного поиска
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.perform_search)
        
        self.search_input.textChanged.connect(self.on_search_text_changed)
        self.refresh_btn.clicked.connect(self.update_playlists)

        header_layout.addWidget(self.search_input)
        header_layout.addWidget(self.refresh_btn)

        playlists_layout.addLayout(header_layout)

        # ✅ ЗАМЕНИЛИ QScrollArea + QVBoxLayout на QListWidget
        self.playlists_list = QListWidget()
        self.playlists_list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.playlists_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        playlists_layout.addWidget(self.playlists_list)

        # ====== БЛОК ВЫБРАННЫХ ПЛЕЙЛИСТОВ ======
        selected_label = QLabel("Выбранные плейлисты")
        self.selected_list = QListWidget()
        self.remove_selected_btn = QPushButton("Удалить выбранный")
        self.remove_selected_btn.clicked.connect(self.remove_selected_playlist)

        # Кнопка для получения ссылок
        self.get_links_btn = QPushButton("Получить ссылки")
        self.get_links_btn.clicked.connect(self.get_video_links)

        # Текстовое поле для вывода ссылок
        self.links_output = QTextEdit()
        self.links_output.setReadOnly(True)

        playlists_layout.addWidget(selected_label)
        playlists_layout.addWidget(self.selected_list)
        playlists_layout.addWidget(self.remove_selected_btn)
        playlists_layout.addWidget(self.get_links_btn)
        playlists_layout.addWidget(self.links_output)

        playlists_frame = QFrame()
        playlists_frame.setLayout(playlists_layout)
        playlists_frame.setFrameShape(QFrame.StyledPanel)

        # Добавляем блоки в главный layout
        main_layout.addWidget(authors_frame, 1)
        main_layout.addWidget(playlists_frame, 3)

        # Данные
        self.all_playlists = []  # все из файла
        self.filtered_playlists = []  # после поиска

        # Загрузка данных
        self.load_authors()
        self.load_playlists()

    # ======= Методы работы с авторами =======
    def load_authors(self):
        """Загрузка авторов из файла"""
        self.authors_list.clear()
        os.makedirs(DATA_DIR, exist_ok=True)
        if not os.path.exists(AUTHORS_FILE):
            open(AUTHORS_FILE, "w", encoding="utf-8").close()

        with open(AUTHORS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                author = line.strip()
                if author:
                    self.authors_list.addItem(author)

    def add_author(self):
        """Добавление нового автора"""
        name = self.add_author_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Введите имя автора!")
            return
        self.authors_list.addItem(name)
        with open(AUTHORS_FILE, "a", encoding="utf-8") as f:
            f.write(name + "\n")
        self.add_author_input.clear()
    
    # ======= Методы работы с плейлистами =======
    def setup_playlists_ui(self):
        """Замени создание playlists_list_layout на это"""
        # Вместо QVBoxLayout используем QListWidget
        self.playlists_list = QListWidget()
        self.playlists_list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.playlists_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # Добавь его в родительский layout там, где был playlists_list_layout

    def load_playlists(self):
        """Загрузка всех плейлистов из JSON"""
        self.playlists_list.clear()  # Очистка списка
        
        os.makedirs(DATA_DIR, exist_ok=True)
        if not os.path.exists(PLAYLISTS_FILE):
            with open(PLAYLISTS_FILE, "w", encoding="utf-8") as f:
                json.dump([], f, ensure_ascii=False, indent=2)
        
        with open(PLAYLISTS_FILE, "r", encoding="utf-8") as f:
            try:
                self.all_playlists = json.load(f)
            except json.JSONDecodeError:
                self.all_playlists = []
        
        self.filtered_playlists = self.all_playlists.copy()
        self.display_playlists()

    def refresh_playlists(self):
        """Перезагрузка списка плейлистов"""
        self.load_playlists()

    def display_playlists(self):
        """Отображение текущего списка плейлистов - БЫСТРО!"""
        self.playlists_list.clear()
        
        for p in self.filtered_playlists:
            # Создаём элемент списка
            item = QListWidgetItem(self.playlists_list)
            
            # Создаём виджет (Qt создаст его только когда он будет виден!)
            widget = PlaylistItemWidget(p["title"], p["url"], self.add_to_selected)
            
            # Устанавливаем размер элемента
            item.setSizeHint(widget.sizeHint())
            
            # Связываем виджет с элементом
            self.playlists_list.setItemWidget(item, widget)


    def clear_playlists(self):
        """Очистка списка - теперь просто"""
        self.playlists_list.clear()



    def on_search_text_changed(self, text):
        """Запускаем таймер при изменении текста поиска"""
        self.search_timer.start(300)  # Ждём 300мс после остановки ввода
    
    def perform_search(self):
        """Фильтрация по названию - вызывается через таймер"""
        query = self.search_input.text().strip().lower()
        if not query:
            self.filtered_playlists = self.all_playlists.copy()
        else:
            self.filtered_playlists = [
                p for p in self.all_playlists
                if query in p["title"].lower()
            ]
        self.display_playlists()

    # ======= Методы работы с выбранными плейлистами =======
    def add_to_selected(self, title, url):
        """Добавление плейлиста в список выбранных"""
        for i in range(self.selected_list.count()):
            if self.selected_list.item(i).text() == title:
                return  # уже есть
        item = QListWidgetItem(title)
        item.setData(Qt.UserRole, url)
        self.selected_list.addItem(item)

    def remove_selected_playlist(self):
        """Удаляет выбранный плейлист из списка"""
        row = self.selected_list.currentRow()
        if row >= 0:
            self.selected_list.takeItem(row)
    
    # API
    def get_playlist_links(self):

        """Выводит ссылки выбранных плейлистов"""
        links = []
        for i in range(self.selected_list.count()):
            item = self.selected_list.item(i)
            links.append(item.data(Qt.UserRole))

        self.links_output.setPlainText("\n".join(links))

    def update_playlists(self):
        """Обновляет список плейлистов с Rutube"""
        authors = [self.authors_list.item(i).text() for i in range(self.authors_list.count())]

        if not authors:
            QMessageBox.warning(self, "Ошибка", "Нет авторов для обновления списка.")
            return

        try:
            scraper = RutubePlaylistScraper(authors)
            playlists = scraper.run()  # ← твой формат
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при загрузке плейлистов:\n{e}")
            return

        if not playlists:
            QMessageBox.warning(self, "Ошибка", "Не удалось получить плейлисты.")
            return

        # Сохраняем в JSON
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(PLAYLISTS_FILE, "w", encoding="utf-8") as f:
            json.dump(playlists, f, ensure_ascii=False, indent=2)

        # Обновляем отображение
        self.all_playlists = playlists
        self.filtered_playlists = playlists
        self.display_playlists()

        QMessageBox.information(self, "Готово", f"Загружено {len(playlists)} плейлистов.")

    def get_video_links(self):
        """Получает ссылки на видео из выбранных плейлистов"""
        if self.selected_list.count() == 0:
            QMessageBox.warning(self, "Ошибка", "Выберите хотя бы один плейлист.")
            return
        self.logger.info("НАЧИНАЕМ ПАРСИНГ")

        # Собираем ссылки на плейлисты
        playlists = [
            self.selected_list.item(i).data(Qt.UserRole)
            for i in range(self.selected_list.count())
            if self.selected_list.item(i).data(Qt.UserRole)
        ]

        if not playlists:
            QMessageBox.warning(self, "Ошибка", "Нет ссылок на выбранные плейлисты.")
            return

        try:
            parser = RutubePlaylistParser(playlists)
            video_links = parser.run()
            self.logger.info(f"найдено:{len(video_links)} ссылок на видео")
            self.logger.info("парсинг завершен успешно")
        except Exception as e:
            self.logger.error("Парсинг завершен с ошибкой")
            self.logger.error(f'{e}')
            QMessageBox.critical(self, "Ошибка", f"Ошибка при получении ссылок:\n{e}")
            return

        # Отображаем результат
        if not video_links:
            self.links_output.setPlainText("Нет видео для отображения.")
        else:
            self.links_output.setPlainText('\n'.join(str(x) for x in video_links))



