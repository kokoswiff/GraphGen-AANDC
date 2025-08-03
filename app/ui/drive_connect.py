import os
import threading
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget, QListWidgetItem, QMessageBox, QApplication
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon

from app.utils.utils import resource_path
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

CREDENTIALS_PATH = resource_path("ressources/drive/credentials.json")
SCOPES = [
    "https://www.googleapis.com/auth/drive.metadata.readonly",
    "https://www.googleapis.com/auth/spreadsheets"
]

class DriveConnectUI(QWidget):
    files_loaded = pyqtSignal(list)
    error_signal = pyqtSignal(str)
    user_email_signal = pyqtSignal(str)

    def __init__(self, parent_ui=None):
        super().__init__()
        self.setWindowTitle("Connexion Google Drive - GraphGen")
        self.setWindowIcon(QIcon(resource_path("ressources/icons/logo.ico")))
        self.setMinimumSize(1200, 850)
        self.resize(1300, 900)

        self.parent_ui = parent_ui

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(30, 20, 30, 15)

        title = QLabel("Connexion à Google Drive / Sheets")
        title.setAlignment(Qt.AlignCenter)
        title.setObjectName("MainMenuTitle")
        layout.addWidget(title)

        help_label = QLabel(
            "⚠️ <b>ATTENTION : Seuls les fichiers Google Sheets natifs sont pris en charge !</b><br>"
            "<b>Le fichier doit être au <u>format Google Sheets</u> (pas un Excel .xlsx ou .xls).</b><br>"
            "Si besoin, faites « Fichier → Enregistrer sous → Google Sheets ».<br><br>"
            "Si un fichier partagé n'apparaît pas, faites <i>Clic-droit → Organiser → Ajouter un raccourci</i> sur Google Drive.<br>"
            "Il doit être dans « Mon Drive » pour être accessible à l'application."
        )
        help_label.setWordWrap(True)
        help_label.setStyleSheet("font-size:13px;")
        layout.addWidget(help_label)

        self.status_label = QLabel("Non connecté. Cliquez sur « Se connecter à Google » ci-dessous.")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        self.user_label = QLabel("")
        self.user_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.user_label)

        # Label de chargement (spinner textuel)
        self.loading_label = QLabel("")
        self.loading_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.loading_label)

        btn_row_top = QHBoxLayout()
        btn_row_top.addStretch()
        self.btn_connect = QPushButton("🔑 Se connecter à Google")
        self.btn_connect.setObjectName("MainMenuButton")
        self.btn_connect.setFixedHeight(40)
        self.btn_connect.setMaximumWidth(250)
        self.btn_connect.clicked.connect(self.start_auth_thread)
        btn_row_top.addWidget(self.btn_connect)
        btn_row_top.addStretch()
        layout.addLayout(btn_row_top)

        self.files_label = QLabel("Fichiers Google Sheets trouvés :")
        self.files_label.setAlignment(Qt.AlignLeft)
        self.files_label.setVisible(False)
        layout.addWidget(self.files_label)

        self.files_list = QListWidget()
        self.files_list.setVisible(False)
        self.files_list.setMinimumHeight(250)
        layout.addWidget(self.files_list, stretch=2)

        btn_row_bottom = QHBoxLayout()
        btn_row_bottom.addStretch()
        self.btn_close = QPushButton("⬅️ Retour")
        self.btn_close.setFixedHeight(36)
        self.btn_close.setMaximumWidth(150)
        self.btn_close.clicked.connect(self.close)
        btn_row_bottom.addWidget(self.btn_close)
        layout.addLayout(btn_row_bottom)

        self.creds = None
        self.selected_file = None

        # ------- OVERLAY (voile semi-transparent) -------
        self.overlay = QWidget(self)
        self.overlay.setStyleSheet("background-color: rgba(50, 50, 50, 110);")
        self.overlay.hide()

        # Suivre le redimensionnement de la fenêtre
        self.installEventFilter(self)

        self.files_list.itemDoubleClicked.connect(self.select_file)

        self.files_loaded.connect(self.populate_files_list)
        self.error_signal.connect(self.show_error)
        self.user_email_signal.connect(self.set_user_email)

    def resizeEvent(self, event):
        self.overlay.resize(self.size())
        return super().resizeEvent(event)

    def show_overlay(self):
        self.overlay.raise_()
        self.overlay.show()
        QApplication.processEvents()

    def hide_overlay(self):
        self.overlay.hide()
        QApplication.processEvents()

    def set_status(self, msg, type="info"):
        color = {
            "info": "#22376a",
            "success": "#3bb273",
            "error": "#e35c64",
            "warning": "#e6b842"
        }.get(type, "#22376a")
        self.status_label.setText(f"<span style='color:{color};font-weight:bold'>{msg}</span>")

    def start_auth_thread(self):
        self.set_status("Démarrage de l’authentification...", "info")
        self.btn_connect.setEnabled(False)
        self.show_overlay()
        threading.Thread(target=self.connect_google, daemon=True).start()

    def connect_google(self):
        try:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
            self.creds = creds
            self.set_status("Connecté à Google. Récupération de l’utilisateur…", "success")
            self.btn_connect.setEnabled(True)
            self.get_user_info_and_list_files()
        except Exception as e:
            self.error_signal.emit(f"Erreur OAuth : {e}")
        finally:
            self.hide_overlay()

    def get_user_info_and_list_files(self):
        def thread_fn():
            try:
                service = build('drive', 'v3', credentials=self.creds)
                about = service.about().get(fields="user").execute()
                user_email = about["user"]["emailAddress"]
                self.user_email_signal.emit(user_email)
            except Exception:
                self.user_email_signal.emit("Impossible d’obtenir l’email de l’utilisateur.")
            self.list_sheets_files_threaded()
        threading.Thread(target=thread_fn, daemon=True).start()

    def list_sheets_files_threaded(self):
        def thread_fn():
            try:
                service = build('drive', 'v3', credentials=self.creds)
                results = service.files().list(
                    q="mimeType='application/vnd.google-apps.spreadsheet' and trashed=false",
                    pageSize=100,
                    fields="files(id, name, shortcutDetails, shared)",
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True
                ).execute()
                files = results.get('files', [])
                self.files_loaded.emit(files)
            except Exception as e:
                import traceback
                print(traceback.format_exc())
                self.error_signal.emit(f"Erreur lors de la récupération des fichiers : {e}")
            finally:
                self.hide_overlay()
        threading.Thread(target=thread_fn, daemon=True).start()

    def populate_files_list(self, files):
        self.files_list.clear()
        self.files_label.setVisible(True)
        self.files_list.setVisible(True)
        self.loading_label.setText("")  # Efface le chargement si présent
        self.files_list.setEnabled(True)
        self.btn_close.setEnabled(True)
        if not files:
            self.set_status("Aucun fichier Google Sheets trouvé.", "warning")
            return
        self.set_status(f"{len(files)} fichier(s) trouvés. Double-cliquez pour sélectionner.", "success")
        for f in files:
            label = f"{f.get('name', '')}  |  ID: {f.get('id', '')}"
            if "shortcutDetails" in f:
                label = "🔗 " + label
            if f.get("shared", False):
                label = "🤝 " + label
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, f["id"])
            self.files_list.addItem(item)

    def set_user_email(self, user_email):
        self.user_label.setText(f"Connecté en tant que : <b>{user_email}</b>")

    def show_error(self, msg):
        self.set_status(msg, "error")
        self.loading_label.setText("")
        self.hide_overlay()
        QMessageBox.critical(self, "Erreur", msg)

    def select_file(self, item):
        self.loading_label.setText("⏳ Chargement du fichier... Veuillez patienter.")
        self.files_list.setEnabled(False)
        self.btn_close.setEnabled(False)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.show_overlay()
        QApplication.processEvents()  # Force l'UI à se mettre à jour tout de suite
        file_id = item.data(Qt.UserRole)
        if self.parent_ui and hasattr(self.parent_ui, "on_drive_file_selected"):
            self.parent_ui.on_drive_file_selected(file_id, self.creds)
            self.parent_ui.activateWindow()
        QApplication.restoreOverrideCursor()
        self.hide_overlay()
        self.close()
