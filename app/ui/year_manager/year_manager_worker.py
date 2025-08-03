from PyQt5.QtCore import QObject, pyqtSignal
import shutil
import os

class YearManagerWorker(QObject):
    finished = pyqtSignal(str)       # Message de succès/info pour l’UI
    error = pyqtSignal(str)          # Message d'erreur pour l’UI
    info = pyqtSignal(dict)          # Pour envoyer les infos fichier/année/jours

    def __init__(self, provider, action, file_path, year=None, bak_file=None):
        super().__init__()
        self.provider = provider
        self.action = action         # "erase", "reset", "infos", "restore_bak"
        self.file_path = file_path
        self.year = year
        self.bak_file = bak_file

    def run(self):
        try:
            if self.action == "erase":
                self.provider.clear_editable_fields(self.file_path)
                infos = self._get_infos()
                self.info.emit(infos)
                self.finished.emit("Suppression réalisée. Vous pouvez sélectionner un autre fichier si besoin.")

            elif self.action == "reset":
                self.provider.reset_for_year(self.file_path, self.year)
                infos = self._get_infos()
                self.info.emit(infos)
                self.finished.emit(f"Le fichier a été réinitialisé pour l’année {self.year}.")

            elif self.action == "infos":
                infos = self._get_infos()
                self.info.emit(infos)
                self.finished.emit("Informations fichier actualisées.")

            elif self.action == "restore_bak":
                if not self.bak_file or not os.path.isfile(self.bak_file):
                    self.error.emit("Fichier backup .bak introuvable.")
                    return
                if not self.file_path or not os.path.isfile(self.file_path):
                    self.error.emit("Fichier Excel à restaurer introuvable.")
                    return
                # Restauration : copie du .bak par-dessus le .xlsx/.xls
                shutil.copy2(self.bak_file, self.file_path)
                infos = self._get_infos()
                self.info.emit(infos)
                self.finished.emit("Fichier restauré depuis le backup .bak.")

            else:
                self.error.emit("Action inconnue demandée.")
        except Exception as e:
            self.error.emit(f"Erreur : {e}")

    def _get_infos(self):
        """Récupère année et nb jours pour actualisation UI."""
        try:
            annee = self.provider.get_year_in_file(self.file_path)
        except Exception:
            annee = "-"
        try:
            nb_jours = self.provider.count_data_days(self.file_path)
        except Exception:
            nb_jours = "-"
        return {"annee": annee, "nb_jours": nb_jours}
