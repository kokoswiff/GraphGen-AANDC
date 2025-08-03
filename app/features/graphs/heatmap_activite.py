import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd
import numpy as np

def export(df, found_cols, paiements_data, output_dir, filename=None):
    date_col = found_cols.get("Date", "Date")
    ca_col = "CA TTC"
    couvert_col = found_cols.get("Couverts", "Couverts")

    # Conversion
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col])
    df = df[df[ca_col].notnull() & (df[ca_col] > 0) & df[couvert_col].notnull() & (df[couvert_col] > 0)]

    mois_fr = ["Janv.", "Févr.", "Mars", "Avril", "Mai", "Juin",
               "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."]
    jours_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]

    df["Mois"] = df[date_col].dt.month
    df["JourSemaine"] = df[date_col].dt.dayofweek.apply(lambda i: jours_fr[i])

    # Tableaux croisés pour chaque indicateur
    pivot_ca = pd.pivot_table(df, index="JourSemaine", columns="Mois", values=ca_col, aggfunc="mean")
    pivot_couv = pd.pivot_table(df, index="JourSemaine", columns="Mois", values=couvert_col, aggfunc="mean")
    pivot_count = pd.pivot_table(df, index="JourSemaine", columns="Mois", values=ca_col, aggfunc="count")
    pivot_ticket = pivot_ca / pivot_couv

    # Axes complets
    pivot_ca = pivot_ca.reindex(index=jours_fr, columns=range(1, 13))
    pivot_couv = pivot_couv.reindex(index=jours_fr, columns=range(1, 13))
    pivot_ticket = pivot_ticket.reindex(index=jours_fr, columns=range(1, 13))
    pivot_count = pivot_count.reindex(index=jours_fr, columns=range(1, 13))

    mois_dict = {i+1: m for i, m in enumerate(mois_fr)}
    mois_labels = [mois_dict.get(m, "") for m in pivot_ca.columns]

    z = pivot_ca.values
    hovertext = np.empty_like(z, dtype=object)
    annot_text = np.empty_like(z, dtype=object)

    for i in range(z.shape[0]):
        for j in range(z.shape[1]):
            ca = pivot_ca.iloc[i, j]
            couv = pivot_couv.iloc[i, j]
            n_jours = pivot_count.iloc[i, j]
            ticket = pivot_ticket.iloc[i, j]
            if not (np.isnan(ca) or np.isnan(couv) or np.isnan(n_jours)):
                annot_text[i, j] = f"<b>{couv:.0f} cvts</b><br>{ticket:.1f} €"
                hovertext[i, j] = (
                    f"CA moyen : {ca:,.0f} €<br>"
                    f"Nb jours ouverts : {int(n_jours)}"
                )
            else:
                annot_text[i, j] = ""
                hovertext[i, j] = "<span style='color:#888;'>Aucune donnée</span>"

    fig = go.Figure(data=go.Heatmap(
        z=z,
        x=mois_labels,
        y=jours_fr,
        colorscale="YlGnBu",
        colorbar=dict(
            title="CA moyen (€)",
            tickfont=dict(size=13)
        ),
        zmin=np.nanmin(z),
        zmax=np.nanmax(z),
        text=hovertext,
        hoverinfo='text',
        showscale=True,
    ))

    # Ajout d’annotations dans chaque case (toujours visibles)
    for i, jour in enumerate(jours_fr):
        for j, mois in enumerate(mois_labels):
            if annot_text[i, j]:
                fig.add_annotation(
                    x=mois,
                    y=jour,
                    text=annot_text[i, j],
                    showarrow=False,
                    font=dict(size=13, color="#223"),
                    xanchor="center", yanchor="middle",
                    align="center",
                    opacity=0.94,
                    bgcolor="rgba(255,255,255,0.18)"
                )

    fig.update_layout(
        title="<b>CA MOYEN PAR MOIS ET JOUR DE LA SEMAINE</b><br>"
              "<span style='font-size:15px;color:#888;'>Couleur : CA moyen — Case : couverts moyens et ticket moyen</span>",
        xaxis=dict(title="Mois", tickfont=dict(size=14)),
        yaxis=dict(title="Jour de la semaine", tickfont=dict(size=14)),
        font=dict(family="Roboto, sans-serif", size=15, color="#222"),
        plot_bgcolor="rgba(252,252,255,1)",
        margin=dict(t=98, l=95, r=20, b=90),
        hovermode='closest',
        annotations=[
            *fig.layout.annotations,
            dict(
                text=("<b>Lecture :</b> Plus la case est foncée, plus la recette moyenne est élevée.<br>"
                      "Chaque case : <b>couverts moyens</b> et <b>ticket moyen (€)</b>.<br>"
                      "<span style='color:#888;'>Survol : CA moyen et nombre de jours ouverts.</span>"),
                showarrow=False,
                xref="paper", yref="paper",
                x=0.5, y=-0.21, xanchor='center', yanchor='top',
                font=dict(size=13, color="#444"),
                align="center"
            )
        ],
    )

    # Nom du fichier de sortie dynamique
    if filename is None:
        filename = "heatmap_ca_couverts_ticket.html"
    filepath = os.path.join(output_dir, filename)

    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],  # Base du nom dynamique
            'height': 670,
            'width': 1220,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
