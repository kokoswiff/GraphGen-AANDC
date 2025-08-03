import re
import pandas as pd
from PyQt5.QtCore import QObject, QThread, pyqtSignal, QDate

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

class DataEntryWorker(QObject):
    data_loaded = pyqtSignal(dict, float, dict, bool, str)
    loading_error = pyqtSignal(str)
    started = pyqtSignal()
    finished = pyqtSignal()

    NUMERIC_FIELDS = [
        "input_55", "input_10", "input_20", "input_total_ttc", "input_total_ht",
        "input_gobelet", "input_caisse", "input_total_z_tpe", "input_tip", "input_cb_net",
        "input_compte_client", "input_cheques_hors", "input_obypay", "input_boncadeau",
        "input_especes_hors", "input_cb", "input_cheque", "input_especes", "input_virement",
        "input_depot_especes", "input_depot_cheque", "input_depot_tickets", "input_facture_espece"
    ]
    INTEGER_FIELDS = ["input_couverts"]

    def __init__(self, provider, sheet, day, qdate, preload_sheets=None):
        super().__init__()
        self.provider = provider
        self.sheet = sheet
        self.day = day
        self.qdate = qdate
        self.preload_sheets = preload_sheets or []

    def run(self):
        self.started.emit()
        try:
            for sheet_name, header_fusion in self.preload_sheets:
                if hasattr(self.provider, '_dataframe_cache'):
                    if (sheet_name, header_fusion) not in self.provider._dataframe_cache:
                        self.provider._load_df(sheet_name, header_fusion=header_fusion, from_cache=False)
            solde, err_msg = self.provider.try_read_solde_journalier(self.sheet, self.day, self.qdate)
            solde = solde if solde is not None else 0.0
            prev_year = self.qdate.year() - 1
            date_y1 = QDate(prev_year, self.qdate.month(), self.qdate.day())
            ca_y1 = self.provider.get_ca_y1(date_y1) or {}
            data_journee = self.provider.get_journee_data(self.sheet, self.day, self.qdate) or {}

            data_journee_display = {}
            for field_name, value in data_journee.items():
                if value is None or value == '' or (isinstance(value, float) and pd.isna(value)):
                    display_val = ""
                elif field_name in self.NUMERIC_FIELDS:
                    try:
                        display_val = f"{safe_float(value):,.2f} €".replace(",", " ").replace(".", ",")
                    except Exception:
                        display_val = ""
                elif field_name in self.INTEGER_FIELDS:
                    try:
                        display_val = str(int(float(str(value).replace(',', '.').replace(' ', '').replace('€',''))))
                    except Exception:
                        display_val = ""
                else:
                    display_val = str(value)
                data_journee_display[field_name] = display_val.strip()

            has_data = False
            IGNORE_FIELDS = {
                'solde_jour_label', 'enveloppe_jour_label', 'total_enveloppe_label'
            }
            for k, v in data_journee.items():
                if k in IGNORE_FIELDS:
                    continue
                if v not in (None, '', 0, 0.0, '0'):
                    from pandas import isna
                    if not (isinstance(v, float) and isna(v)):
                        has_data = True
                        break

            self.data_loaded.emit(data_journee_display, solde, ca_y1, has_data, err_msg or "")
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            self.loading_error.emit(f"Erreur chargement : {e}\n{tb}")
        finally:
            self.finished.emit()

def launch_data_entry_worker(widget, provider, sheet, day, qdate, preload_sheets=None):
    thread = QThread()
    worker = DataEntryWorker(provider, sheet, day, qdate, preload_sheets)
    worker.moveToThread(thread)

    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)
    worker.finished.connect(worker.deleteLater)
    thread.finished.connect(thread.deleteLater)

    worker.data_loaded.connect(widget.on_data_loaded_from_worker)
    worker.loading_error.connect(widget.on_data_error_from_worker)
    worker.started.connect(widget.on_data_loading_started)
    worker.finished.connect(widget.on_data_loading_finished)

    thread._worker = worker
    thread.start()
    return thread

# === WORKER POUR ENREGISTREMENT (ENREGISTREMENT ASYNCHRONE) ===

class DataSaveWorker(QObject):
    save_success = pyqtSignal()
    save_error = pyqtSignal(str)
    started = pyqtSignal()
    finished = pyqtSignal()

    def __init__(self, provider, sheet, day, data_dict, qdate):
        super().__init__()
        self.provider = provider
        self.sheet = sheet
        self.day = day
        self.data_dict = data_dict
        self.qdate = qdate

    def run(self):
        self.started.emit()
        try:
            self.provider.save_journee_data(self.sheet, self.day, self.data_dict, self.qdate)
            self.save_success.emit()
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            self.save_error.emit(f"Erreur sauvegarde : {e}\n{tb}")
        finally:
            self.finished.emit()

def launch_data_save_worker(widget, provider, sheet, day, data_dict, qdate):
    thread = QThread()
    worker = DataSaveWorker(provider, sheet, day, data_dict, qdate)
    worker.moveToThread(thread)

    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)
    worker.finished.connect(worker.deleteLater)
    thread.finished.connect(thread.deleteLater)

    worker.save_success.connect(widget.on_data_saved_success)
    worker.save_error.connect(widget.on_data_saved_error)
    worker.started.connect(widget.on_data_loading_started)
    worker.finished.connect(widget.on_data_loading_finished)

    thread._worker = worker
    thread.start()
    return thread
