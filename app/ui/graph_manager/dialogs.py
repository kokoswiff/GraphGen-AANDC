# ui/dialogs.py

from PyQt5.QtWidgets import (
    QMessageBox, QFileDialog, QInputDialog, QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QWidget
)
from PyQt5.QtCore import Qt

def show_info(parent, title, message):
    """Affiche une boîte d'information."""
    dlg = QMessageBox(parent)
    dlg.setIcon(QMessageBox.Information)
    dlg.setWindowTitle(title)
    dlg.setText(message)
    dlg.setStandardButtons(QMessageBox.Ok)
    dlg.exec_()

def show_error(parent, title, message, details=None):
    """Affiche une boîte d'erreur avec détails optionnels."""
    dlg = QMessageBox(parent)
    dlg.setIcon(QMessageBox.Critical)
    dlg.setWindowTitle(title)
    dlg.setText(message)
    if details:
        dlg.setDetailedText(details)
    dlg.setStandardButtons(QMessageBox.Ok)
    dlg.exec_()

def show_warning(parent, title, message):
    """Affiche une boîte d'avertissement."""
    dlg = QMessageBox(parent)
    dlg.setIcon(QMessageBox.Warning)
    dlg.setWindowTitle(title)
    dlg.setText(message)
    dlg.setStandardButtons(QMessageBox.Ok)
    dlg.exec_()

def ask_confirm(parent, title, message):
    """Boîte de confirmation Oui/Non. Retourne True si Oui."""
    dlg = QMessageBox(parent)
    dlg.setIcon(QMessageBox.Question)
    dlg.setWindowTitle(title)
    dlg.setText(message)
    dlg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    dlg.setDefaultButton(QMessageBox.No)
    ret = dlg.exec_()
    return ret == QMessageBox.Yes

def ask_input(parent, title, label, default_text=""):
    """Boîte de saisie simple. Retourne (ok, text)."""
    text, ok = QInputDialog.getText(parent, title, label, text=default_text)
    return ok, text

def ask_open_file(parent, caption="Choisissez un fichier", file_filter="Tous les fichiers (*)"):
    """Dialogue d'ouverture de fichier. Retourne le chemin ou None."""
    fname, _ = QFileDialog.getOpenFileName(parent, caption, "", file_filter)
    return fname if fname else None

def ask_open_folder(parent, caption="Choisissez un dossier"):
    """Dialogue d'ouverture de dossier. Retourne le chemin ou None."""
    folder = QFileDialog.getExistingDirectory(parent, caption)
    return folder if folder else None

def show_custom_dialog(parent, title, message, buttons=("OK",), icon=QMessageBox.Information):
    """
    Boîte de dialogue personnalisée, bouton(s) à la carte.
    Retourne le texte du bouton cliqué.
    """
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.setModal(True)
    layout = QVBoxLayout()
    lbl = QLabel(message)
    lbl.setWordWrap(True)
    layout.addWidget(lbl)
    btn_layout = QHBoxLayout()
    btn_widgets = []
    for btxt in buttons:
        btn = QPushButton(btxt)
        btn.clicked.connect(lambda _, t=btxt: (dlg.done(buttons.index(t))))
        btn_layout.addWidget(btn)
        btn_widgets.append(btn)
    layout.addLayout(btn_layout)
    dlg.setLayout(layout)
    ret = dlg.exec_()
    return buttons[ret] if 0 <= ret < len(buttons) else None

# Si besoin d’un About dialog propre, tu peux le réutiliser
def show_about(parent, app_name="Générateur de Graphiques A AND C", app_version="1.0"):
    msg = (
        f"<b>{app_name}</b><br><br>"
        "Application de génération de graphiques statistiques à partir de fichiers Excel.<br>"
        "Développé par A & C — 2025.<br><br>"
        "<i>Merci d'utiliser notre outil !</i>"
    )
    show_info(parent, f"À propos de {app_name}", msg)

__all__ = [
    "show_info", "show_error", "show_warning", "ask_confirm", "ask_input",
    "ask_open_file", "ask_open_folder", "show_custom_dialog", "show_about"
]
