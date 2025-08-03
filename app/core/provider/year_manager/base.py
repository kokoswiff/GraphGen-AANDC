# app/core/year_manager_provider/base.py

import os
import re

class YearManagerProviderBase:
    """
    Provider abstrait pour la gestion des années : effacement/réinitialisation sur Excel ou Drive.
    Les sous-classes implémentent l’accès concret aux fichiers.

    ⚠️ count_data_days doit retourner le nombre de jours où le chiffre d’affaires (CA) est non nul (ni vide, ni zéro),
    sur toutes les feuilles de mois si applicable.
    ⚠️ clear_editable_fields doit effacer SEULEMENT les champs éditables, pas les colonnes date/formules/constantes.
    """

    # --- Liste des mois standardisée, réutilisable partout
    MONTH_SHEETS_FR = [
        "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
        "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"
    ]

    @staticmethod
    def is_excel_file(filepath):
        """
        Renvoie True si le fichier est un Excel (xls/xlsx).
        """
        ext = os.path.splitext(filepath)[-1].lower()
        return ext in ['.xlsx', '.xls']

    @staticmethod
    def is_drive_id(source):
        """
        Détecte si la source semble être un ID Google Drive (simple heuristique).
        """
        return isinstance(source, str) and len(source) > 10

    @staticmethod
    def normalize_year(year):
        """
        Normalise/valide une année (str ou int). Retourne int ou lève ValueError.
        """
        if isinstance(year, int):
            if 2000 <= year <= 2100:
                return year
        if isinstance(year, str) and year.isdigit() and len(year) == 4:
            y = int(year)
            if 2000 <= y <= 2100:
                return y
        raise ValueError("Année invalide")

    @classmethod
    def is_month_sheet(cls, name):
        """
        Vérifie si une feuille Excel correspond à un nom de mois FR (standardisé).
        """
        return name.strip().capitalize() in cls.MONTH_SHEETS_FR

    @staticmethod
    def extract_year_from_filename(filename):
        """
        Essaye d’extraire une année à 4 chiffres d’un nom de fichier.
        """
        m = re.search(r'(\d{4})', os.path.basename(filename))
        return int(m.group(1)) if m else None

    @staticmethod
    def get_previous_month_and_sheet(qdate):
        """
        Donne le nom du mois précédent (ex : pour février retourne janvier).
        """
        mois_fr = [
            "janvier", "février", "mars", "avril", "mai", "juin",
            "juillet", "août", "septembre", "octobre", "novembre", "décembre"
        ]
        month_idx = qdate.month() - 1
        prev_idx = (month_idx - 1) % 12
        prev_month = mois_fr[prev_idx]
        if prev_month == "août":
            prev_sheet = "Aout"
        elif prev_month == "septembre":
            prev_sheet = "Sept"
        else:
            prev_sheet = prev_month.capitalize()
        return prev_sheet

    # --- MÉTHODES MÉTIER À SURCHARGER ---

    def get_year_in_file(self, file_path_or_id):
        """
        Récupère l’année (ex : 2025) actuellement active dans le fichier/feuille.
        À implémenter dans les sous-classes.
        """
        raise NotImplementedError("get_year_in_file doit être implémentée dans le provider concret.")

    def count_data_days(self, file_path_or_id):
        """
        Retourne le nombre de jours où le CA est non nul (ni vide, ni zéro), sur toutes les feuilles mois si applicable.
        À implémenter dans les sous-classes.
        """
        raise NotImplementedError("count_data_days doit être implémentée dans le provider concret.")

    def clear_editable_fields(self, file_path_or_id):
        """
        Vide uniquement les champs éditables sur toutes les feuilles mois (EDITABLE_FIELDS du provider concret).
        Ne touche ni à la date, ni aux formules, ni aux colonnes constantes.
        À implémenter dans les sous-classes.
        """
        raise NotImplementedError("clear_editable_fields doit être implémentée dans le provider concret.")

    def reset_for_year(self, file_path_or_id, year):
        """
        Réinitialise le fichier pour la nouvelle année : efface les données éditables et renseigne l’année cible (en B2 de chaque feuille mois).
        Attention : cette action écrase toutes les anciennes données.
        """
        raise NotImplementedError("reset_for_year doit être implémentée dans le provider concret.")

    def get_display_name(self, file_path_or_id):
        """
        Retourne un nom lisible pour la source (nom fichier ou nom feuille Drive).
        """
        raise NotImplementedError("get_display_name doit être implémentée dans le provider concret.")

