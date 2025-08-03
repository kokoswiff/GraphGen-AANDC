import pandas as pd
import numpy as np
import psycopg2
import datetime
import json

EXCEL_PATH = r"C:\Users\Koko\Desktop\Python\AANDC\data\Caisse titina 2025 MAJ.xlsx"
CONFIG_PATH = r"C:\Users\Koko\Desktop\Python\AANDC\config\config.json"

COLS_SQL = [
    "date_operation", "numero_jour", "recettes_55", "recettes_10", "recettes_20", "total_ttc",
    "total_ht", "couverts", "ca_y1", "date_y1", "tendance", "pourboires", "pourboires_cb", "total_cb",
    "cb_net", "reste_encaissement_solder", "mise_compte_client", "cheques_hors_compte", "obypay",
    "bon_cadeau", "especes_hors_compte", "cc_solde_cb", "cc_solde_cheque", "cc_solde_especes",
    "cc_solde_virement", "nom_comptes_solde", "depot_especes", "depot_cheque", "depot_tickets",
    "facture_espece", "info_facture", "solde_journalier", "enveloppe_depot", "gobelet_variation"
]

MAPPING = {
    "Unnamed: 0": "date_operation",
    "Jour": "numero_jour",
    "Recettes journalières": "recettes_55",
    "Unnamed: 3": "recettes_10",
    "Unnamed: 4": "recettes_20",
    "Unnamed: 5": "total_ttc",
    "Unnamed: 6": "ca_y1",
    "Unnamed: 7": "date_y1",
    "Unnamed: 8": "tendance",
    "Unnamed: 9": "total_ht",
    "Unnamed: 10": "couverts",
    "Pourboires": "pourboires",
    "Unnamed: 12": "pourboires_cb",
    "CB": "total_cb",
    "CB ": "total_cb",
    "Total Z TPE (= CB en banque)": "total_cb",
    "Unnamed: 14": "cb_net",
    "Reste encaissement à solder": "reste_encaissement_solder",
    "Mis en compte client": "mise_compte_client",
    "Cheques hors compte client": "cheques_hors_compte",
    "Obypay": "obypay",
    "bon cadeau": "bon_cadeau",
    "Especes hors compte client": "especes_hors_compte",
    "compte client soldé - CB": "cc_solde_cb",
    "compte client soldé - cheque": "cc_solde_cheque",
    "compte client soldé - especes": "cc_solde_especes",
    "compte client soldé - virement": "cc_solde_virement",
    "Nom du ou des comptes soldés": "nom_comptes_solde",
    "Dépots espèces à la banque": "depot_especes",
    "Dépôts chèques à la banque": "depot_cheque",
    "Dépôts tickets resto": "depot_tickets",
    "Facture payée en espèces": "facture_espece",
    "INFORMATION Facture payée en espèces": "info_facture",
    "Solde journalier": "solde_journalier",
    "ENVELOPPE DEPOT": "enveloppe_depot",
    "Gobelet+/-": "gobelet_variation"
}
MOIS_FEUILLES = [
    "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
    "Juillet", "Aout", "Sept", "Octobre", "Novembre", "Décembre"
]

def load_postgres_url_from_config(config_path):
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
    return config.get("POSTGRES_URL") or config.get("postgres_url") or config.get("database_url")

def excel_float_to_date(val):
    if pd.isna(val):
        return None
    if isinstance(val, (float, int, np.floating, np.integer)):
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

def clean_float(val):
    if val is None:
        return None
    try:
        if isinstance(val, (float, int, np.floating, np.integer)):
            if pd.isna(val):
                return None
            if abs(val) > 1e8:
                return None
            return float(val)
        strval = str(val).replace("€", "").replace(" ", "").replace("\u202f", "")
        strval = strval.replace(",", ".").strip()
        if strval in ["", "nan", "-", "None", "NONE"]:
            return None
        res = float(strval)
        if abs(res) > 1e8:
            return None
        return res
    except Exception:
        return None

def clean_value(val, typ):
    if typ == "DATE":
        return excel_float_to_date(val)
    if typ == "INTEGER":
        try:
            res = float(str(val).replace("€", "").replace(",", ".").replace(" ", ""))
            if res > 99999 or res < 0: return None
            return int(res)
        except: return None
    if typ == "FLOAT":
        return clean_float(val)
    if typ == "TEXT":
        if pd.isna(val): return None
        return str(val)
    return val

