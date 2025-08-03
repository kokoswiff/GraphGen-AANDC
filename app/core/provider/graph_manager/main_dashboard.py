import os
import re

# --- FONCTION DE PRECHARGEMENT POUR SPLASH ---
def preload_heavy_libs():
    """
    À appeler dans un thread secondaire pour précharger les gros modules (sans UI !)
    """
    import pandas as pd
    import numpy as np
    import requests
    import plotly
    import openpyxl
    import gspread
    import gspread_dataframe
    import google_auth_oauthlib
    import googleapiclient.discovery
    print("[PRELOAD] Libs lourdes importées.")


# --- Import modules graphiques ---
from app.features.graphs import (
    ca_journalier_cumule,
    ca_par_mois,
    evolution_paiements,
    ca_par_tva_mois,
    panier_moyen_par_mois,
    panier_moyen_journalier,
    boxplot_jour_semaine,
    heatmap_activite,
    violin_ticket_moyen,
    scatter_ticket_vs_couverts,
    calendar_heatmap,
    ca_vs_meteo,
    facetgrid_ca_temp_couverts_pluie
)

GRAPHS = {
    "ca_journalier_cumule": ca_journalier_cumule,
    "ca_par_mois": ca_par_mois,
    "evolution_paiements": evolution_paiements,
    "ca_par_tva_mois": ca_par_tva_mois,
    "panier_moyen_par_mois": panier_moyen_par_mois,
    "panier_moyen_journalier": panier_moyen_journalier,
    "boxplot_jour_semaine": boxplot_jour_semaine,
    "heatmap_activite": heatmap_activite,
    "violin_ticket_moyen": violin_ticket_moyen,
    "scatter_ticket_vs_couverts": scatter_ticket_vs_couverts,
    "calendar_heatmap": calendar_heatmap,
    "ca_vs_meteo": ca_vs_meteo,
    "facetgrid_ca_temp_couverts_pluie": facetgrid_ca_temp_couverts_pluie,
}

def sanitize_filename(filename):
    # Remplace / ou \ par _ (pas de sous-dossier, noms valides partout)
    return re.sub(r'[\\/]+', '_', filename)

def generate_graphs(
    provider,                # <-- Instance du provider (ex: LocalGraphManagerProvider)
    outdir,
    graphs_selected,         # Liste des labels (ex: ["ca_journalier_cumule", ...])
    outnames,
    progress=None,
    lat=None,
    lon=None
):
    """
    Génère les graphiques sélectionnés à partir du provider (local/drive).
    Args:
        provider: instance du provider (LocalGraphManagerProvider, DriveGraphManagerProvider, ...)
        outdir: dossier où enregistrer les graphiques (local ou virtuel)
        graphs_selected: liste des labels (correspondant aux clés de GRAPHS)
        outnames: liste des fichiers de sortie HTML
        progress: callback progression (optionnel)
        lat/lon: coordonnées GPS pour la météo (optionnel)
    """
    # 1. Préparation des données via le provider
    def prep_progress(i, total):
        if progress:
            percent = int(i / total * 50)
            progress(percent, 100)

    try:
        # Nouvelle signature : PAS de excel_file ici, il est stocké dans le provider
        df, found_cols, paiements_data = provider.load_and_prepare_data(
            lat=lat,
            lon=lon,
            progress=prep_progress
        )
    except Exception as e:
        print("=" * 27 + "\nErreur pendant la génération des graphiques :")
        import traceback
        traceback.print_exc()
        raise e

    # 2. Génération des graphiques (50 à 100%)
    total = len(graphs_selected)
    for idx, (graph_label, outname) in enumerate(zip(graphs_selected, outnames)):
        graph_mod = GRAPHS[graph_label]
        safe_outname = sanitize_filename(outname)
        out_path = os.path.join(outdir, safe_outname)
        try:
            # Essaye d'abord export(..., filename=...)
            graph_mod.export(df, found_cols, paiements_data, outdir, filename=safe_outname)
        except TypeError:
            # Fallback modules sans param filename
            graph_mod.export(df, found_cols, paiements_data, outdir)
            gen_files = [f for f in os.listdir(outdir) if f.endswith(".html")]
            if safe_outname not in gen_files and gen_files:
                gen_files.sort(key=lambda f: os.path.getmtime(os.path.join(outdir, f)), reverse=True)
                last_html = gen_files[0]
                try:
                    os.replace(os.path.join(outdir, last_html), out_path)
                except Exception as err:
                    print(f"[WARNING] Échec du renommage de {last_html} vers {safe_outname} : {err}")
        if progress:
            percent = 50 + int(50 * (idx + 1) / total)
            progress(percent, 100)
    if progress:
        progress(100, 100)
    return True
