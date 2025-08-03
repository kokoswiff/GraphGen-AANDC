import gspread
import pandas as pd
import re
from PyQt5.QtCore import QDate
from .base import DataEntryProviderBase
from dateutil.parser import parse as parse_date
import unicodedata

def normalize_col_name(col):
    col = str(col)
    col = unicodedata.normalize('NFKD', col).encode('ASCII', 'ignore').decode('utf-8')
    col = col.strip().lower()
    col = re.sub(r'[^\w]', '', col)
    return col

def safe_parse_float(val):
    if val is None:
        return 0.0
    val_str = str(val).replace('€', '')
    val_str = re.sub(r'[\s\u00A0\u202F]', '', val_str)
    val_str = val_str.replace(',', '.')
    val_str = val_str.replace('-', '0')
    try:
        f = float(val_str or 0)
        return f
    except Exception:
        return 0.0

def parse_french_date(val):
    mois_fr_to_en = {
        "janvier": "January", "février": "February", "mars": "March", "avril": "April",
        "mai": "May", "juin": "June", "juillet": "July", "août": "August",
        "septembre": "September", "octobre": "October", "novembre": "November", "décembre": "December"
    }
    try:
        val = str(val).lower()
        for fr, en in mois_fr_to_en.items():
            val = val.replace(fr, en)
        if "," in val:
            val = val.split(",", 1)[1].strip()
        dt = parse_date(val, dayfirst=True, fuzzy=True)
        return dt.date()
    except Exception:
        return None

