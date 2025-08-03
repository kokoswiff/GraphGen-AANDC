import sys
import os
import json
import traceback
import webbrowser
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QLineEdit, QPushButton, QLabel, QCheckBox, QFileDialog,
    QComboBox, QHBoxLayout, QSpacerItem, QSizePolicy
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon

from app.core.provider.graph_manager.main_dashboard import generate_graphs
from app.core.provider.graph_manager.graph_list import GRAPH_LIST
from app.core.provider.graph_manager.local import LocalGraphManagerProvider
from app.core.provider.graph_manager.drive import DriveGraphManagerProvider
from app.core.provider.graph_manager.postgres import PostgresGraphManagerProvider  # <-- SQL
from app.utils import sanitize_filename
from app.core.preferences import save_preferences, load_preferences
from app.utils.geo_utils import geocode_city
from app.utils.utils import resource_path, set_app_icon

from app.ui.graph_manager.widgets import (
    create_title_bar, create_city_row, create_file_row,
    create_graphics_scroll_area, create_button_row, create_progress_bar
)
from app.ui.graph_manager.status_bar import StatusBar

def get_pg_url_from_config():
    config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../config/config.json"))
    with open(config_path, "r", encoding="utf-8") as f:
        conf = json.load(f)
    return conf.get("postgres_url", "")

