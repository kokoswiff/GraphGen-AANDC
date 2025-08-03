import sys
import os
import platform
from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout, QHBoxLayout, QMainWindow, QGraphicsDropShadowEffect
from PyQt5.QtGui import QPixmap, QFont, QColor, QPainter, QBrush
from PyQt5.QtCore import Qt, QTimer, QRectF, QPropertyAnimation

# Utilitaire centralisé
from app.utils.utils import resource_path, set_app_icon  # <- assure toi d'avoir set_app_icon

def is_dark_theme_windows():
    if platform.system() != "Windows":
        return False
    try:
        import winreg
        reg = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)
        key = winreg.OpenKey(reg, r"Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize")
        val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return val == 0
    except Exception:
        return False

LOGO_GREEN = "#3A8B89"
SPLASH_VERSION = "v1.0.2"  # Modifie la version si besoin

class CustomProgressBar(QWidget):
    def __init__(self, parent=None, bar_color=LOGO_GREEN, bg_color="#e3eaf5"):
        super().__init__(parent)
        self.setFixedHeight(26)
        self.setFixedWidth(510)
        self.bar_color = QColor(bar_color)
        self.bg_color = QColor(bg_color)
        self.direction = 1
        self.pos = 0.0
        self.bar_width = 120
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(13)
        self.setFocusPolicy(Qt.StrongFocus)

    def animate(self):
        max_pos = self.width() - self.bar_width
        speed = 5
        if self.direction == 1:
            self.pos += speed
            if self.pos >= max_pos:
                self.pos = max_pos
                self.direction = -1
        else:
            self.pos -= speed
            if self.pos <= 0:
                self.pos = 0
                self.direction = 1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QBrush(self.bg_color))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(self.rect(), 13, 13)
        rect = QRectF(self.pos, 3, self.bar_width, self.height() - 6)
        painter.setBrush(QBrush(self.bar_color))
        painter.drawRoundedRect(rect, 11, 11)

class SplashWidget(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Chargement…")
        self.setFixedSize(750, 410)
        set_app_icon(self)  # <- Applique le logo.ico à la fenêtre (barre de titre, barre de tâches)

        # Palette dynamique selon le thème Windows
        dark = is_dark_theme_windows()
        if dark:
            bg = "#23293a"
            border = "#333b57"
            text = "#f4f6fa"
            bar_bg = "#2f4140"
        else:
            bg = "#f7f9fc"
            border = "#b3c3e5"
            text = "#233452"
            bar_bg = "#e3eaf5"

        central = QWidget(self)
        central.setStyleSheet(f"""
            QWidget {{
                background-color: {bg};
                border-radius: 22px;
                border: 2.5px solid {border};
            }}
        """)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(38, 38, 38, 38)
        layout.setSpacing(20)

        # Logo centré SANS cadre, 160x160 avec ombre
        self.logo = QLabel(central)
        self.logo.setStyleSheet("background: transparent; border: none;")
        # --- Utilisation du chemin utils ---
        LOGO_PATH = "ressources/icons/logo.png"
        logo_full_path = resource_path(LOGO_PATH)
        if not os.path.exists(logo_full_path):
            print(f"[WARN] Logo non trouvé : {logo_full_path}")
        pixmap = QPixmap(logo_full_path).scaled(160, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.logo.setPixmap(pixmap)
        self.logo.setAlignment(Qt.AlignCenter)
        # Ombre portée
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(26)
        shadow.setColor(QColor(20, 30, 40, 130))
        shadow.setOffset(0, 10)
        self.logo.setGraphicsEffect(shadow)
        layout.addWidget(self.logo)

        # Texte principal
        self.label = QLabel("<b>Chargement de GraphGenAANDC</b>")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setFont(QFont("Segoe UI", 23, QFont.Bold))
        self.label.setStyleSheet(f"color: {text}; letter-spacing: 1.1px; margin-bottom: 10px;")
        layout.addWidget(self.label)

        # Barre animée rebond
        self.progress = CustomProgressBar(bar_color=LOGO_GREEN, bg_color=bar_bg)
        bar_box = QHBoxLayout()
        bar_box.addStretch()
        bar_box.addWidget(self.progress)
        bar_box.addStretch()
        layout.addLayout(bar_box)

        # Version (en bas à droite)
        self.version = QLabel(SPLASH_VERSION)
        self.version.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.version.setStyleSheet("color: #94b5b6; font-size: 12.5px; font-weight: 600; margin-top: 7px; margin-bottom: -7px;")
        layout.addWidget(self.version)

        # Effet fade-in à l'ouverture
        self.setWindowOpacity(0.0)
        self.fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_anim.setDuration(750)
        self.fade_anim.setStartValue(0.0)
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.start()

        self.move_to_center()

    def move_to_center(self):
        screen = self.screen()
        if screen is not None:
            geo = screen.availableGeometry()
            self.move(
                geo.left() + (geo.width() - self.width()) // 2,
                geo.top() + (geo.height() - self.height()) // 2
            )
