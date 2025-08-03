import pandas as pd
from datetime import datetime
import requests
import re

class GraphManagerProviderBase:
    DEFAULT_LAT = 45.9042
    DEFAULT_LON = 6.4231

    def load_and_prepare_data(self, *args, **kwargs):
        raise NotImplementedError("load_and_prepare_data doit être implémentée dans le provider concret.")

    def _clean_euro(self, val):
        if pd.isna(val):
            return 0
        val = str(val)
        # Retire tous types d'espaces, y compris insécables et spéciaux
        val = re.sub(r'[\s\u202f\u00a0]', '', val)
        val = val.replace("€", "").replace(",", ".").replace("-", "0").strip()
        try:
            return float(val)
        except Exception:
            return 0

    def _get_weather_for_dates(self, dates, lat=None, lon=None, progress=None):
        if progress: progress(35, 100)
        pd_dates = pd.to_datetime(dates).dropna()
        start = pd_dates.min().strftime("%Y-%m-%d")
        today = datetime.now().strftime("%Y-%m-%d")
        end = min(pd_dates.max().strftime("%Y-%m-%d"), today)
        url = (
            f"https://archive-api.open-meteo.com/v1/archive?"
            f"latitude={lat}&longitude={lon}&start_date={start}&end_date={end}"
            "&daily=temperature_2m_max,temperature_2m_min,precipitation_sum"
            "&timezone=Europe%2FParis"
        )
        resp = requests.get(url)
        data = resp.json()
        if "daily" not in data:
            raise RuntimeError(f"Pas de données météo récupérées. Message: {data}")
        df_weather = pd.DataFrame({
            "Date": data["daily"]["time"],
            "TempMax": data["daily"]["temperature_2m_max"],
            "TempMin": data["daily"]["temperature_2m_min"],
            "Pluie": data["daily"]["precipitation_sum"],
        })
        df_weather["Date"] = pd.to_datetime(df_weather["Date"])
        if progress: progress(45, 100)
        return df_weather[["Date", "TempMax", "TempMin", "Pluie"]]

    def postprocess_dataframe(self, df, progress=None, lat=None, lon=None):
        def clean_colname(c):
            return (
                str(c)
                .strip()
                .replace('\ufeff', '')
                .replace('\xa0', ' ')
                .replace('–', '-')
                .replace('’', "'")
                .replace('é', 'e')
                .replace('è', 'e')
                .lower()
            )

        def normalize_label(label):
            label = str(label)
            label = label.lower()
            label = label.replace("é", "e").replace("è", "e")
            label = label.replace("à", "a").replace("ç", "c")
            label = label.replace(",", ".")
            label = label.replace("%", "")
            label = label.replace(" ", "")
            label = label.replace("ca", "")
            label = re.sub(r'[^a-z0-9.]', '', label)
            return label

        # Nettoyage colonnes
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [
                ' '.join([str(x) for x in col if str(x) != 'nan']).strip()
                for col in df.columns
            ]
        df.columns = [clean_colname(c) for c in df.columns]

        mapping = {
            "Date": ["date"],
            "Mois": ["mois"],
            "CA 5,5%": ["5,5", "5,50", "5.5", "55", "0.055"],
            "CA 10%": ["10", "10%", "0.1"],
            "CA 20%": ["20", "20%", "0.2"],
            "CA TTC": ["totalttc", "total ttc", "ttc"],
            "CA Y-1": ["cay-1", "n-1", "y-1"],
            "Couverts": ["couvert"],
            "Pourboires": ["pourboire"],
            "Obypay": ["obypay"],
            "CB net": ["cbnet", "cbz", "cbz caisse"],
            "Mis en compte client": ["misencompte", "compteclient"],
            "Cheques hors compte client": ["chequehors", "chequeshors", "cheque"],
            "Bon cadeau": ["boncadeau"],
            "Especes hors compte client": ["especeshorscompte", "especeshors", "especes"],
        }

        def find_col(hints):
            normalized_cols = {normalize_label(c): c for c in df.columns}
            for h in hints:
                norm_hint = normalize_label(h)
                for ncol, orig_col in normalized_cols.items():
                    if norm_hint in ncol or ncol in norm_hint:
                        return orig_col
            return None

        found_cols = {label: find_col(hints) for label, hints in mapping.items()}

        essentiels = ["Date", "Mois", "CA 5,5%", "CA 10%", "CA 20%", "CA TTC", "Couverts"]
        for i, label in enumerate(essentiels, 1):
            if found_cols[label] is None:
                if label == "Mois" and found_cols["Date"] is not None:
                    date_col = found_cols["Date"]
                    df["mois"] = df[date_col].dt.strftime("%B")
                    found_cols["Mois"] = "mois"
                else:
                    raise ValueError(
                        f"Colonne essentielle absente : {label}. Vérifie bien l'intitulé dans l'Excel ou Google Sheets."
                    )
            if progress: progress(12 + i, 100)

        date_col = found_cols["Date"]
        mois_col = found_cols["Mois"]
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df = df.dropna(subset=[date_col])
        if progress: progress(22, 100)

        # Nettoie toutes les colonnes monétaires MAPPÉES
        num_labels = [
            "CA 5,5%", "CA 10%", "CA 20%", "CA TTC", "CA Y-1", "Couverts", "Pourboires", "Obypay",
            "CB net", "Mis en compte client", "Cheques hors compte client", "Bon cadeau", "Especes hors compte client"
        ]
        for key in num_labels:
            col = found_cols.get(key)
            if col and col in df.columns:
                if df[col].dtype == 'O':
                    df[col] = df[col].apply(self._clean_euro)

        # Mapping explicite des CA et autres, même si source absente
        for key in ["CA 5,5%", "CA 10%", "CA 20%", "CA TTC"]:
            colname = found_cols[key]
            if colname and colname in df.columns:
                df[key] = df[colname]
            else:
                df[key] = pd.NA

        df["CA Cumulé"] = df["CA TTC"].cumsum()
        df["Panier Moyen"] = df["CA TTC"] / df[found_cols["Couverts"]].replace(0, pd.NA)
        df["CA/Couvert"] = df["CA TTC"] / df[found_cols["Couverts"]].replace(0, pd.NA)

        # Pourboires
        if found_cols["Pourboires"]:
            df["% Pourboire"] = 100 * df[found_cols["Pourboires"]] / df["CA TTC"]
        else:
            df["% Pourboire"] = 0
        if progress: progress(30, 100)

        paiements_data = {}
        for label in [
            "Obypay",
            "CB net",
            "Mis en compte client",
            "Cheques hors compte client",
            "Bon cadeau",
            "Especes hors compte client",
        ]:
            col = found_cols[label]
            if col:
                paiements_data[label] = df[col]
            else:
                paiements_data[label] = [0] * len(df)
        if progress: progress(35, 100)

        df["Mois"] = df[mois_col]
        df["Année"] = df[date_col].dt.year

        # Météo dynamique
        if progress: progress(36, 100)
        if progress:
            progress(37, 100)
        _lat = lat if lat is not None else self.DEFAULT_LAT
        _lon = lon if lon is not None else self.DEFAULT_LON
        df_weather = self._get_weather_for_dates(
            df[date_col], lat=_lat, lon=_lon, progress=progress
        )
        if progress:
            progress(45, 100)
        df = df.merge(df_weather, left_on=date_col, right_on="Date", how="left")
        df.drop("Date_y", axis=1, inplace=True, errors="ignore")
        df.rename(columns={"Date_x": "Date"}, inplace=True)
        if progress: progress(49, 100)
        if progress:
            progress(50, 100)

        return df, found_cols, paiements_data
