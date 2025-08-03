import os
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QComboBox,
    QApplication, QFileDialog, QMessageBox, QSpacerItem, QSizePolicy
)
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt

from app.utils.utils import THEMES, apply_theme_by_index, resource_path
from app.core.preferences import load_preferences, save_preferences, save_window_state, restore_window_state

class MenuAccueil(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Accueil - GraphGen A AND C")
        self.setMinimumSize(720, 540)

        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)

        # --- BARRE THÈME EN HAUT À DROITE ---
        theme_row = QHBoxLayout()
        theme_row.setContentsMargins(0, 12, 20, 0)
        theme_row.addStretch(1)
        theme_label = QLabel("🎨 Thème : ")
        self.theme_combo = QComboBox()
        for name, _ in THEMES:
            self.theme_combo.addItem(name)
        prefs = load_preferences()
        idx = prefs.get("theme_idx", 0)
        self.theme_combo.setCurrentIndex(idx)
        theme_row.addWidget(theme_label)
        theme_row.addWidget(self.theme_combo)

        theme_bar = QWidget()
        theme_bar.setLayout(theme_row)
        grid.addWidget(theme_bar, 0, 1, Qt.AlignRight | Qt.AlignTop)

        apply_theme_by_index(idx)
        def on_theme_changed(idx):
            apply_theme_by_index(idx)
            prefs = load_preferences()
            prefs["theme_idx"] = idx
            save_preferences(prefs)
        self.theme_combo.currentIndexChanged.connect(on_theme_changed)

        # --- CARTE CENTRALE ---
        card = QWidget()
        card.setObjectName("MainMenuCard")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(8)
        card_layout.setContentsMargins(40, 24, 40, 24)

        # --- Logo ---
        logo_path = resource_path("ressources/icons/logo.png")
        if os.path.isfile(logo_path):
            logo = QPixmap(logo_path).scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_label = QLabel()
            logo_label.setPixmap(logo)
            logo_label.setAlignment(Qt.AlignCenter)
            card_layout.addWidget(logo_label)

        # --- Titre ---
        title = QLabel("Générateur de Graphiques A AND C")
        title.setObjectName("MainMenuTitle")
        title.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title)
        card_layout.addSpacing(8)

        # --- Boutons avec spacers ---
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(0)

        def add_spacer(height=10):
            btn_layout.addSpacerItem(QSpacerItem(0, height, QSizePolicy.Minimum, QSizePolicy.Fixed))

        self.btn_graphs = QPushButton("🧩 Générer des graphiques")
        self.btn_graphs.setObjectName("MainMenuButton")
        self.btn_graphs.setCursor(Qt.PointingHandCursor)

        self.btn_remplir = QPushButton("✏️ Renseigner les données")
        self.btn_remplir.setObjectName("MainMenuButton")
        self.btn_remplir.setCursor(Qt.PointingHandCursor)

        # Nouveau nom pour le bouton (modifie ici si besoin)
        self.btn_effacer = QPushButton("🗑️ Gestion de l'année")
        self.btn_effacer.setObjectName("MainMenuButton")
        self.btn_effacer.setCursor(Qt.PointingHandCursor)

        btn_layout.addWidget(self.btn_graphs)
        add_spacer()
        btn_layout.addWidget(self.btn_remplir)
        add_spacer()
        btn_layout.addWidget(self.btn_effacer)
        add_spacer(10)

        card_layout.addLayout(btn_layout)

        # --- Footer discret ---
        footer = QLabel("© 2025 A AND C — GraphGen")
        footer.setObjectName("MainMenuFooter")
        footer.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(footer)

        # --- Centrage carte ---
        grid.setRowStretch(0, 1)
        grid.addWidget(card, 1, 1, Qt.AlignCenter)
        grid.setRowStretch(2, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(2, 1)

        self.setWindowFlag(Qt.WindowMinimizeButtonHint, True)
        self.setWindowIcon(QIcon(resource_path("ressources/icons/logo.ico")))

        # --- Connexion des boutons ---
        self.btn_graphs.clicked.connect(self.ouvrir_graphs)
        self.btn_remplir.clicked.connect(self.ouvrir_remplir)
        self.btn_effacer.clicked.connect(self.ouvrir_effacer)

        # --- RESTAURER L'ÉTAT/TAILLE FENÊTRE ---
        restore_window_state(self, prefs_key="main_menu_state")

    def closeEvent(self, event):
        save_window_state(self, prefs_key="main_menu_state")
        super().closeEvent(event)

    def ouvrir_graphs(self):
        from app.ui.graph_manager.window_graphgen import GraphGenUI
        win = GraphGenUI()
        restore_window_state(win, prefs_key="main_window_state")
        win.show()
        app = QApplication.instance()
        app._main_window = win
        save_window_state(self, prefs_key="main_menu_state")
        self.close()

    def ouvrir_remplir(self):
        from app.ui.data_entry.data_entry import RenseignerDonneesWidget
        win = RenseignerDonneesWidget()
        restore_window_state(win, prefs_key="remplir_window_state")
        win.show()
        app = QApplication.instance()
        app._remplir_window = win
        save_window_state(self, prefs_key="main_menu_state")
        self.close()

    def ouvrir_effacer(self):
        from app.ui.year_manager.year_manager_window import YearManagerWindow
        win = YearManagerWindow()
        win.show()
        QApplication.instance()._year_manager_window = win
        save_window_state(self, prefs_key="main_menu_state")
        self.close()