class GraphGenUI(QMainWindow):
    def __init__(self):
        super().__init__()
        set_app_icon(self, "ressources/icons/logo.ico")
        self.setWindowTitle("Générateur de Graphiques A AND C")
        self.resize(1080, 820)
        self.setMinimumSize(800, 600)
        self.label_to_key = {display: key for display, key, _ in GRAPH_LIST}
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(14)
        layout.setContentsMargins(25, 15, 25, 15)
        layout.addLayout(create_title_bar("📊 Générateur de Graphiques A AND C"))
        prefs = load_preferences()
        preferred_mode = prefs.get("input_mode", "local")
        self.input_mode = preferred_mode
        header_row = QHBoxLayout()
        self.source_combo = QComboBox()
        self.source_combo.addItem("Excel local", "local")
        self.source_combo.addItem("Google Sheets (Drive)", "drive")
        self.source_combo.addItem("Base PostgreSQL", "postgres")
        for i in range(self.source_combo.count()):
            if self.source_combo.itemData(i) == preferred_mode:
                self.source_combo.setCurrentIndex(i)
                break
        self.source_combo.currentIndexChanged.connect(self.on_source_changed)
        header_row.addWidget(QLabel("Source des données :"))
        header_row.addWidget(self.source_combo)
        header_row.addSpacerItem(QSpacerItem(15, 20, QSizePolicy.Expanding))
        layout.addLayout(header_row)

        # Affichage info PostgreSQL
        self.pg_info_label = QLabel()
        self.pg_info_label.setVisible(False)
        self.pg_info_label.setStyleSheet("color: #909090; font-style: italic; font-size: 13px;")
        self.pg_info_label.setToolTip("Connexion automatique à la base PostgreSQL distante (préconfigurée dans config.json, non éditable ici).")
        layout.addWidget(self.pg_info_label)

        self.city_edit = QLineEdit()
        self.city_edit.setPlaceholderText("Entrez la ville (ex : Paris, Lyon, La Clusaz...)")
        self.city_edit.setFixedWidth(210)
        self.city_edit.textChanged.connect(self.on_city_changed)
        self.btn_geo = QPushButton("🌐 Générer coordonnées")
        self.btn_geo.setFixedWidth(230)
        self.btn_geo.clicked.connect(self.on_generate_coords)
        self.coord_label = QLabel("")
        self.coord_label.setFixedWidth(160)
        self.coord_label.setAlignment(Qt.AlignLeft)
        self.btn_maps = QPushButton("Maps")
        self.btn_maps.setFixedWidth(90)
        self.btn_maps.clicked.connect(self.open_maps)
        self.btn_maps.setEnabled(False)
        layout.addLayout(create_city_row(self.city_edit, self.btn_geo, self.coord_label, self.btn_maps))

        # ----------- Zone Excel source et boutons à masquer si SQL ----------- #
        self.edit_file = QLineEdit()
        self.edit_file.setReadOnly(True)
        self.edit_file.textChanged.connect(self.validate_inputs)
        self.btn_browse = QPushButton("📂 Parcourir")
        self.btn_browse.setMinimumWidth(120)
        self.btn_browse.setMaximumWidth(160)
        self.btn_browse.clicked.connect(self.choose_file)
        self.btn_clear = QPushButton("❌ Supprimer")
        self.btn_clear.setMinimumWidth(100)
        self.btn_clear.setMaximumWidth(160)
        self.btn_clear.clicked.connect(self.clear_excel_file)
        self.btn_choose_drive = QPushButton("🔗 Choisir un fichier Google Sheets")
        self.btn_choose_drive.setVisible(False)
        self.btn_choose_drive.clicked.connect(self.open_drive_connect)
        # Ajoute un QHBoxLayout pour pouvoir masquer tout d'un coup si besoin
        self.row_excel_file = QHBoxLayout()
        self.row_excel_lbl = QLabel("Fichier Excel source :")
        self.row_excel_lbl.setFixedWidth(230)
        self.row_excel_file.addWidget(self.row_excel_lbl, 0)
        self.row_excel_file.addWidget(self.edit_file, 1)
        self.row_excel_file.addWidget(self.btn_browse, 0)
        self.row_excel_file.addWidget(self.btn_choose_drive, 0)
        self.row_excel_file.addWidget(self.btn_clear, 0)
        layout.addLayout(self.row_excel_file)
        # --------------------------------------------------------------- #

        self.edit_outdir = QLineEdit()
        self.edit_outdir.setReadOnly(True)
        self.edit_outdir.textChanged.connect(self.validate_inputs)
        layout.addLayout(create_file_row("Dossier de sortie :", self.edit_outdir, self.choose_outdir, self.clear_outdir))
        self.chk_all = QCheckBox("Tout sélectionner / désélectionner")
        self.chk_all.clicked.connect(self._on_chk_all_clicked)
        title_graphs = QLabel("Sélection des graphiques à générer :")
        title_graphs.setObjectName("SubTitle")
        graph_row = QHBoxLayout()
        graph_row.addWidget(title_graphs)
        graph_row.addWidget(self.chk_all)
        graph_row.addSpacerItem(QSpacerItem(25, 20, QSizePolicy.Expanding))
        layout.addLayout(graph_row)
        self.scroll_area, self.checkbox_list, self.outname_edits = create_graphics_scroll_area(GRAPH_LIST, self._on_graph_chk_changed)
        layout.addWidget(self.scroll_area, 1)
        self.btn_generate = QPushButton("🚀 Générer les graphiques")
        self.btn_generate.setMinimumWidth(200)
        self.btn_generate.clicked.connect(self.run_generation)
        self.btn_generate.setDefault(True)
        self.btn_menu = QPushButton("⬅️ Retour menu")
        self.btn_menu.setMinimumWidth(150)
        self.btn_menu.clicked.connect(self.return_to_menu)
        layout.addLayout(create_button_row(self.btn_generate, self.btn_menu))
        self.progress = create_progress_bar()
        layout.addWidget(self.progress)
        self.status_bar = StatusBar()
        layout.addWidget(self.status_bar)
        self.status_bar.set_status("Prêt à générer !", "default")
        self.drive_sheet_id = None
        self.drive_creds = None
        self.validate_inputs()
        self._restore_user_prefs_and_sync_chk_all()
        self.edit_outdir.textChanged.connect(self.save_user_prefs)
        self.city_edit.textChanged.connect(self.save_user_prefs)
        for chk in self.checkbox_list:
            chk.stateChanged.connect(self.save_user_prefs)
        for edit in self.outname_edits:
            edit.textChanged.connect(self.save_user_prefs)
        self.last_lat = None
        self.last_lon = None
        self.coords_ready = False
        self._restore_coords_from_prefs()

    def on_source_changed(self, idx):
        mode = self.source_combo.currentData()
        self.input_mode = mode
        prefs = load_preferences()
        prefs["input_mode"] = mode
        save_preferences(prefs)
        if mode == "local":
            # Réaffiche tout
            self.row_excel_lbl.setVisible(True)
            self.edit_file.setVisible(True)
            self.btn_browse.setVisible(True)
            self.btn_choose_drive.setVisible(False)
            self.btn_clear.setVisible(True)
            self.edit_file.setReadOnly(True)
            self.edit_file.setPlaceholderText("Sélectionnez un fichier Excel local")
            self.edit_file.setText("")
            self.btn_browse.setEnabled(True)
            self.drive_sheet_id = None
            self.drive_creds = None
            self.pg_info_label.setVisible(False)
        elif mode == "drive":
            self.row_excel_lbl.setVisible(True)
            self.edit_file.setVisible(True)
            self.btn_browse.setVisible(False)
            self.btn_choose_drive.setVisible(True)
            self.btn_clear.setVisible(True)
            self.edit_file.setReadOnly(True)
            self.edit_file.setPlaceholderText("ID Google Sheets (auto après sélection)")
            self.edit_file.setText("")
            self.drive_sheet_id = None
            self.drive_creds = None
            self.pg_info_label.setVisible(False)
        elif mode == "postgres":
            # Masque tout
            self.row_excel_lbl.setVisible(False)
            self.edit_file.setVisible(False)
            self.btn_browse.setVisible(False)
            self.btn_choose_drive.setVisible(False)
            self.btn_clear.setVisible(False)
            self.pg_info_label.setVisible(True)
            pg_url = get_pg_url_from_config()
            import re
            match = re.match(r"(postgresql://)([^:@]+):([^@]+)@([^:/]+)(:[0-9]+)?/([^?]+)", pg_url)
            if match:
                host = match.group(4)
                port = match.group(5) or ""
                db = match.group(6)
                display = f"Connexion PostgreSQL : postgresql://******@{host}{port}/{db}"
            else:
                display = "Connexion PostgreSQL configurée"
            self.pg_info_label.setText(display)

    def open_drive_connect(self):
        from app.ui.drive_connect import DriveConnectUI
        self.drive_connect_ui = DriveConnectUI(parent_ui=self)
        self.drive_connect_ui.show()

    def on_drive_file_selected(self, file_id, creds):
        self.drive_sheet_id = file_id
        self.drive_creds = creds
        self.edit_file.setText(file_id)
        self.activateWindow()
        self.raise_()

    def choose_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, "Choisissez le fichier Excel", "", "Excel (*.xlsx *.xls)")
        if fname:
            self.edit_file.setText(fname)

    def clear_excel_file(self):
        self.edit_file.setText("")
        self.drive_sheet_id = None
        self.drive_creds = None

    def choose_outdir(self):
        dir = QFileDialog.getExistingDirectory(self, "Choisissez le dossier de sortie")
        if dir:
            self.edit_outdir.setText(dir)

    def clear_outdir(self):
        self.edit_outdir.setText("")

    def on_city_changed(self):
        self.coords_ready = False
        self.coord_label.setText("")
        self.coord_label.setStyleSheet("")
        self.last_lat, self.last_lon = None, None
        self.btn_maps.setEnabled(False)

    def on_generate_coords(self):
        ville = self.city_edit.text().strip()
        if not ville:
            self.coord_label.setText("Ville vide.")
            self.coord_label.setStyleSheet("color: #E35C64;")
            self.last_lat, self.last_lon = None, None
            self.btn_maps.setEnabled(False)
            self.coords_ready = False
            self._save_coords_to_prefs(None, None)
            return
        try:
            lat, lon = geocode_city(ville)
            self.coord_label.setText(f"Lat: {lat:.5f} / Lon: {lon:.5f}")
            self.coord_label.setStyleSheet("color: #3BB273;")
            self.last_lat, self.last_lon = lat, lon
            self.btn_maps.setEnabled(True)
            self.coords_ready = True
            self._save_coords_to_prefs(lat, lon)
        except Exception as e:
            self.coord_label.setText(str(e))
            self.coord_label.setStyleSheet("color: #E35C64;")
            self.last_lat, self.last_lon = None, None
            self.btn_maps.setEnabled(False)
            self.coords_ready = False
            self._save_coords_to_prefs(None, None)

    def _save_coords_to_prefs(self, lat, lon):
        prefs = load_preferences()
        city = self.city_edit.text().strip()
        if lat is not None and lon is not None:
            prefs["last_lat"] = lat
            prefs["last_lon"] = lon
            prefs["city_name"] = city
        else:
            prefs["last_lat"] = None
            prefs["last_lon"] = None
        save_preferences(prefs)

    def open_maps(self):
        if self.last_lat is not None and self.last_lon is not None:
            url = f"https://www.google.com/maps/search/?api=1&query={self.last_lat},{self.last_lon}"
            webbrowser.open(url)

    def return_to_menu(self):
        from app.ui.menu_accueil import MenuAccueil
        self.menu = MenuAccueil()
        self.menu.show()
        self.close()
        QApplication.instance()._menu = self.menu

    def _restore_coords_from_prefs(self):
        prefs = load_preferences()
        city = prefs.get("city_name", "").strip()
        lat = prefs.get("last_lat")
        lon = prefs.get("last_lon")
        if city and lat is not None and lon is not None and self.city_edit.text().strip() == city:
            try:
                latf, lonf = float(lat), float(lon)
                self.last_lat = latf
                self.last_lon = lonf
                self.coord_label.setText(f"Lat: {latf:.5f} / Lon: {lonf:.5f}")
                self.coord_label.setStyleSheet("color: #3BB273;")
                self.btn_maps.setEnabled(True)
                self.coords_ready = True
            except Exception:
                pass
        else:
            self.coords_ready = False
            self.last_lat, self.last_lon = None, None
            self.coord_label.setText("")
            self.coord_label.setStyleSheet("")
            self.btn_maps.setEnabled(False)

    def _restore_user_prefs_and_sync_chk_all(self):
        self.load_user_prefs()
        self._sync_chk_all_state()

    def _on_graph_chk_changed(self, state):
        self._sync_chk_all_state()

    def _on_chk_all_clicked(self, checked):
        all_checked = all(chk.isChecked() for chk in self.checkbox_list)
        new_state = not all_checked
        for chk in self.checkbox_list:
            chk.blockSignals(True)
            chk.setChecked(new_state)
            chk.blockSignals(False)
        self._sync_chk_all_state()
        self.save_user_prefs()

    def _sync_chk_all_state(self):
        nb_checked = sum(1 for chk in self.checkbox_list if chk.isChecked())
        nb_total = len(self.checkbox_list)
        self.chk_all.blockSignals(True)
        if nb_checked == nb_total and nb_total != 0:
            self.chk_all.setCheckState(Qt.Checked)
        elif nb_checked == 0:
            self.chk_all.setCheckState(Qt.Unchecked)
        else:
            self.chk_all.setCheckState(Qt.PartiallyChecked)
        self.chk_all.blockSignals(False)

    def load_user_prefs(self):
        prefs = load_preferences()
        if prefs.get("outdir"):
            self.edit_outdir.setText(prefs["outdir"])
        if "city_name" in prefs:
            self.city_edit.setText(prefs["city_name"])
        if "selected_graphs" in prefs:
            for chk in self.checkbox_list:
                chk.setChecked(chk.text() in prefs["selected_graphs"])
        if "outnames" in prefs:
            for name_edit, val in zip(self.outname_edits, prefs["outnames"]):
                name_edit.setText(val)

    def save_user_prefs(self):
        prefs = {
            "outdir": self.edit_outdir.text(),
            "city_name": self.city_edit.text(),
            "selected_graphs": [chk.text() for chk in self.checkbox_list if chk.isChecked()],
            "outnames": [edit.text() for edit in self.outname_edits],
            "last_lat": self.last_lat,
            "last_lon": self.last_lon,
            "input_mode": self.input_mode,
        }
        save_preferences(prefs)

    def validate_inputs(self):
        excel_path = self.edit_file.text()
        outdir = self.edit_outdir.text()
        if self.input_mode == "local":
            if os.path.isfile(excel_path) and excel_path.lower().endswith(('.xls', '.xlsx')):
                self.edit_file.setStyleSheet("border: 2.3px solid #3BE273;")
            elif excel_path:
                self.edit_file.setStyleSheet("border: 2.3px solid #E35C64;")
            else:
                self.edit_file.setStyleSheet("border: 1.2px solid #404662;")
        elif self.input_mode == "drive":
            if excel_path:
                self.edit_file.setStyleSheet("border: 2.3px solid #3BE273;")
            else:
                self.edit_file.setStyleSheet("border: 1.2px solid #404662;")
        if os.path.isdir(outdir):
            self.edit_outdir.setStyleSheet("border: 2.3px solid #3BE273;")
        elif outdir:
            self.edit_outdir.setStyleSheet("border: 2.3px solid #E35C64;")
        else:
            self.edit_outdir.setStyleSheet("border: 1.2px solid #404662;")

    def run_generation(self):
        excel_path = self.edit_file.text()
        outdir = self.edit_outdir.text()
        city_name = self.city_edit.text().strip()
        selected_graphs = []
        outnames = []
        if not self.coords_ready:
            self.status_bar.set_status("Merci de cliquer sur « Générer coordonnées » avant de générer les graphiques.", "error")
            return
        if not city_name:
            self.status_bar.set_status("Merci d’indiquer une ville.", "error")
            return
        lat, lon = self.last_lat, self.last_lon
        if lat is None or lon is None:
            self.status_bar.set_status("Coordonnées invalides ou non trouvées pour cette ville.", "error")
            return
        for chk, edit in zip(self.checkbox_list, self.outname_edits):
            if chk.isChecked():
                filename = edit.text().strip()
                filename = sanitize_filename(filename)
                if not filename.endswith('.html'):
                    filename += '.html'
                graph_label = chk.text()
                graph_key = self.label_to_key[graph_label]
                selected_graphs.append(graph_key)
                outnames.append(filename)
        if not outdir or not os.path.isdir(outdir):
            self.status_bar.set_status("Dossier de sortie invalide !", "error")
            return
        if not selected_graphs:
            self.status_bar.set_status("Aucun graphique sélectionné !", "warning")
            return
        if self.input_mode == "local" and not os.path.isfile(excel_path):
            self.status_bar.set_status("Fichier Excel invalide !", "error")
            return
        if self.input_mode == "drive" and not self.drive_sheet_id:
            self.status_bar.set_status("Merci de sélectionner un fichier Sheets sur Drive.", "error")
            return
        if self.input_mode == "postgres":
            pg_url = get_pg_url_from_config()
            if not pg_url or not pg_url.startswith("postgresql://"):
                self.status_bar.set_status("URL PostgreSQL invalide en config !", "error")
                return
            provider = PostgresGraphManagerProvider(conn_str=pg_url)
        elif self.input_mode == "local":
            provider = LocalGraphManagerProvider(excel_file=excel_path)
        else:
            provider = DriveGraphManagerProvider(
                sheet_id=self.drive_sheet_id,
                credentials=self.drive_creds
            )
        self.progress.setValue(0)
        self.progress.show()
        self.status_bar.set_status("Génération en cours...", "info")
        QApplication.processEvents()
        try:
            def progress(value, total):
                percent = int(value / total * 100)
                self.progress.setValue(percent)
                QApplication.processEvents()
            generate_graphs(
                provider=provider,
                outdir=outdir,
                graphs_selected=selected_graphs,
                outnames=outnames,
                progress=progress,
                lat=lat,
                lon=lon,
            )
            self.progress.hide()
            self.status_bar.set_status("Graphiques générés avec succès !", "success")
        except Exception as e:
            self.progress.hide()
            print("\n" + "="*28)
            print("Erreur pendant la génération des graphiques :")
            traceback.print_exc()
            print("="*28 + "\n")
            msg = str(e)
            if "Colonne essentielle absente" in msg:
                parts = msg.split("absente : ")
                if len(parts) == 2:
                    col = parts[1].split(".")[0].strip()
                    self.status_bar.set_status(f"Fichier Excel incomplet : colonne <b>{col}</b> manquante.", "error")
                else:
                    self.status_bar.set_status("Fichier Excel incomplet ou format non conforme.", "error")
            elif ("No sheet named" in msg or "Worksheet named" in msg):
                self.status_bar.set_status("L'onglet <b>Données</b> est absent dans l'Excel.", "error")
            elif "File is not a zip file" in msg or "not an xls" in msg or "not an Excel" in msg:
                self.status_bar.set_status("Le fichier sélectionné n'est pas un Excel valide (xlsx/xls).", "error")
            elif "Permission denied" in msg:
                self.status_bar.set_status("Permission refusée pour écrire dans le dossier de sortie.", "error")
            elif "No such file or directory" in msg:
                self.status_bar.set_status("Erreur d'accès fichier/dossier. Chemin invalide ou non accessible.", "error")
            else:
                errtype = type(e).__name__
                shortmsg = msg.strip().split("\n")[0]
                if len(shortmsg) > 120:
                    shortmsg = shortmsg[:120] + "…"
                self.status_bar.set_status(f"Erreur technique ({errtype}) : {shortmsg}", "error")
