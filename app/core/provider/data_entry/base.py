import os
import pandas as pd

class DataEntryProviderBase:
    """
    Provider abstrait : définit toute la logique métier/commun.
    Les sous-classes ne font que fournir les accès aux données brutes.
    """

    # ----- Fonctions outils euro -----
    @staticmethod
    def format_euro(val):
        try:
            num = float(str(val).replace('€', '').replace(',', '.').strip())
            return f"{num:,.2f} €"
        except Exception:
            return str(val)

    @staticmethod
    def strip_euro(text):
        return text.replace('€', '').replace(' ', '').replace(',', '.').strip()

    # ----- Logique calculs/métiers génériques -----
    def update_total_ttc(self, v55, v10, v20):
        total = v55 + v10 + v20
        ht_55 = v55 / 1.055 if v55 else 0.0
        ht_10 = v10 / 1.10 if v10 else 0.0
        ht_20 = v20 / 1.20 if v20 else 0.0
        total_ht = ht_55 + ht_10 + ht_20
        return total, total_ht

    def update_cb_net(self, ztpe, tip, caisse):
        cb_net = ztpe - tip - caisse
        return cb_net

    def update_reste_encaissement(
        self, total_ttc, cb_net, compte_client, cheque_hors, obypay, boncadeau,
        especes_hors, facture_espece, especes
    ):
        reste = (
            total_ttc - cb_net - compte_client - cheque_hors - obypay -
            boncadeau - especes_hors - facture_espece - especes
        )
        reste = round(reste, 2)
        return reste

    def update_solde_journalier(
        self, solde_excel, total_ttc, cb_net, compte_client, cheque_hors,
        obypay, boncadeau, especes_hors, facture_espece
    ):
        solde_calcule = (
            solde_excel + total_ttc - cb_net - compte_client - cheque_hors -
            obypay - boncadeau - especes_hors - facture_espece
        )
        return solde_calcule

    def update_enveloppe_depot(
        self, cheque_hors, especes_hors, depot_especes, depot_cheque, valeur_ah40=None
    ):
        enveloppe = cheque_hors + especes_hors - depot_especes - depot_cheque
        total_enveloppe = enveloppe + (valeur_ah40 or 0)
        return enveloppe, total_enveloppe

    @staticmethod
    def get_previous_month_and_sheet(qdate):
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

    # ------ Fonctions d’accès aux données, à implémenter dans les providers ------
    def is_valid(self): raise NotImplementedError
    def get_path_display(self): raise NotImplementedError
    def get_ca_y1(self, date_y1): raise NotImplementedError
    def try_read_solde_journalier(self, sheet, day, qdate=None): raise NotImplementedError
    def read_cell(self, sheet, col, row): raise NotImplementedError

    def get_journee_data(self, sheet, day, qdate=None):
        """
        Retourne un dict de toutes les valeurs connues pour le jour (None si rien trouvé).
        À implémenter dans les sous-classes.
        """
        raise NotImplementedError

    def save_journee_data(self, sheet, day, data_dict, qdate=None):
        """
        Enregistre les valeurs de la journée pour le provider donné.
        À implémenter dans les sous-classes.
        """
        raise NotImplementedError("save_journee_data doit être implémentée dans la sous-classe.")
