# app/core/graph_manager_provider/postgres.py

import pandas as pd
import psycopg2
from .base import GraphManagerProviderBase

class PostgresGraphManagerProvider(GraphManagerProviderBase):
    """
    Provider pour la gestion des données graphiques depuis une base PostgreSQL distante.
    """
    def __init__(self, conn_str):
        self.conn_str = conn_str

    def load_and_prepare_data(self, progress=None, lat=None, lon=None):
        # 1. Connexion et lecture de la table
        if progress: progress(5, 100)
        conn = psycopg2.connect(self.conn_str)
        query = "SELECT * FROM journee"
        df = pd.read_sql_query(query, conn)
        conn.close()
        if progress: progress(15, 100)

        # 2. Prétraitements nécessaires : conversion des dates, types numériques, etc.
        # On force la colonne Date au bon format (nommé date_operation ici)
        df["date_operation"] = pd.to_datetime(df["date_operation"], errors="coerce")
        df = df.dropna(subset=["date_operation"])

        # Pour compatibilité avec les anciens providers : on alias les colonnes clés
        # (tu peux faire des mappings automatiques ici si besoin)
        df = df.rename(columns={
            "date_operation": "Date",
            "numero_jour": "Jour",
            "recettes_55": "CA 5,5%",
            "recettes_10": "CA 10%",
            "recettes_20": "CA 20%",
            "total_ttc": "CA TTC",
            "total_ht": "CA HT",
            "couverts": "Couverts",
            "pourboires": "Pourboires",
            "pourboires_cb": "Pourboires CB",
            # Ajoute ici les colonnes supplémentaires à mapper si besoin
        })
        # Tu peux ajouter d'autres mappings pour compatibilité graphique ici

        # 3. Pipeline standard
        # Ici, tu relies au pipeline du provider de base pour profiter du traitement existant
        return self.postprocess_dataframe(df, progress=progress, lat=lat, lon=lon)
