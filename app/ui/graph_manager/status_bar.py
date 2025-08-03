# ui/status_bar.py

from PyQt5.QtWidgets import QHBoxLayout, QLabel, QWidget, QSpacerItem, QSizePolicy
from PyQt5.QtCore import Qt

class StatusBar(QWidget):
    """
    Barre de statut custom, avec emoji à gauche et couleur dynamique.
    Usage :
        self.status_bar = StatusBar()
        self.status_bar.set_status("Prêt à générer !", "success")
        layout.addWidget(self.status_bar)
    """
    STATUS_ICONS = {
        "success": "✅",
        "error": "❌",
        "warning": "⚠️",
        "info": "ℹ️",
        "running": "⏳",
        "default": "💡",
    }

    STATUS_COLORS = {
        "success": "#3BB273",
        "error": "#E35C64",
        "warning": "#F9A825",
        "info": "#3B8EEA",
        "running": "#3B8EEA",
        "default": "#444",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(8, 2, 8, 2)
        self.layout.setSpacing(8)

        # Emoji unique en texte simple, JAMAIS un widget
        self.icon_label = QLabel("")
        self.icon_label.setMinimumWidth(28)
        self.icon_label.setAlignment(Qt.AlignVCenter | Qt.AlignRight)
        self.icon_label.setStyleSheet("font-size:19px; font-weight:700;")  # Emoji plus gros

        # Texte du message
        self.status_label = QLabel("Prêt !")
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.status_label.setStyleSheet("font-size:15.5px;font-weight:600;")
        self.status_label.setTextInteractionFlags(Qt.NoTextInteraction)  # jamais sélectionnable

        self.layout.addWidget(self.icon_label, 0)
        self.layout.addWidget(self.status_label, 1)
        self.layout.addItem(QSpacerItem(10, 10, QSizePolicy.Expanding, QSizePolicy.Minimum))

        self.set_status("Prêt à générer !", "info")

    def set_status(self, message, status_type="info", details=None):
        """
        Affiche un message de statut avec couleur et emoji à gauche.
        status_type : "success", "error", "warning", "info", "running", "default"
        """
        icon = self.STATUS_ICONS.get(status_type, self.STATUS_ICONS["default"])
        color = self.STATUS_COLORS.get(status_type, self.STATUS_COLORS["default"])
        self.icon_label.setText(icon)
        # On nettoie le message de tout code HTML, pas de <b> ni rien !
        clean_msg = str(message).replace("<", "&lt;").replace(">", "&gt;")
        self.status_label.setText(clean_msg)
        self.status_label.setStyleSheet(f"color:{color};font-size:15.5px;font-weight:600;")
        if details:
            self.status_label.setToolTip(details)
        else:
            self.status_label.setToolTip("")

    def set_success(self, message):
        self.set_status(message, "success")

    def set_error(self, message, details=None):
        self.set_status(message, "error", details=details)

    def set_warning(self, message):
        self.set_status(message, "warning")

    def set_info(self, message):
        self.set_status(message, "info")

    def set_running(self, message):
        self.set_status(message, "running")

    def clear(self):
        self.icon_label.setText("")
        self.status_label.setText("")
        self.status_label.setStyleSheet("color:#444;font-size:15.5px;font-weight:600;")
        self.status_label.setToolTip("")
