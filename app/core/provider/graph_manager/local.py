# app/core/graph_manager_provider/local.py

import os
import pandas as pd
from .base import GraphManagerProviderBase

class LocalGraphManagerProvider(GraphManagerProviderBase):
    """
    Provider pour la gestion des données graphiques en mode LOCAL.
    Lit et prépare les données à partir d’un fichier Excel local,
    puis délègue tout le reste à la classe de base.
    """

    def __init__(self, excel_file=None):
        self.excel_file = excel_file

    def load_and_prepare_data(self, progress=None, lat=None, lon=None):
        excel_file = self.excel_file
        if not excel_file:
            # Valeurs par défaut à adapter si besoin
            chemin_dossier = r"C:\Users\Koko\Desktop\Python\AANDC\data"
            nom_fichier = "Caisse titina 2025 MAJ.xlsx"
            excel_file = os.path.join(chemin_dossier, nom_fichier)

        df = pd.read_excel(excel_file, sheet_name="Données", header=[0, 1])
        return self.postprocess_dataframe(df, progress=progress, lat=lat, lon=lon)
