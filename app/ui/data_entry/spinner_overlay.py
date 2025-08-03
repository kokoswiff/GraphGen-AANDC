from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy, QGraphicsDropShadowEffect, QApplication
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPainter

class IndeterminateBarLoader(QWidget):
    def __init__(self, parent=None, width=100, height=10):
        super().__init__(parent)
        self.setObjectName("IndeterminateBarLoader")
        self.bar_width = width
        self.bar_height = height
        self._progress = 0.0
        self._dir = 1
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_progress)
        self.timer.start(16)  # ~60 FPS
        self.setFixedSize(width, height + 8)

    def update_progress(self):
        self._progress += self._dir * 0.018
        if self._progress >= 1.0:
            self._progress = 1.0
            self._dir = -1
        elif self._progress <= 0.0:
            self._progress = 0.0
            self._dir = 1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        base_rect = self.rect().adjusted(2, 4, -2, -4)
        bg_color = self.palette().color(self.backgroundRole())
        painter.setBrush(bg_color)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(base_rect, self.bar_height/2, self.bar_height/2)
        fg_color = self.palette().color(self.foregroundRole())
        filled_width = int(self.bar_width * self._progress)
        bar_rect = base_rect.adjusted(0, 0, -(self.bar_width - filled_width), 0)
        painter.setBrush(fg_color)
        painter.drawRoundedRect(bar_rect, self.bar_height/2, self.bar_height/2)

class SpinnerOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SpinnerOverlay")
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(32)
        shadow.setColor(self.palette().color(self.backgroundRole()))
        shadow.setOffset(0, 6)
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(28, 22, 28, 22)
        self.loader = IndeterminateBarLoader(self)
        layout.addWidget(self.loader)
        self.label = QLabel("Chargement…", self)
        self.label.setObjectName("SpinnerOverlayLabel")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setMinimumHeight(34)
        self.label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.label)

    def show_in_center(self, parent):
        main = parent if parent is not None else self.parent()
        self.label.adjustSize()
        QApplication.processEvents()
        fm = self.label.fontMetrics()
        label_width = fm.horizontalAdvance(self.label.text())
        min_width = 260
        desired_width = max(min_width, label_width + 70)
        desired_height = 140

        if hasattr(main, "geometry"):
            rect = main.geometry()
            if rect.width() < 80 or rect.height() < 40:
                # Ajout du retry différé
                QTimer.singleShot(60, lambda: self.show_in_center(parent))
                return
            max_width = max(220, rect.width() - 32)
            max_height = max(90, rect.height() - 32)
            if desired_width > max_width:
                desired_width = max_width
            if desired_height > max_height:
                desired_height = max_height
        else:
            rect = self.geometry()

        desired_width = max(80, desired_width)
        desired_height = max(40, desired_height)
        self.setFixedSize(desired_width, desired_height)

        x = rect.x() + (rect.width() - desired_width) // 2
        y = rect.y() + (rect.height() - desired_height) // 2
        x = max(0, x)
        y = max(0, y)
        self.move(x, y)
        self.show()
        self.raise_()
