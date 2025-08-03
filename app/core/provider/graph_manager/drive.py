import pandas as pd
from .base import GraphManagerProviderBase
import gspread

class DriveGraphManagerProvider(GraphManagerProviderBase):
    def __init__(self, sheet_id=None, worksheet_name="Données", credentials=None):
        self.sheet_id = sheet_id
        self.worksheet_name = worksheet_name
        self.credentials = credentials

    def load_and_prepare_data(self, progress=None, lat=None, lon=None):
        if not self.sheet_id or self.credentials is None:
            raise ValueError("sheet_id et credentials requis pour Google Sheets (gspread).")
        gc = gspread.authorize(self.credentials)
        sh = gc.open_by_key(self.sheet_id)
        ws = sh.worksheet(self.worksheet_name)
        rows = ws.get_all_values()
        if len(rows) < 2:
            raise ValueError("Le sheet ne contient pas assez de lignes pour lire l'entête.")
        headers = rows[1]
        data = rows[2:]

        # Correction colonne vide ou bruitée
        if headers[0].strip() == '' or headers[0].lower().strip() not in ('date', 'dates'):
            headers[0] = 'Date'
        for idx in range(1, len(headers)):
            if headers[idx].strip() == '':
                headers[idx] = f"__VIDE_{idx}__"
        df = pd.DataFrame(data, columns=headers)
        df = df.replace("", pd.NA)

        # Nettoie tous les noms de colonnes
        def clean_colname(c):
            return str(c).strip().replace('\ufeff','').replace('\xa0',' ').replace('–','-').replace('’',"'")
        df.columns = [clean_colname(c) for c in df.columns]

        # Drop les colonnes __VIDE
        cols_to_drop = [c for c in df.columns if c.startswith("__VIDE_")]
        df = df.drop(columns=cols_to_drop)

        # Forçage explicite colonne Date
        date_cols = [c for c in df.columns if c.lower() == "date"]
        if date_cols and date_cols[0] != "Date":
            df.rename(columns={date_cols[0]: "Date"}, inplace=True)

        # Parsing robuste des dates (dayfirst=True = format FR)
        df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
        df = df.dropna(subset=["Date"])

        # Conversion automatique des colonnes num (objets)
        for col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].str.replace("€", "", regex=False)\
                                 .str.replace(",", ".", regex=False)\
                                 .str.replace(" ", "", regex=False)\
                                 .str.replace("-", "0", regex=False)
                df[col] = pd.to_numeric(df[col], errors="ignore")

        return self.postprocess_dataframe(df, progress=progress, lat=lat, lon=lon)
