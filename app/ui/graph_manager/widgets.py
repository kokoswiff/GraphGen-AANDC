from PyQt5.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QLineEdit, QCheckBox, 
    QFrame, QScrollArea, QSpacerItem, QSizePolicy, QWidget, QProgressBar
)
from PyQt5.QtCore import Qt

LABEL_WIDTH = 230
VILLE_EDIT_WIDTH = 210
GEN_COORD_WIDTH = 230
COORD_LABEL_WIDTH = 160
MAPS_BTN_WIDTH = 90

def create_file_row(label, line_edit, btn_action, btn_clear_action):
    """Crée une ligne réutilisable pour fichier ou dossier, avec browse/clear."""
    row = QHBoxLayout()
    lbl = QLabel(label)
    lbl.setFixedWidth(LABEL_WIDTH)
    line_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    btn = QPushButton("📂 Parcourir")
    btn.setMinimumWidth(120)
    btn.setMaximumWidth(160)
    btn.clicked.connect(btn_action)
    btn_clear = QPushButton("❌ Supprimer")
    btn_clear.setMinimumWidth(100)
    btn_clear.setMaximumWidth(160)
    btn_clear.clicked.connect(btn_clear_action)
    row.addWidget(lbl, 0)
    row.addWidget(line_edit, 1)
    row.addWidget(btn, 0)
    row.addWidget(btn_clear, 0)
    return row

def create_title_bar(window_title, theme_combo=None):
    """Titre sticky + sélecteur de thème (optionnel)."""
    title_bar = QHBoxLayout()
    main_title = QLabel(window_title)
    main_title.setObjectName("MainTitle")
    title_bar.addWidget(main_title)
    title_bar.addSpacerItem(QSpacerItem(15, 20, QSizePolicy.Expanding))
    if theme_combo is not None:
        title_bar.addWidget(QLabel("Thème :"))
        title_bar.addWidget(theme_combo)
    return title_bar

def create_city_row(city_edit, btn_geo, coord_label, btn_maps):
    """Ligne ville + coordonnées + bouton maps, réutilisable."""
    ville_row = QHBoxLayout()
    ville_row.setContentsMargins(0, 0, 0, 0)
    lbl_ville = QLabel("Ville pour l'analyse météo :")
    lbl_ville.setFixedWidth(LABEL_WIDTH)
    ville_row.addWidget(lbl_ville, 0)
    ville_row.addWidget(city_edit, 0)
    ville_row.addWidget(btn_geo, 0)
    ville_row.addWidget(coord_label, 0)
    ville_row.addWidget(btn_maps, 0)
    ville_row.addStretch()
    return ville_row

def create_graphics_scroll_area(graph_list, chk_callback):
    """
    Renvoie (scroll_area, checkbox_list, outname_edits)
    Génère la zone scrollable des choix de graphiques.
    """
    scroll_area = QScrollArea()
    scroll_area.setWidgetResizable(True)
    frame = QWidget()
    form_layout = QVBoxLayout(frame)
    form_layout.setSpacing(9)
    form_layout.setContentsMargins(6, 9, 6, 9)
    checkbox_list = []
    outname_edits = []
    # ATTENTION : on a maintenant 3 éléments (graph_display, graph_key, graph_module)
    for idx, (graph_display, graph_key, graph_module) in enumerate(graph_list):
        card = QFrame()
        card.setObjectName("GraphCard")
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(13, 4, 13, 4)
        chk = QCheckBox(graph_display)
        chk.stateChanged.connect(chk_callback)
        edit = QLineEdit(graph_key)  # propose par défaut la clé pour le nom de fichier
        edit.setFixedWidth(260)
        card_layout.addWidget(chk, 1)
        card_layout.addWidget(edit, 0)
        card_layout.addStretch()
        form_layout.addWidget(card)
        checkbox_list.append(chk)
        outname_edits.append(edit)
    scroll_area.setWidget(frame)
    return scroll_area, checkbox_list, outname_edits

def create_button_row(btn_generate, btn_quit):
    btn_row = QHBoxLayout()
    btn_row.addWidget(btn_generate)
    btn_row.addWidget(btn_quit)
    btn_row.addStretch()
    return btn_row

def create_progress_bar():
    progress = QProgressBar()
    progress.setRange(0, 100)
    progress.hide()
    return progress

def create_status_label():
    status_label = QLabel("Prêt à générer !")
    status_label.setObjectName("StatusLabel")
    status_label.setAlignment(Qt.AlignCenter)
    return status_label

# Optionnel : constantes si besoin dans d'autres fichiers
__all__ = [
    "LABEL_WIDTH", "VILLE_EDIT_WIDTH", "GEN_COORD_WIDTH", "COORD_LABEL_WIDTH", "MAPS_BTN_WIDTH",
    "create_file_row", "create_title_bar", "create_city_row", "create_graphics_scroll_area",
    "create_button_row", "create_progress_bar", "create_status_label"
]
