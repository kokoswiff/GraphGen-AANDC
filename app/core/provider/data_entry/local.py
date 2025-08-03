import os
import pandas as pd
from PyQt5.QtCore import QDate
from .base import DataEntryProviderBase
import datetime
import re
import unicodedata
import win32com.client as win32
import pywintypes

def excel_float_to_date(val):
    if pd.isna(val):
        return None
    if isinstance(val, (float, int)):
        try:
            d = (datetime.datetime(1899, 12, 30) + datetime.timedelta(days=int(val))).date()
            return d
        except Exception:
            return None
    if isinstance(val, str):
        try:
            dt = pd.to_datetime(val, errors='coerce', dayfirst=True)
            if pd.isna(dt):
                return None
            d = dt.date()
            return d
        except Exception:
            return None
    if isinstance(val, datetime.datetime):
        return val.date()
    if isinstance(val, datetime.date):
        return val
    return None

def convert_date_columns(df, date_cols=None):
    if date_cols is None:
        date_cols = [col for col in df.columns if "date" in str(col).lower() or "unnamed: 0" == str(col).lower()]
    for col in date_cols:
        if col in df.columns:
            df[col] = df[col].apply(excel_float_to_date)
    return df

class LocalDataEntryProvider(DataEntryProviderBase):
    COLS_JOURNEE = {
        "input_55": "Recettes journalières",
        "input_10": "Unnamed: 3",
        "input_20": "Unnamed: 4",
        "input_total_ttc": "Unnamed: 5",
        "input_total_ht": "Unnamed: 9",
        "input_couverts": "Unnamed: 10",
        "input_gobelet": "Gobelet+/-",
        "input_caisse": "Pourboires",
        "input_tip": "Unnamed: 12",
        "input_total_z_tpe": "CB ",
        "input_cb_net": "Unnamed: 14",
        "input_compte_client": "Mis en compte client",
        "input_cheques_hors": "Cheques hors compte client",
        "input_obypay": "Obypay",
        "input_boncadeau": "bon cadeau",
        "input_especes_hors": "Especes hors compte client",
        "input_cb": "compte client soldé",
        "input_cheque": "Unnamed: 22",
        "input_especes": "Unnamed: 23",
        "input_virement": "Unnamed: 24",
        "input_nom_comptes": "Nom du ou des comptes soldés",
        "input_depot_especes": "Dépots espèces à la banque",
        "input_depot_cheque": "Dépôts chèques à la banque",
        "input_depot_tickets": "Dépôts tickets resto",
        "input_facture_espece": "Facture payée en espèces",
        "input_info_facture": "INFORMATION Facture payée en espèces",
        "solde_jour_label": "Solde journalier",
        "enveloppe_jour_label": "ENVELOPPE DEPOT",
    }

    COLS_CA_Y1 = {
        "ca_55": "Recettes journalières",
        "ca_10": "Unnamed: 2",
        "ca_20": "Unnamed: 3",
        "ca_ttc": "Unnamed: 4",
        "ca_ht": "Unnamed: 8",
    }

    TEXT_FIELDS = {"input_nom_comptes", "input_info_facture"}

    def __init__(self, excel_path):
        self.excel_path = excel_path

    def is_valid(self):
        return os.path.isfile(self.excel_path) and self.excel_path.lower().endswith(('.xls', '.xlsx'))

    def get_path_display(self):
        return os.path.basename(self.excel_path) if self.is_valid() else "Fichier non valide"

    def _skip_first_fake_row(self, df):
        if isinstance(df.iloc[0]['Recettes journalières'], str) and (
            "5,5%" in df.iloc[0].to_string() or "TOTAL" in df.iloc[0].to_string()
        ):
            df = df.iloc[1:].reset_index(drop=True)
        return df

    def get_ca_y1(self, date_y1: QDate):
        if not self.is_valid():
            return None
        try:
            df = pd.read_excel(self.excel_path, sheet_name="CA N-1", header=0)
            df = convert_date_columns(df)
            date_col = None
            for col in ['Date', 'Unnamed: 0']:
                if col in df.columns:
                    date_col = col
                    break
            if date_col is None:
                date_col = df.columns[0]
            df['__date__'] = df[date_col].apply(excel_float_to_date)
            mask = df['__date__'] == date_y1.toPyDate()
            row = df.loc[mask]
            if row.empty:
                return None
            d = row.iloc[0]
            out = {}
            for k, col in self.COLS_CA_Y1.items():
                val = d.get(col, None)
                if val is None or (isinstance(val, float) and pd.isna(val)):
                    out[k] = 0.0
                else:
                    try:
                        out[k] = float(str(val).replace('€', '').replace(' ', '').replace(',', '.').strip())
                    except Exception:
                        out[k] = 0.0
            return out
        except Exception:
            return None

    def try_read_solde_journalier(self, sheet, day, qdate=None):
        if not self.is_valid():
            return None, "Fichier Excel invalide ou absent."
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet, header=6)
            df = convert_date_columns(df)
            df = self._skip_first_fake_row(df)
            col_solde = next((c for c in df.columns if "solde journalier" in str(c).lower()), None)
            col_jour = next((c for c in df.columns if str(c).strip().lower() == "jour"), None)
            if col_jour is None or col_solde is None:
                return None, "Solde journalier non trouvé"
            if day == 1:
                try:
                    xls = pd.ExcelFile(self.excel_path)
                    values = xls.parse(sheet, header=None).iloc[4, 12]
                    return values, None
                except Exception:
                    return None, "Solde journalier (M5) non trouvé"
            row = df.loc[df[col_jour].astype(str).str.strip() == str(day)]
            if not row.empty:
                solde = row.iloc[0][col_solde]
                if solde is None or (isinstance(solde, float) and pd.isna(solde)):
                    return 0.0, None
                return solde, None
            return None, "Solde journalier non trouvé"
        except Exception:
            return None, "Solde journalier non trouvé (erreur Excel)"

    def read_cell(self, sheet, col, row):
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet, header=None)
            df = convert_date_columns(df)
            val = df.iloc[row, col]
            if val is None or (isinstance(val, float) and pd.isna(val)):
                return ""
            return val
        except Exception:
            return ""

    def read_total_enveloppe(self, sheet):
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet, header=None)
            df = convert_date_columns(df)
            val = df.iloc[39, 33]
            if val is None or (isinstance(val, float) and pd.isna(val)):
                return 0.0
            try:
                result = float(str(val).replace('€', '').replace(' ', '').replace(',', '.').strip() or 0)
                return result
            except Exception:
                return 0.0
        except Exception:
            return 0.0

    def read_enveloppe_depot(self, sheet, qdate=None, day=None):
        def normalize_col_name(col):
            col = str(col)
            col = unicodedata.normalize('NFKD', col).encode('ASCII', 'ignore').decode('utf-8')
            col = col.strip().lower()
            col = re.sub(r'[^\w]', '', col)
            return col
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet, header=6)
            df = convert_date_columns(df)
            df = self._skip_first_fake_row(df)
            col_env = next((c for c in df.columns if normalize_col_name(c) == "enveloppedepot"), None)
            if not col_env:
                return 0.0
            if "Date" in df.columns and qdate is not None:
                df['DateOnly'] = df['Date'].apply(excel_float_to_date)
                date_search = qdate.toPyDate()
                match = df['DateOnly'] == date_search
                if match.any():
                    val = df.loc[match, col_env].values[0]
                    if val is None or (isinstance(val, float) and pd.isna(val)):
                        return 0.0
                    return float(str(val).replace('€', '').replace(' ', '').replace(',', '.').strip() or 0)
            if "Jour" in df.columns and day is not None:
                match = df["Jour"].astype(str).str.strip() == str(day)
                if match.any():
                    val = df.loc[match, col_env].values[0]
                    if val is None or (isinstance(val, float) and pd.isna(val)):
                        return 0.0
                    return float(str(val).replace('€', '').replace(' ', '').replace(',', '.').strip() or 0)
        except Exception:
            return 0.0

    def get_journee_data(self, sheet, day, qdate=None):
        if not self.is_valid():
            return None
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet, header=6)
            df = convert_date_columns(df)
            df = self._skip_first_fake_row(df)
            if "Jour" not in df.columns:
                return None
            if qdate is not None:
                for col in ['Date', 'Unnamed: 0']:
                    if col in df.columns:
                        date_col = col
                        break
                else:
                    date_col = df.columns[0]
                df['__date__'] = df[date_col].apply(excel_float_to_date)
                target_date = qdate.toPyDate()
                match = (df["Jour"].astype(str).str.strip() == str(day)) & (df['__date__'] == target_date)
            else:
                match = df["Jour"].astype(str).str.strip() == str(day)
            row = df.loc[match]
            if row.empty:
                return None
            result_raw = row.iloc[0].to_dict()
            result = {}
            for field, col in self.COLS_JOURNEE.items():
                val = result_raw.get(col, None)
                if field in self.TEXT_FIELDS:
                    result[field] = "" if val is None or (isinstance(val, float) and pd.isna(val)) else str(val)
                else:
                    result[field] = 0.0 if val is None or (isinstance(val, float) and pd.isna(val)) else float(str(val).replace('€', '').replace(' ', '').replace(',', '.').strip() or 0)
            return result
        except Exception:
            return None

    def save_journee_data(self, sheet, day, data_dict, qdate=None):
        EDITABLE_FIELDS = [
            "input_55", "input_10", "input_20", "input_couverts", "input_gobelet",
            "input_caisse", "input_tip", "input_total_z_tpe", "input_compte_client", "input_cheques_hors",
            "input_obypay", "input_boncadeau", "input_especes_hors", "input_cb", "input_cheque",
            "input_especes", "input_virement", "input_nom_comptes", "input_depot_especes", "input_depot_cheque",
            "input_depot_tickets", "input_facture_espece", "input_info_facture"
        ]
        if not self.is_valid():
            raise Exception("Fichier Excel invalide ou absent.")

        df = pd.read_excel(self.excel_path, sheet_name=sheet, header=6)
        df = convert_date_columns(df)

        if qdate:
            date_col = next((col for col in df.columns if "date" in col.lower() or "unnamed: 0" in col.lower()), df.columns[0])
            df['__date__'] = df[date_col].apply(excel_float_to_date)
            match = (df["Jour"].astype(str).str.strip() == str(day)) & (df['__date__'] == qdate.toPyDate())
        else:
            match = df["Jour"].astype(str).str.strip() == str(day)

        if not match.any():
            raise Exception(f"Ligne non trouvée pour jour {day} ({qdate.toString('dd/MM/yyyy') if qdate else 'sans date'})")

        idx = df.index[match][0]

        excel = win32.Dispatch('Excel.Application')
        excel.Visible = False
        wb = excel.Workbooks.Open(os.path.abspath(self.excel_path))
        ws = wb.Worksheets(sheet)

        excel_row = idx + 8  # header=6 (ligne 7 Excel), pandas idx=0, donc +7+1=8
        col_mapping = {col: idx+1 for idx, col in enumerate(df.columns)}

        for field in EDITABLE_FIELDS:
            col_name = self.COLS_JOURNEE.get(field)
            col_idx = col_mapping.get(col_name)
            if col_idx is None:
                continue
            val = data_dict.get(field, "")
            if field in self.TEXT_FIELDS:
                final_val = "" if val is None else str(val)
            else:
                try:
                    final_val = float(str(val).replace('€', '').replace(' ', '').replace(',', '.'))
                except:
                    final_val = 0.0
            ws.Cells(excel_row, col_idx).Value = final_val

        # NE TOUCHE PAS à la colonne de date ! (on ne modifie ni la valeur ni le format)
        wb.Save()
        wb.Close(False)
        excel.Quit()
