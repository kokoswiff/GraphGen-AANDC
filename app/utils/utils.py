import os
import re
import sys
from PyQt5.QtWidgets import qApp
from PyQt5.QtGui import QIcon

# ====== Utilitaires fichiers et système ======

def sanitize_filename(filename):
    return re.sub(r'[\\/]+', '_', filename)

def open_folder_explorer(path):
    """Ouvre le dossier dans l’explorateur natif (Windows/Mac/Linux)."""
    if not os.path.isdir(path):
        return False
    try:
        if os.name == 'nt':
            os.startfile(path)
        elif sys.platform == 'darwin':
            os.system(f'open "{path}"')
        else:
            os.system(f'xdg-open "{path}"')
        return True
    except Exception:
        return False

def resource_path(relative_path):
    """
    Retourne le chemin absolu d'une ressource présente dans /app,
    compatible avec PyInstaller (bundle) et exécution normale.
    """
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
        app_dir = os.path.join(base_path, "app")
    else:
        current = os.path.abspath(os.path.dirname(__file__))
        for _ in range(3):
            if os.path.isdir(os.path.join(current, "app")):
                break
            current = os.path.dirname(current)
        app_dir = os.path.join(current, "app")
    abs_path = os.path.join(app_dir, relative_path)
    if os.path.exists(abs_path):
        return abs_path
    # Fallback
    alt_path = os.path.join(current, relative_path)
    if os.path.exists(alt_path):
        return alt_path
    return abs_path

def set_app_icon(window, icon_name="ressources/icons/logo.ico"):
    """
    Applique l'icône de l'application à une fenêtre Qt.
    Par défaut, cherche 'app/ressources/icons/logo.ico'.
    """
    icon_path = resource_path(icon_name)
    if not os.path.exists(icon_path):
        print(f"[WARN] Icône introuvable : {icon_path}")
    window.setWindowIcon(QIcon(icon_path))

# ====== THEMES / QSS ======

THEME_DIR = resource_path("ressources/themes")
BASE_QSS = "base.qss"
THEMES = [
    ("Sombre Classique (Bleu nuit)", "theme1.qss"),
    ("Aqua Tech Cyan/Glass", "theme2.qss"),
    ("Green Matrix Night", "theme3.qss"),
    ("Sunset Peach Glow", "theme4.qss"),
    ("Monochrome Silver", "theme5.qss"),
    ("Rose Quartz", "theme6.qss"),
    ("Mint Summer", "theme7.qss"),
    ("Lavender Dream", "theme8.qss"),
    ("Midnight Steel", "theme9.qss"),
    ("Platinum Slate", "theme10.qss"),
    ("Copper Night", "theme11.qss"),
    ("Deep Blue Executive", "theme12.qss"),
    ("Graphite Minimal", "theme13.qss"),
    ("Deep Forest", "theme14.qss"),
    ("Graphite Blue", "theme15.qss"),
    ("Red Velvet Elegance", "theme16.qss"),
    ("Crème Latte Gold", "theme17.qss"),
    ("Teal Gold Executive", "theme18.qss"),
    ("Espresso Luxe", "theme19.qss"),
    ("Sable Indigo", "theme20.qss"),
    ("Alpine Mist", "theme21.qss"),
    ("Terracotta Slate", "theme22.qss"),
    ("Royal Indigo", "theme23.qss"),
    ("Soft Pastel Coral", "theme24.qss"),
    ("Cyberpunk Neon", "theme25.qss"),
    ("Papyrus Ancient", "theme26.qss"),
    ("Rainbow Pride", "theme27.qss"),
    ("Minimal Flat White", "theme28.qss"),
    ("Retro 80s", "theme29.qss"),
    ("Space Aurora", "theme30.qss"),
    ("Corporate Navy", "theme31.qss"),
    ("Slate Onyx", "theme32.qss"),
    ("Silver Frost Executive", "theme33.qss"),
    ("Graphite Green Executive", "theme34.qss"),
    ("Legal Midnight", "theme35.qss"),
]

