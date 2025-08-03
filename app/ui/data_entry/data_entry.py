import os
import re
import pandas as pd
from PyQt5.QtWidgets import (
    QWidget, QMessageBox, QApplication, QFileDialog, QLabel, QHBoxLayout, QVBoxLayout
)
from PyQt5.QtCore import QDate, Qt
from app.core.provider.data_entry.local import LocalDataEntryProvider
from app.core.provider.data_entry.drive import DriveDataEntryProvider
from app.utils.utils import set_app_icon, validate_excel_file, apply_euro_mask
from app.core.preferences import load_preferences, save_preferences

from .renseigner_ui_fields import setup_ui_fields
from .data_entry_worker import launch_data_entry_worker, launch_data_save_worker  # ⚠️ importer ici !
from app.ui.data_entry.spinner_overlay import SpinnerOverlay

def safe_float(val):
    try:
        if val is None or val == '' or (isinstance(val, float) and pd.isna(val)):
            return 0.0
        s = str(val).replace('€', '').strip()
        s = s.replace('\xa0', '').replace(' ', '')
        if re.match(r'^\d{1,3}(,\d{3})+\.\d+$', s):
            s = s.replace(',', '')
        elif re.match(r'^\d{1,3}([ .]\d{3})+,\d+$', s):
            s = s.replace('.', '').replace(' ', '')
            s = s.replace(',', '.')
        elif ',' in s and s.count(',') == 1 and '.' not in s:
            s = s.replace(',', '.')
        return float(s)
    except Exception:
        return 0.0

class RenseignerDonneesWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Renseigner les données - GraphGen A AND C")
        set_app_icon(self, "ressources/icons/logo.ico")
        self.setMinimumSize(950, 700)
        self.setMinimumHeight(870)
        self.excel_file = None
        self.drive_sheet_id = None
        self.drive_creds = None
        self.provider = None
        self._spinner = None
        self.data_loading_thread = None
        self.data_saving_thread = None
        self._threads = []
        self._total_enveloppe_cache = {}
        self._valeur_excel_depot_jour = 0.0

        setup_ui_fields(self)

        self.data_exists = False
        self.data_exists_label = QLabel("")
        self.data_exists_label.setTextFormat(Qt.RichText)
        self.data_exists_label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.data_exists_label.setStyleSheet("font-size: 13px; font-weight: bold; margin-left:8px;")
        source_row = None
        for i in range(self.layout().count()):
            item = self.layout().itemAt(i)
            if isinstance(item, QHBoxLayout):
                for j in range(item.count()):
                    w = item.itemAt(j).widget()
                    if w is not None and hasattr(w, "objectName") and (w.objectName() == self.source_combo.objectName() or w is self.source_combo):
                        source_row = item
                        break
            if source_row:
                break
        if source_row is not None:
            source_row.addWidget(self.data_exists_label)
        else:
            self.layout().insertWidget(3, self.data_exists_label)

        prefs = load_preferences()
        preferred_mode = prefs.get("input_mode", "local")
        if hasattr(self, "source_combo"):
            for i in range(self.source_combo.count()):
                if self.source_combo.itemData(i) == preferred_mode:
                    self.source_combo.setCurrentIndex(i)
                    break
        self.input_mode = preferred_mode

        self.input_excel_file.setText("")
        self.show_file_missing("Aucun fichier sélectionné")
        self.on_date_or_file_changed()

    def _cleanup_thread(self, thread):
        if thread in self._threads:
            self._threads.remove(thread)
        if self.data_loading_thread is thread:
            self.data_loading_thread = None
        if self.data_saving_thread is thread:
            self.data_saving_thread = None

    def _show_spinner(self):
        mainwin = self.window() if hasattr(self, 'window') else self
        if self._spinner is None or self._spinner.parent() != mainwin:
            self._spinner = SpinnerOverlay(mainwin)
        self._spinner.show_in_center(mainwin)
        self._spinner.raise_()
        QApplication.processEvents()
        QApplication.setOverrideCursor(Qt.WaitCursor)

    def _hide_spinner(self):
        if self._spinner is not None:
            self._spinner.hide()
        QApplication.restoreOverrideCursor()

    def on_data_loading_started(self):
        self.setEnabled(False)
        self._show_spinner()

    def on_data_loading_finished(self):
        self.setEnabled(True)
        self._hide_spinner()

    def on_data_loaded_from_worker(self, data_journee, solde, ca_y1, has_data, err_msg):
        self.last_solde_excel = solde if solde is not None else 0.0
        if ca_y1:
            self.ca_y1_55.setText(f"CA N-1 : {ca_y1.get('ca_55', '-')}")
            self.ca_y1_10.setText(f"CA N-1 : {ca_y1.get('ca_10', '-')}")
            self.ca_y1_20.setText(f"CA N-1 : {ca_y1.get('ca_20', '-')}")
            self.ca_y1_ttc.setText(f"CA N-1 : {ca_y1.get('ca_ttc', '-')}")
            self.ca_y1_ht.setText(f"CA N-1 : {ca_y1.get('ca_ht', '-')}")
            for lbl in [self.ca_y1_55, self.ca_y1_10, self.ca_y1_20, self.ca_y1_ttc, self.ca_y1_ht]:
                lbl.setStyleSheet("color:#4D70C5; font-weight:bold;")
        else:
            for lbl in [self.ca_y1_55, self.ca_y1_10, self.ca_y1_20, self.ca_y1_ttc, self.ca_y1_ht]:
                lbl.setText("CA N-1 : -")
                lbl.setStyleSheet("color:#E35C64; font-weight:bold;")
        self.prefill_fields_from_worker(data_journee)
        self.load_valeur_excel_depot_jour()
        if solde is not None:
            self.update_solde_journalier()
        else:
            self.solde_jour_label.setText(err_msg or "Solde journalier non trouvé")
            self.solde_jour_label.setStyleSheet("color:#E35C64; font-weight:bold;")
        self.update_enveloppe_depot()
        self.data_exists = has_data
        if has_data:
            self.data_exists_label.setText("⚠️ <b>Données déjà présentes : vous modifiez l’existant.</b>")
            self.data_exists_label.setStyleSheet(
                "font-size: 13px; font-weight: bold; margin-left:8px; background: transparent; color: #d17a00;")
            self.btn_valider.setText("💾 Mettre à jour les données")
            self.btn_valider.setStyleSheet("background-color: #FFDF80; color: #C65102; font-weight: bold;")
        else:
            self.data_exists_label.setText("")
            self.btn_valider.setText("✅ Valider et enregistrer")
            self.btn_valider.setStyleSheet("")

    def on_data_error_from_worker(self, message):
        self._hide_spinner()
        self.setEnabled(True)
        QMessageBox.critical(self, "Erreur", message)
        self.show_file_missing("Erreur de chargement données")

    def prefill_fields_from_worker(self, data):
        if not data:
            return
        for field_name, display_val in data.items():
            field = getattr(self, field_name, None)
            if field is not None:
                field.setText(display_val)
        self.update_total_ttc()
        self.update_cb_net()
        self.update_solde_journalier()
        self.update_enveloppe_depot()

    def load_valeur_excel_depot_jour(self):
        self._valeur_excel_depot_jour = 0.0
        if not self.provider or not self.current_sheet:
            return
        qdate = self.date_edit.date()
        day = qdate.day()
        try:
            val = self.provider.read_enveloppe_depot(self.current_sheet, day=day, qdate=qdate)
            self._valeur_excel_depot_jour = safe_float(val)
        except Exception:
            self._valeur_excel_depot_jour = 0.0

    def on_date_or_file_changed(self, *args):
        self._total_enveloppe_cache = {}
        self._valeur_excel_depot_jour = 0.0
        if self.data_loading_thread is not None:
            self.data_loading_thread.quit()
            self.data_loading_thread.wait()
            self.data_loading_thread = None
        qdate = self.date_edit.date()
        month = qdate.toString("MMMM").lower()
        if month == "août":
            sheet = "Aout"
        elif month == "septembre":
            sheet = "Sept"
        else:
            sheet = month.capitalize()
        self.current_sheet = sheet
        self.info_label.setText(f"Onglet détecté : <b>{sheet}</b>")
        excel_path = self.input_excel_file.text()
        provider_ready = False
        preload_sheets = []
        if self.input_mode == "local":
            if not excel_path or not os.path.isfile(excel_path):
                self.last_solde_excel = None
                self.show_file_missing("Aucun fichier sélectionné")
                self.data_exists_label.setText("")
                self.btn_valider.setText("✅ Valider et enregistrer")
                self.btn_valider.setStyleSheet("")
                return
            self.provider = LocalDataEntryProvider(excel_path)
            provider_ready = True
        elif self.input_mode == "drive":
            if not self.drive_sheet_id or not self.drive_creds:
                self.last_solde_excel = None
                self.show_file_missing("Aucun fichier sélectionné")
                self.data_exists_label.setText("")
                self.btn_valider.setText("✅ Valider et enregistrer")
                self.btn_valider.setStyleSheet("")
                return
            if not self.provider or not isinstance(self.provider, DriveDataEntryProvider) or self.provider.sheet_id != self.drive_sheet_id:
                self.provider = DriveDataEntryProvider(self.drive_sheet_id, self.drive_creds)
            if (sheet, False) not in self.provider._dataframe_cache:
                preload_sheets.append((sheet, False))
            if ("CA N-1", True) not in self.provider._dataframe_cache:
                preload_sheets.append(("CA N-1", True))
            provider_ready = True
        if provider_ready:
            day = qdate.day()
            thread = launch_data_entry_worker(
                self, self.provider, sheet, day, qdate, preload_sheets=preload_sheets
            )
            self.data_loading_thread = thread
            self._threads.append(thread)
            thread.finished.connect(lambda: self._cleanup_thread(thread))
        else:
            self.show_file_missing("Aucun fichier sélectionné")
            self.data_exists_label.setText("")
            self.btn_valider.setText("✅ Valider et enregistrer")
            self.btn_valider.setStyleSheet("")

    def show_file_missing(self, message="Aucun fichier sélectionné"):
        rouge = "color:#E35C64; font-weight:bold;"
        self.solde_jour_label.setText(message)
        self.solde_jour_label.setStyleSheet(rouge)
        self.enveloppe_jour_label.setText(message)
        self.enveloppe_jour_label.setStyleSheet(rouge)
        self.total_enveloppe_label.setText(message)
        self.total_enveloppe_label.setStyleSheet(rouge)
        for lbl in [self.ca_y1_55, self.ca_y1_10, self.ca_y1_20, self.ca_y1_ttc, self.ca_y1_ht]:
            lbl.setText("CA N-1 : -")
            lbl.setStyleSheet(rouge)

    def on_source_changed(self, idx):
        mode = self.source_combo.currentData()
        self.input_mode = mode
        prefs = load_preferences()
        prefs["input_mode"] = mode
        save_preferences(prefs)
        self.provider = None
        self.excel_file = None
        self.drive_sheet_id = None
        self.drive_creds = None
        self.input_excel_file.setReadOnly(True)
        if mode == "local":
            self.btn_browse.setVisible(True)
            self.btn_choose_drive.setVisible(False)
            self.input_excel_file.setPlaceholderText("Sélectionnez un fichier Excel local")
        else:
            self.btn_choose_drive.setVisible(True)
            self.btn_browse.setVisible(False)
            self.input_excel_file.setPlaceholderText("ID Google Sheets (auto après sélection)")
        self.input_excel_file.setText("")
        self.show_file_missing("Aucun fichier sélectionné")
        self.on_date_or_file_changed()
        self.validate_excel_file()

    def open_drive_connect(self):
        from app.ui.drive_connect import DriveConnectUI
        self.drive_connect_ui = DriveConnectUI(parent_ui=self)
        self.drive_connect_ui.show()

    def on_drive_file_selected(self, file_id, creds):
        if self.data_loading_thread is not None:
            self.data_loading_thread.quit()
            self.data_loading_thread.wait()
            self.data_loading_thread = None
        self.drive_sheet_id = file_id
        self.drive_creds = creds
        self.input_excel_file.setText(file_id)
        self.provider = DriveDataEntryProvider(file_id, creds)
        self.provider.clear_cache()
        self.on_date_or_file_changed()
        self.validate_excel_file()
        self.activateWindow()
        self.raise_()

    def choose_excel_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, "Choisissez le fichier Excel", "", "Excel (*.xlsx *.xls)")
        if fname:
            self.input_excel_file.setText(fname)
            self.excel_file = fname
            self.provider = LocalDataEntryProvider(self.excel_file)
            self.on_date_or_file_changed()
        self.validate_excel_file()

    def clear_excel_file(self):
        self.input_excel_file.setText("")
        self.excel_file = None
        self.drive_sheet_id = None
        self.drive_creds = None
        self.provider = None
        self._total_enveloppe_cache = {}
        self._valeur_excel_depot_jour = 0.0
        self.show_file_missing("Aucun fichier sélectionné")
        self.on_date_or_file_changed()
        self.validate_excel_file()

    def validate_excel_file(self):
        validate_excel_file(self)

    def update_total_ttc(self):
        v55 = safe_float(self.input_55.text())
        v10 = safe_float(self.input_10.text())
        v20 = safe_float(self.input_20.text())
        total, total_ht = self.provider.update_total_ttc(v55, v10, v20) if self.provider else (0.0, 0.0)
        self.input_total_ttc.setText(f"{total:,.2f} €")
        self.input_total_ht.setText(f"{total_ht:,.2f} €")
        self.update_reste_encaissement()
        self.update_solde_journalier()

    def update_cb_net(self):
        ztpe = safe_float(self.input_total_z_tpe.text())
        tip = safe_float(self.input_tip.text())
        caisse = safe_float(self.input_caisse.text())
        cb_net = self.provider.update_cb_net(ztpe, tip, caisse) if self.provider else 0.0
        self.input_cb_net.setText(f"{cb_net:,.2f} €")
        self.update_reste_encaissement()
        self.update_solde_journalier()

    def update_reste_encaissement(self):
        try:
            total_ttc = safe_float(self.input_total_ttc.text())
            cb_net = safe_float(self.input_cb_net.text())
            compte_client = safe_float(self.input_compte_client.text())
            cheque_hors = safe_float(self.input_cheques_hors.text())
            obypay = safe_float(self.input_obypay.text())
            boncadeau = safe_float(self.input_boncadeau.text())
            especes_hors = safe_float(self.input_especes_hors.text())
            facture_espece = safe_float(self.input_facture_espece.text())
            especes = safe_float(self.input_especes.text()) if hasattr(self, "input_especes") else 0.0
        except Exception:
            self.reste_encaissement_value.setText("Erreur")
            self.reste_encaissement_value.setStyleSheet("color: red; font-weight: bold")
            return
        reste = self.provider.update_reste_encaissement(
            total_ttc, cb_net, compte_client, cheque_hors, obypay, boncadeau, especes_hors, facture_espece, especes
        ) if self.provider else 0.0
        if abs(reste) > 0.01:
            self.reste_encaissement_value.setText(f"{reste:,.2f} €")
            self.reste_encaissement_value.setStyleSheet("color: red; font-weight: bold")
            self.btn_valider.setEnabled(False)
        else:
            self.reste_encaissement_value.setText("0.00 €")
            self.reste_encaissement_value.setStyleSheet("color: #3BE273; font-weight: bold")
            self.btn_valider.setEnabled(True)

    def update_solde_journalier(self):
        if not self.provider:
            self.show_file_missing("Aucun fichier sélectionné")
            return
        try:
            solde_excel = self.last_solde_excel if hasattr(self, 'last_solde_excel') and self.last_solde_excel is not None else 0.0
            total_ttc = safe_float(self.input_total_ttc.text())
            cb_net = safe_float(self.input_cb_net.text())
            compte_client = safe_float(self.input_compte_client.text())
            cheque_hors = safe_float(self.input_cheques_hors.text())
            obypay = safe_float(self.input_obypay.text())
            boncadeau = safe_float(self.input_boncadeau.text())
            especes_hors = safe_float(self.input_especes_hors.text())
            facture_espece = safe_float(self.input_facture_espece.text())
        except Exception:
            self.solde_jour_label.setText("Erreur calcul")
            self.solde_jour_label.setStyleSheet("color:red; font-weight:bold;")
            return
        solde_calcule = self.provider.update_solde_journalier(
            solde_excel, total_ttc, cb_net, compte_client, cheque_hors, obypay, boncadeau, especes_hors, facture_espece
        ) if self.provider else 0.0
        self.solde_jour_label.setText(f"{solde_calcule:,.2f} €")
        self.solde_jour_label.setStyleSheet("color:#3BE273; font-weight:bold;")

    def update_enveloppe_depot(self):
        if not self.provider:
            self.show_file_missing("Aucun fichier sélectionné")
            return
        cheque_hors = safe_float(self.input_cheques_hors.text())
        especes_hors = safe_float(self.input_especes_hors.text())
        depot_especes = safe_float(self.input_depot_especes.text())
        depot_cheque = safe_float(self.input_depot_cheque.text())
        qdate = self.date_edit.date()
        mois = qdate.toString("MMMM").lower()
        if mois == "août":
            feuille = "Aout"
        elif mois == "septembre":
            feuille = "Sept"
        else:
            feuille = mois.capitalize()
        cache_key = (feuille,)
        if cache_key in self._total_enveloppe_cache:
            valeur_ah40 = self._total_enveloppe_cache[cache_key]
        else:
            valeur_ah40 = self.provider.read_total_enveloppe(feuille) if self.provider else 0.0
            self._total_enveloppe_cache[cache_key] = valeur_ah40
        enveloppe = cheque_hors + especes_hors - depot_especes - depot_cheque
        valeur_jour_excel = getattr(self, '_valeur_excel_depot_jour', 0.0)
        total_enveloppe = valeur_ah40 - valeur_jour_excel + enveloppe
        self.total_enveloppe_label.setText(f"{total_enveloppe:,.2f} €")
        if total_enveloppe < 0:
            self.total_enveloppe_label.setStyleSheet("color:#E35C64; font-weight:bold;")
        else:
            self.total_enveloppe_label.setStyleSheet("color:#3BE273; font-weight:bold;")
        self.enveloppe_jour_label.setText(f"{enveloppe:,.2f} €")
        if enveloppe < 0:
            self.enveloppe_jour_label.setStyleSheet("color:#E35C64; font-weight:bold;")
        else:
            self.enveloppe_jour_label.setStyleSheet("color:#3BE273; font-weight:bold;")

    def on_valider(self):
        champs = [
            "input_55", "input_10", "input_20", "input_couverts", "input_gobelet",
            "input_caisse", "input_tip", "input_total_z_tpe", "input_compte_client", "input_cheques_hors",
            "input_obypay", "input_boncadeau", "input_especes_hors", "input_cb", "input_cheque",
            "input_especes", "input_virement", "input_nom_comptes", "input_depot_especes", "input_depot_cheque",
            "input_depot_tickets", "input_facture_espece", "input_info_facture"
        ]
        data_dict = {}
        for champ in champs:
            widget = getattr(self, champ, None)
            if widget is not None:
                val = widget.text()
                data_dict[champ] = val

        qdate = self.date_edit.date()
        day = qdate.day()
        if self.data_saving_thread is not None:
            self.data_saving_thread.quit()
            self.data_saving_thread.wait()
        thread = launch_data_save_worker(
            self, self.provider, self.current_sheet, day, data_dict, qdate
        )
        self.data_saving_thread = thread
        self._threads.append(thread)
        thread.finished.connect(lambda: self._cleanup_thread(thread))

    def on_data_saved_success(self):
        self._hide_spinner()
        QMessageBox.information(self, "Succès", "Les données ont bien été enregistrées dans le fichier Excel.")
        self.on_date_or_file_changed()  # Refresh visuel

    def on_data_saved_error(self, message):
        self._hide_spinner()
        QMessageBox.critical(self, "Erreur d'enregistrement", f"Erreur lors de l’enregistrement :\n{message}")

    def return_to_menu(self):
        from app.ui.menu_accueil import MenuAccueil
        self.menu = MenuAccueil()
        self.menu.show()
        self.close()
        QApplication.instance()._menu = self.menu
