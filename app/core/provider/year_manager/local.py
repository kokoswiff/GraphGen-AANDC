import os
import pandas as pd
import win32com.client as win32
from .base import YearManagerProviderBase
from app.core.provider.data_entry.local import LocalDataEntryProvider

class LocalYearManagerProvider(YearManagerProviderBase):
    COLS_JOURNEE = LocalDataEntryProvider.COLS_JOURNEE
    TEXT_FIELDS = LocalDataEntryProvider.TEXT_FIELDS
    EDITABLE_FIELDS = [
        "input_55", "input_10", "input_20", "input_couverts", "input_gobelet",
        "input_caisse", "input_tip", "input_total_z_tpe", "input_compte_client", "input_cheques_hors",
        "input_obypay", "input_boncadeau", "input_especes_hors", "input_cb", "input_cheque",
        "input_especes", "input_virement", "input_nom_comptes", "input_depot_especes", "input_depot_cheque",
        "input_depot_tickets", "input_facture_espece", "input_info_facture"
    ]

    def __init__(self, excel_path):
        self.excel_path = excel_path

    def is_valid(self):
        return os.path.isfile(self.excel_path) and self.excel_path.lower().endswith(('.xls', '.xlsx'))

    def get_display_name(self, file_path_or_id=None):
        path = file_path_or_id or self.excel_path
        return os.path.basename(path) if path else "(aucun fichier)"

    def _month_sheets(self):
        xl = pd.ExcelFile(self.excel_path)
        return [sheet for sheet in xl.sheet_names if self.is_month_sheet(sheet)]

    def get_year_in_file(self, file_path_or_id=None):
        path = file_path_or_id or self.excel_path
        sheets = self._month_sheets()
        if not sheets:
            return None
        sheet = sheets[0]
        try:
            df = pd.read_excel(path, sheet_name=sheet, header=None)
            val = df.iloc[1, 1]  # B2
            year = str(val)
            if year.isdigit() and len(year) == 4:
                return int(year)
            else:
                raise ValueError("Année non trouvée dans la cellule B2.")
        except Exception:
            return None

    def count_data_days(self, file_path_or_id=None):
        path = file_path_or_id or self.excel_path
        sheets = self._month_sheets()
        total = 0
        for sheet in sheets:
            try:
                df = pd.read_excel(path, sheet_name=sheet, header=6)
                col_check = self.COLS_JOURNEE.get("input_55", "Recettes journalières")
                if col_check in df.columns and isinstance(df.iloc[0][col_check], str):
                    if "5,5%" in df.iloc[0].to_string() or "TOTAL" in df.iloc[0].to_string():
                        df = df.iloc[1:].reset_index(drop=True)
                colname = self.COLS_JOURNEE.get("input_total_ttc", None)
                if colname is None or colname not in df.columns:
                    colname = list(df.columns)[0]
                def to_float(val):
                    if pd.isna(val) or str(val).strip() == "":
                        return 0.0
                    try:
                        return float(str(val).replace('€', '').replace(' ', '').replace(',', '.').strip())
                    except Exception:
                        return 0.0
                vals = df[colname].apply(to_float)
                count = (vals != 0).sum()
                total += int(count)
            except Exception as e:
                print(f"[count_data_days] Erreur dans la feuille {sheet} : {e}")
                continue
        return total

    def clear_editable_fields(self, file_path_or_id=None, target_year=None):
        """
        Vide toutes les cellules éditables (EDITABLE_FIELDS) sur toutes les feuilles « mois ».
        Si target_year est renseigné, écrit aussi l’année dans la cellule B2.
        """
        path = file_path_or_id or self.excel_path
        import shutil
        bak = path + ".bak"
        if not os.path.exists(bak):
            shutil.copy2(path, bak)

        excel = win32.Dispatch('Excel.Application')
        excel.Visible = False
        excel.ScreenUpdating = False
        excel.DisplayAlerts = False
        excel.Calculation = -4135  # xlCalculationManual

        wb = excel.Workbooks.Open(os.path.abspath(path))
        try:
            for ws in wb.Worksheets:
                name = ws.Name.strip().capitalize()
                if not self.is_month_sheet(name):
                    continue

                df = pd.read_excel(path, sheet_name=name, header=6)
                col_mapping = {col: idx + 1 for idx, col in enumerate(df.columns)}
                row_start = 8  # header=6 → Excel row 8
                row_end = row_start + len(df) - 1
                if row_end < row_start:
                    continue

                # Liste des colonnes à vider
                col_indices = [
                    col_mapping.get(self.COLS_JOURNEE.get(field))
                    for field in self.EDITABLE_FIELDS
                    if self.COLS_JOURNEE.get(field) in col_mapping
                ]
                for col_idx in col_indices:
                    rng = ws.Range(ws.Cells(row_start, col_idx), ws.Cells(row_end, col_idx))
                    rng.Value = ""  # Vide toute la colonne d'un coup

                # Modifier l’année si précisé
                if target_year is not None:
                    ws.Cells(2, 2).Value = str(target_year)

            wb.Save()
        finally:
            wb.Close(False)
            excel.Calculation = -4105  # xlCalculationAutomatic
            excel.ScreenUpdating = True
            excel.DisplayAlerts = True
            excel.Quit()
            del excel

    def reset_for_year(self, file_path_or_id, year):
        """
        Vide toutes les données éditables ET écrit l’année cible dans B2 de chaque feuille mois.
        """
        self.clear_editable_fields(file_path_or_id, target_year=year)
