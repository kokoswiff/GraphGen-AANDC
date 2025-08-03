from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QLineEdit,
    QFileDialog, QMessageBox, QGroupBox, QApplication
)
from PyQt5.QtCore import Qt, QThread
from app.utils.utils import set_app_icon
from app.core.preferences import load_preferences
from app.core.provider.year_manager.local import LocalYearManagerProvider
from app.ui.year_manager.year_manager_worker import YearManagerWorker
from app.ui.data_entry.spinner_overlay import SpinnerOverlay  # <--- Assure-toi d'importer ton spinner

class YearManagerWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gestion Année Comptable - GraphGen A AND C")
        set_app_icon(self, "ressources/icons/logo.ico")
        self.setMinimumSize(900, 600)
        self._spinner = None  # Ajouté pour l'overlay central

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(40, 25, 40, 25)

        # --- TITRE PRINCIPAL ---
        title = QLabel("Gestion de l’Année Comptable")
        title.setObjectName("MainMenuTitle")
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        # --- BLOC 1 : SELECTION SOURCE + FICHIER ---
        source_group = QGroupBox("Sélection du fichier")
        source_group.setObjectName("FileGroupBox")
        source_layout = QHBoxLayout(source_group)

        source_layout.addWidget(QLabel("Source :"))
        self.source_combo = QComboBox()
        self.source_combo.setObjectName("FileRowCombo")
        self.source_combo.addItem("Excel local", "local")
        self.source_combo.addItem("Google Sheets (Drive)", "drive")
        prefs = load_preferences()
        mode = prefs.get("input_mode", "local")
        for i in range(self.source_combo.count()):
            if self.source_combo.itemData(i) == mode:
                self.source_combo.setCurrentIndex(i)
                break
        source_layout.addWidget(self.source_combo)
        source_layout.addSpacing(20)

        source_layout.addWidget(QLabel("Fichier :"))
        self.input_file = QLineEdit()
        self.input_file.setObjectName("FileRowLineEdit")
        self.input_file.setReadOnly(True)
        source_layout.addWidget(self.input_file)

        self.btn_browse = QPushButton("📂 Parcourir")
        self.btn_browse.setObjectName("FileRowButton")
        self.btn_browse.clicked.connect(self.choose_file)
        source_layout.addWidget(self.btn_browse)

        self.btn_drive = QPushButton("🔗 Sheets Drive")
        self.btn_drive.setObjectName("FileRowButton")
        self.btn_drive.clicked.connect(self.open_drive_connect)
        self.btn_drive.setVisible(False)
        source_layout.addWidget(self.btn_drive)

        self.btn_clear = QPushButton("❌ Effacer")
        self.btn_clear.setObjectName("FileRowButton")
        self.btn_clear.clicked.connect(self.clear_file)
        source_layout.addWidget(self.btn_clear)

        main_layout.addWidget(source_group)

        # --- BLOC 2 : INFOS & NOUVELLE ANNEE ---
        info_group = QGroupBox("Informations année")
        info_group.setObjectName("InfoGroupBox")
        info_layout = QHBoxLayout(info_group)

        self.label_annee_actuelle = QLabel("Année actuelle : -")
        self.label_annee_actuelle.setObjectName("InfoLabel")
        info_layout.addWidget(self.label_annee_actuelle)
        info_layout.addSpacing(20)

        self.label_nb_jours = QLabel("Nombre de jours : -")
        self.label_nb_jours.setObjectName("InfoLabel")
        info_layout.addWidget(self.label_nb_jours)
        info_layout.addSpacing(20)

        info_layout.addWidget(QLabel("Nouvelle année :"))
        self.input_year = QLineEdit()
        self.input_year.setObjectName("InfoLineEdit")
        self.input_year.setPlaceholderText("ex : 2026")
        info_layout.addWidget(self.input_year)
        info_layout.addStretch()

        main_layout.addWidget(info_group)

        # --- BLOC 3 : Alerte et Actions ---
        alert_label = QLabel(
            "<b>⚠️ ATTENTION :</b> Cette opération efface <u>définitivement</u> toutes les données du fichier sélectionné.<br>"
            "Il est fortement recommandé de <u>créer une copie</u> avant toute modification.<br>"
            "<i>Vous pouvez choisir n’importe quelle année, même en sautant des années.</i>"
        )
        alert_label.setWordWrap(True)
        alert_label.setObjectName("WarningLabel")
        main_layout.addWidget(alert_label)

        action_layout = QHBoxLayout()
        action_layout.addStretch()

        self.btn_delete = QPushButton("🗑️ Effacer données actuelles")
        self.btn_delete.setObjectName("YearActionButton")
        self.btn_delete.clicked.connect(self.on_effacer)
        action_layout.addWidget(self.btn_delete)

        action_layout.addSpacing(40)

        self.btn_reset_year = QPushButton("📅 Réinitialiser pour l'année choisie")
        self.btn_reset_year.setObjectName("YearActionButton")
        self.btn_reset_year.clicked.connect(self.on_reset_to_year)
        action_layout.addWidget(self.btn_reset_year)

        action_layout.addSpacing(40)

        self.btn_restore_bak = QPushButton("🕑 Restaurer depuis backup (.bak)")
        self.btn_restore_bak.setObjectName("YearActionButton")
        self.btn_restore_bak.clicked.connect(self.on_restore_bak)
        action_layout.addWidget(self.btn_restore_bak)

        action_layout.addStretch()
        main_layout.addLayout(action_layout)

        # --- Message d'aide contextuelle ---
        self.help_label = QLabel("")
        self.help_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.help_label)

        main_layout.addStretch()

        # --- Retour menu ---
        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()
        self.btn_menu = QPushButton("⬅️ Retour menu")
        self.btn_menu.setObjectName("YearActionButton")
        self.btn_menu.clicked.connect(self.return_to_menu)
        bottom_layout.addWidget(self.btn_menu)
        main_layout.addLayout(bottom_layout)

        # --- Données spécifiques drive ---
        self.drive_sheet_id = None
        self.drive_creds = None

        # --- Init connections ---
        self.source_combo.currentIndexChanged.connect(self.on_source_changed)
        self.on_source_changed(self.source_combo.currentIndex())

    # --- Spinner Overlay UX ---
    def _show_spinner(self, message="Chargement…"):
        # PATCH : s'assure que la fenêtre est large avant de show le spinner
        if self.width() < 520:
            self.resize(900, max(600, self.height()))
            QApplication.processEvents()
        mainwin = self.window() if hasattr(self, 'window') else self
        if self._spinner is None or self._spinner.parent() != mainwin:
            self._spinner = SpinnerOverlay(mainwin)
        self._spinner.label.setText(message)
        self._spinner.show_in_center(mainwin)
        self._spinner.raise_()
        QApplication.processEvents()
        QApplication.setOverrideCursor(Qt.WaitCursor)

    def _hide_spinner(self):
        if self._spinner is not None:
            self._spinner.hide()
        QApplication.restoreOverrideCursor()

    # --- Worker + threading ---
    def launch_worker(self, action, year=None, bak_file=None):
        file = self.input_file.text().strip()
        if not file and action != "restore_bak":
            QMessageBox.warning(self, "Fichier manquant", "Merci de sélectionner un fichier.")
            return

        provider = LocalYearManagerProvider(file)
        self.thread = QThread()
        self.worker = YearManagerWorker(provider, action, file, year, bak_file)
        self.worker.moveToThread(self.thread)

        self.worker.finished.connect(self.on_worker_finished)
        self.worker.error.connect(self.on_worker_error)
        self.worker.info.connect(self.on_worker_info)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.error.connect(self.thread.quit)
        self.worker.error.connect(self.worker.deleteLater)

        self.thread.start()
        self._show_spinner("Chargement…")
        self.setEnabled(False)

    def on_worker_finished(self, message):
        self.setEnabled(True)
        self._hide_spinner()
        self.help_label.setText(message)

    def on_worker_error(self, message):
        self.setEnabled(True)
        self._hide_spinner()
        QMessageBox.critical(self, "Erreur", message)
        self.help_label.setText(message)

    def on_worker_info(self, infos):
        self.label_annee_actuelle.setText(f"Année actuelle : {infos.get('annee', '-')}")
        self.label_nb_jours.setText(f"Nombre de jours : {infos.get('nb_jours', '-')}")

    def on_source_changed(self, idx):
        mode = self.source_combo.currentData()
        self.input_file.setText("")
        self.btn_drive.setVisible(mode == "drive")
        self.btn_browse.setVisible(mode == "local")
        self.drive_sheet_id = None
        self.drive_creds = None
        self.label_annee_actuelle.setText("Année actuelle : -")
        self.label_nb_jours.setText("Nombre de jours : -")
        self.input_year.setText("")

    def choose_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, "Choisissez le fichier Excel", "", "Excel (*.xlsx *.xls)")
        if fname:
            self.input_file.setText(fname)
            self.launch_worker("infos")

    def open_drive_connect(self):
        from app.ui.drive_connect import DriveConnectUI
        self.drive_connect_ui = DriveConnectUI(parent_ui=self)
        self.drive_connect_ui.show()

    def clear_file(self):
        self.input_file.setText("")
        self.drive_sheet_id = None
        self.drive_creds = None
        self.label_annee_actuelle.setText("Année actuelle : -")
        self.label_nb_jours.setText("Nombre de jours : -")
        self.input_year.setText("")

    def on_effacer(self):
        file = self.input_file.text().strip()
        if not file and not self.drive_sheet_id:
            QMessageBox.warning(self, "Fichier manquant", "Merci de sélectionner un fichier ou Google Sheets.")
            return
        reply = QMessageBox.question(
            self, "Confirmation",
            "Voulez-vous VRAIMENT effacer toutes les données de ce fichier/feuille ?\nCette action est irréversible.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.launch_worker("erase")

    def on_reset_to_year(self):
        file = self.input_file.text().strip()
        year = self.input_year.text().strip()
        if not file and not self.drive_sheet_id:
            QMessageBox.warning(self, "Fichier manquant", "Merci de sélectionner un fichier ou Google Sheets.")
            return
        if not (year.isdigit() and len(year) == 4):
            QMessageBox.warning(self, "Année invalide", "Veuillez entrer une année valide (ex : 2026).")
            return
        reply = QMessageBox.question(
            self, "Confirmation",
            f"Cette opération va effacer toutes les données et initialiser le fichier pour l’année {year}.\nVoulez-vous continuer ?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.launch_worker("reset", int(year))

    def on_restore_bak(self):
        excel_file = self.input_file.text().strip()
        if not excel_file:
            QMessageBox.warning(self, "Fichier manquant", "Merci de sélectionner un fichier.")
            return

        bak_file, _ = QFileDialog.getOpenFileName(self, "Choisissez le fichier backup .bak", "", "Backup (*.bak)")
        if not bak_file:
            return

        reply = QMessageBox.question(
            self, "Confirmation restauration",
            "Voulez-vous vraiment restaurer le fichier Excel depuis le backup sélectionné ?\nLe fichier courant sera remplacé.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.launch_worker("restore_bak", bak_file=bak_file)

    def return_to_menu(self):
        from app.ui.menu_accueil import MenuAccueil
        self.menu = MenuAccueil()
        self.menu.show()
        self.close()