class DriveDataEntryProvider(DataEntryProviderBase):
    COLS_JOURNEE = {
        "solde_jour_label": "Solde journalier",
        "enveloppe_jour_label": "ENVELOPPE DEPOT",
        "input_55": "Recettes journalières 5,50%",
        "input_10": "10%",
        "input_20": "20%",
        "input_total_ttc": "TOTAL TTC",
        "input_total_ht": "Total HT",
        "input_couverts": "Couverts",
        "input_gobelet": "Gobelet+/-",
        "input_caisse": "Pourboires Données caisse",
        "input_tip": "Données TIPSI",
        "input_total_z_tpe": "CB Total Z TPE ( = CB en banque)",
        "input_cb_net": "CB net de pourboires et de CC (= Z caisse)",
        "input_compte_client": "Mis en compte client",
        "input_cheques_hors": "Cheques hors compte client",
        "input_obypay": "Obypay",
        "input_boncadeau": "bon cadeau",
        "input_especes_hors": "Especes hors compte client",
        "input_cb": "compte client soldé CB",
        "input_cheque": "cheque",
        "input_especes": "Espèces",
        "input_virement": "virement",
        "input_nom_comptes": "Nom du ou des comptes soldés",
        "input_depot_especes": "Dépots espèces à la banque",
        "input_depot_cheque": "Dépôts chèques à la banque",
        "input_depot_tickets": "Dépôts tickets resto",
        "input_facture_espece": "Facture payée en espèces",
        "input_info_facture": "INFORMATION Facture payée en espèces",
    }
    COLS_CA_Y1 = {
        "ca_55": "Recettes journalières 5,50%",
        "ca_10": "10%",
        "ca_20": "20%",
        "ca_ttc": "TOTAL TTC",
        "ca_ht": "Total HT",
    }
    TEXT_ONLY_FIELDS = {
        "input_nom_comptes",
        "input_info_facture",
    }

    EDITABLE_FIELDS = [
        "input_55", "input_10", "input_20", "input_couverts", "input_gobelet",
        "input_caisse", "input_tip", "input_total_z_tpe", "input_compte_client", "input_cheques_hors",
        "input_obypay", "input_boncadeau", "input_especes_hors", "input_cb", "input_cheque",
        "input_especes", "input_virement", "input_nom_comptes", "input_depot_especes", "input_depot_cheque",
        "input_depot_tickets", "input_facture_espece", "input_info_facture"
    ]

    def __init__(self, sheet_id, credentials):
        self.sheet_id = sheet_id
        self.credentials = credentials
        self._dataframe_cache = {}

    def is_valid(self):
        return bool(self.sheet_id and self.credentials)

    def get_path_display(self):
        return f"Google Sheets : {self.sheet_id}" if self.is_valid() else "Sheet Drive non valide"

    def clear_cache(self):
        self._dataframe_cache.clear()

    def preload_month_and_cayn1(self, month_sheet_name):
        self._load_df(month_sheet_name, header_fusion=False, from_cache=False)
        self._load_df("CA N-1", header_fusion=True, from_cache=False)

    def _get_ws(self, sheet_name):
        gc = gspread.authorize(self.credentials)
        sh = gc.open_by_key(self.sheet_id)
        ws = sh.worksheet(sheet_name)
        return ws

    def _load_df(self, sheet_name, header_fusion=False, from_cache=True):
        cache_key = (sheet_name, header_fusion)
        if from_cache and cache_key in self._dataframe_cache:
            return self._dataframe_cache[cache_key]
        ws = self._get_ws(sheet_name)
        rows = ws.get_all_values()
        if not header_fusion:
            header_1 = rows[6]
            header_2 = rows[7]
            columns = []
            for h1, h2 in zip(header_1, header_2):
                h1 = h1.strip()
                h2 = h2.strip()
                if h1 and h2:
                    col = f"{h1} {h2}"
                elif h2:
                    col = h2
                else:
                    col = h1
                columns.append(col)
            data = rows[8:]
            df = pd.DataFrame(data, columns=columns)
        else:
            columns = []
            for h0, h1 in zip(rows[0], rows[1]):
                h0 = h0.strip()
                h1 = h1.strip()
                if h1 and h0:
                    label = f"{h0} {h1}"
                elif h1:
                    label = h1
                else:
                    label = h0
                columns.append(label)
            data = rows[2:]
            df = pd.DataFrame(data, columns=columns)
            if len(df) > 1 and all([v == "" or pd.isna(v) for v in df.iloc[0].values]):
                df = df.iloc[1:].reset_index(drop=True)
        self._dataframe_cache[cache_key] = df
        return df

    def _find_col(self, df, possible_names):
        for name in possible_names:
            for col in df.columns:
                if normalize_col_name(name) == normalize_col_name(col):
                    return col
        return None

    def get_ca_y1(self, date_y1: QDate):
        if not self.is_valid():
            return None
        try:
            df = self._load_df("CA N-1", header_fusion=True)
            date_cols = [c for c in df.columns if "date" in normalize_col_name(c)]
            if date_cols:
                date_col = date_cols[0]
            else:
                date_col = df.columns[0]
            df[date_col] = pd.to_datetime(df[date_col], dayfirst=True, errors='coerce')
            search_date = pd.to_datetime(date_y1.toPyDate())
            mask = df[date_col].dt.date == search_date.date()
            row = df.loc[mask]
            if row.empty:
                return None
            row = row.iloc[0]
            result = {}
            for key, label in self.COLS_CA_Y1.items():
                col = self._find_col(df, [label])
                if col is not None:
                    val = row[col]
                    result[key] = safe_parse_float(val)
                else:
                    result[key] = None
            return result
        except Exception:
            return None

    def get_value_for_day(self, sheet, day, key, qdate=None):
        if not self.is_valid():
            return None
        try:
            df = self._load_df(sheet, header_fusion=False)
            day_col = df.columns[0]
            match_idx = None
            if qdate is not None:
                for idx, v in enumerate(df[day_col]):
                    d = parse_french_date(str(v))
                    if d and d == qdate.toPyDate():
                        match_idx = idx
                        break
            else:
                for idx, v in enumerate(df[day_col]):
                    d = parse_french_date(str(v))
                    if d and d.day == int(day):
                        match_idx = idx
                        break
            if match_idx is None:
                return None
            row = df.iloc[match_idx]
            label = self.COLS_JOURNEE.get(key)
            if not label:
                return None
            col = self._find_col(df, [label])
            if col is None:
                return None
            value = row[col]
            if key in self.TEXT_ONLY_FIELDS:
                return value
            return safe_parse_float(value)
        except Exception:
            return None

    def try_read_solde_journalier(self, sheet, day, qdate=None):
        val = self.get_value_for_day(sheet, day, "solde_jour_label", qdate=qdate)
        return val, None

    def read_enveloppe_depot(self, sheet, day=None, qdate=None):
        val = self.get_value_for_day(sheet, day, "enveloppe_jour_label", qdate=qdate)
        return val

    def read_total_enveloppe(self, sheet):
        try:
            ws = self._get_ws(sheet)
            value = ws.cell(40, 34).value  # (ligne 40, col 34) = AH40
            return safe_parse_float(value)
        except Exception:
            return 0.0

    def get_journee_data(self, sheet, day, qdate=None):
        if not self.is_valid():
            return None
        try:
            df = self._load_df(sheet, header_fusion=False)
            day_col = df.columns[0]
            match_idx = None
            if qdate is not None:
                for idx, v in enumerate(df[day_col]):
                    d = parse_french_date(str(v))
                    if d and d == qdate.toPyDate():
                        match_idx = idx
                        break
            else:
                for idx, v in enumerate(df[day_col]):
                    d = parse_french_date(str(v))
                    if d and d.day == int(day):
                        match_idx = idx
                        break
            if match_idx is None:
                return None
            row = df.iloc[match_idx]
            result = {}
            for key, label in self.COLS_JOURNEE.items():
                col = self._find_col(df, [label])
                if col is not None:
                    val = row[col]
                    if key in self.TEXT_ONLY_FIELDS:
                        result[key] = val
                    else:
                        result[key] = safe_parse_float(val)
                else:
                    result[key] = None
            return result
        except Exception:
            return None

    def save_journee_data(self, sheet, day, data_dict, qdate=None):
        if not self.is_valid():
            raise Exception("Sheet ou credentials Drive non valides")

        df = self._load_df(sheet, header_fusion=False, from_cache=False)
        ws = self._get_ws(sheet)
        day_col = df.columns[0]
        match_idx = None

        if qdate is not None:
            for idx, v in enumerate(df[day_col]):
                d = parse_french_date(str(v))
                if d and d == qdate.toPyDate():
                    match_idx = idx
                    break
        else:
            for idx, v in enumerate(df[day_col]):
                d = parse_french_date(str(v))
                if d and d.day == int(day):
                    match_idx = idx
                    break
        if match_idx is None:
            raise Exception(f"Ligne non trouvée pour jour {day} ({qdate.toString('dd/MM/yyyy') if qdate else 'sans date'})")

        # Colonnes à modifier (pas la colonne date !)
        for field in self.EDITABLE_FIELDS:
            label = self.COLS_JOURNEE.get(field)
            if not label:
                continue
            col = self._find_col(df, [label])
            if col is None:
                continue
            value = data_dict.get(field, "")
            if field in self.TEXT_ONLY_FIELDS:
                final_val = "" if value is None else str(value)
            else:
                try:
                    fval = safe_parse_float(value)
                    if field == "input_couverts":
                        final_val = int(round(fval))
                    else:
                        final_val = fval
                except Exception:
                    final_val = 0.0
            ws.update_cell(match_idx + 9, df.columns.get_loc(col) + 1, final_val)

        self._dataframe_cache.clear()
        # NE TOUCHE JAMAIS à la colonne de date
