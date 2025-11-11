from PySide6.QtWidgets import (QWidget, QHBoxLayout, QLabel, QPushButton, 
                               QListWidget, QListWidgetItem, QVBoxLayout)
from PySide6.QtCore import Qt, QSize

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