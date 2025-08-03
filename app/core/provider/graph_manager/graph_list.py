# graph_list.py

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
    facetgrid_ca_temp_couverts_pluie,
)

GRAPH_LIST = [
    ("Cumul journalier du chiffre d'affaires", "ca_journalier_cumule", ca_journalier_cumule),
    ("Évolution mensuelle du CA", "ca_par_mois", ca_par_mois),
    ("Évolution des paiements par mode", "evolution_paiements", evolution_paiements),
    ("CA par taux de TVA / mois", "ca_par_tva_mois", ca_par_tva_mois),
    ("Panier moyen mensuel", "panier_moyen_par_mois", panier_moyen_par_mois),
    ("Panier moyen journalier", "panier_moyen_journalier", panier_moyen_journalier),
    ("Distribution CA par jour de la semaine", "boxplot_jour_semaine", boxplot_jour_semaine),
    ("Carte d'activité hebdo (heatmap)", "heatmap_activite", heatmap_activite),
    ("Distribution du ticket moyen par mois", "violin_ticket_moyen", violin_ticket_moyen),
    ("Lien entre ticket et couverts (scatter)", "scatter_ticket_vs_couverts", scatter_ticket_vs_couverts),
    ("Calendrier des jours actifs (heatmap)", "calendar_heatmap", calendar_heatmap),
    ("Impact de la météo sur le CA", "ca_vs_meteo", ca_vs_meteo),
    ("Analyse croisée CA / Température / Couverts / Pluie", "facetgrid_ca_temp_couverts_pluie", facetgrid_ca_temp_couverts_pluie),
]