def get_pg_types():
    return {
        "date_operation": "DATE",
        "numero_jour": "INTEGER",
        "recettes_55": "FLOAT",
        "recettes_10": "FLOAT",
        "recettes_20": "FLOAT",
        "total_ttc": "FLOAT",
        "total_ht": "FLOAT",
        "couverts": "INTEGER",
        "ca_y1": "FLOAT",
        "date_y1": "DATE",
        "tendance": "FLOAT",
        "pourboires": "FLOAT",
        "pourboires_cb": "FLOAT",
        "total_cb": "FLOAT",
        "cb_net": "FLOAT",
        "reste_encaissement_solder": "FLOAT",
        "mise_compte_client": "FLOAT",
        "cheques_hors_compte": "FLOAT",
        "obypay": "FLOAT",
        "bon_cadeau": "FLOAT",
        "especes_hors_compte": "FLOAT",
        "cc_solde_cb": "FLOAT",
        "cc_solde_cheque": "FLOAT",
        "cc_solde_especes": "FLOAT",
        "cc_solde_virement": "FLOAT",
        "nom_comptes_solde": "TEXT",
        "depot_especes": "FLOAT",
        "depot_cheque": "FLOAT",
        "depot_tickets": "FLOAT",
        "facture_espece": "FLOAT",
        "info_facture": "TEXT",
        "solde_journalier": "FLOAT",
        "enveloppe_depot": "FLOAT",
        "gobelet_variation": "FLOAT"
    }

def read_all_month_sheets(xls_path):
    xl = pd.ExcelFile(xls_path)
    mois_sheets = [s for s in xl.sheet_names if s.strip().capitalize() in [m.capitalize() for m in MOIS_FEUILLES]]
    return mois_sheets

def process_month(sheet_name, xls_path):
    df_raw = pd.read_excel(xls_path, sheet_name=sheet_name, header=6)
    # Harmonisation colonne CB
    df_raw.columns = [
        c.replace("Total Z TPE (= CB en banque)", "CB")
         .replace("Total Z TPE ( = CB en banque)", "CB")
         .replace("CB ", "CB")
         .strip()
        for c in df_raw.columns
    ]
    # Supprime les lignes texte/titre sur CB
    if "CB" in df_raw.columns:
        while len(df_raw) > 0 and isinstance(df_raw["CB"].iloc[0], str):
            df_raw = df_raw.iloc[1:].reset_index(drop=True)
    # Mapping (clé "CB" → "total_cb")
    df = df_raw.rename(columns=lambda x: MAPPING.get(str(x).strip(), str(x).strip()))
    total_rows = len(df)
    types = get_pg_types()
    for col in COLS_SQL:
        if col in df.columns:
            if types[col] == "FLOAT":
                df[col] = df[col].apply(clean_float)
            else:
                df[col] = df[col].apply(lambda v: clean_value(v, types[col]))
        else:
            df[col] = None
    df = df[[col for col in COLS_SQL]]
    # Critères de ligne valide
    before = len(df)
    df = df[df["total_ttc"].notnull() & (df["total_ttc"] > 0)]
    df = df[df["date_operation"].notnull()]
    df = df[df["numero_jour"].notnull()]
    after = len(df)
    ignored = before - after
    return df, total_rows, ignored

def insert_into_pg(df, conn_str):
    if df.empty:
        return
    conn = psycopg2.connect(conn_str)
    cur = conn.cursor()
    for _, row in df.iterrows():
        vals = [row.get(c, None) for c in COLS_SQL]
        placeholders = ",".join(["%s"]*len(COLS_SQL))
        sql = f"INSERT INTO journee ({','.join(COLS_SQL)}) VALUES ({placeholders})"
        try:
            cur.execute(sql, vals)
        except Exception:
            continue
    conn.commit()
    cur.close()
    conn.close()

if __name__ == "__main__":
    POSTGRES_URL = load_postgres_url_from_config(CONFIG_PATH)
    mois_sheets = read_all_month_sheets(EXCEL_PATH)
    recap = []
    for sheet in mois_sheets:
        df, total_rows, ignored = process_month(sheet, EXCEL_PATH)
        n_inserted = len(df)
        insert_into_pg(df, POSTGRES_URL)
        recap.append((sheet, n_inserted, ignored))
    for sheet, n_inserted, ignored in recap:
        print(f"{sheet}: {n_inserted} lignes enregistrées, {ignored} lignes ignorées.")