def apply_theme_by_index(idx):
    """Applique le thème choisi à toute l’application Qt."""
    try:
        qss = ""
        base_path = os.path.join(THEME_DIR, BASE_QSS)
        theme_path = os.path.join(THEME_DIR, THEMES[idx][1])
        with open(base_path, "r", encoding="utf-8") as f:
            qss += f.read()
        with open(theme_path, "r", encoding="utf-8") as f:
            qss += "\n" + f.read()
        qApp.setStyleSheet(qss)
    except Exception as e:
        print("Erreur chargement QSS :", e)

# ====== UI : masque Euro sur QLineEdit ======

def format_euro(val):
    """Affiche la valeur formatée avec € si val est numérique."""
    try:
        num = float(str(val).replace('€', '').replace(',', '.').strip())
        return f"{num:,.2f} €"
    except Exception:
        return str(val)

def strip_euro(text):
    """Retire € et espaces pour reparser une entrée utilisateur."""
    return text.replace('€', '').replace(' ', '').replace(',', '.').strip()

def set_readonly_euro(qlineedit, value):
    qlineedit.setText(format_euro(value))

def set_editable_euro(qlineedit, value):
    if qlineedit.isReadOnly():
        qlineedit.setText(format_euro(value))
    else:
        qlineedit.setText(f"{value:.2f}")

def attach_euro_behavior(qlineedit):
    orig_focusOut = qlineedit.focusOutEvent
    orig_focusIn = qlineedit.focusInEvent

    def on_focus_out(event):
        try:
            text = qlineedit.text()
            num = float(strip_euro(text)) if text else 0.0
            qlineedit.setText(format_euro(num))
        except Exception:
            pass
        orig_focusOut(event)

    def on_focus_in(event):
        try:
            text = qlineedit.text()
            if '€' in text:
                qlineedit.setText(strip_euro(text))
        except Exception:
            pass
        orig_focusIn(event)

    qlineedit.focusOutEvent = on_focus_out
    qlineedit.focusInEvent = on_focus_in

def apply_euro_mask(widget):
    for name in [
        "input_55", "input_10", "input_20",
        "input_total_ttc", "input_total_ht",
        "input_total_z_tpe", "input_tip", "input_caisse",
        "input_cb_net",
        "input_compte_client", "input_cheques_hors",
        "input_obypay", "input_boncadeau",
        "input_especes_hors", "input_facture_espece",
        "input_especes", "input_cb", "input_cheque",
        "input_virement", "input_depot_especes",
        "input_depot_cheque", "input_depot_tickets"
    ]:
        field = getattr(widget, name, None)
        if field is not None:
            attach_euro_behavior(field)
            if field.isReadOnly():
                set_readonly_euro(field, field.text())

# ====== Validation fichier Excel OU Google Sheets ======

def validate_excel_file(widget):
    """
    Met à jour la bordure du champ selon validité :
    - local : fichier présent sur disque.
    - drive : provider DriveDataEntryProvider valide (autorisé + id).
    """
    ok = False
    if getattr(widget, "input_mode", "local") == "local":
        path = widget.input_excel_file.text()
        ok = path and os.path.isfile(path) and path.lower().endswith(('.xls', '.xlsx'))
    elif getattr(widget, "input_mode", "local") == "drive":
        ok = getattr(widget, "provider", None) is not None and widget.provider.is_valid()
    # Affichage visuel (bordure verte si ok, rouge sinon, neutre si champ vide)
    if widget.input_excel_file.text():
        color = "#3BE273" if ok else "#E35C64"
        widget.input_excel_file.setStyleSheet(f"border: 2.3px solid {color}; border-radius:6px; padding: 2px;")
    else:
        widget.input_excel_file.setStyleSheet("border: 1.2px solid #404662;")
    return ok
