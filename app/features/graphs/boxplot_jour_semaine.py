import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd

def export(df, found_cols, paiements_data, output_dir, filename=None):
    """
    Exporte le boxplot recettes/jour semaine au format HTML (nom dynamique !)
    Args:
        df: DataFrame source déjà préparé
        found_cols: mapping des colonnes
        paiements_data: unused here
        output_dir: dossier cible pour le HTML
        filename: nom du fichier HTML de sortie (dynamique, ex : "graphique_toto.html")
    """
    date_col = found_cols.get("Date", "Date")
    ca_col = "CA TTC"

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col])

    jours_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    day_colors = [
        "#286EE6",  # Lundi - bleu
        "#43B244",  # Mardi - vert
        "#F6B40F",  # Mercredi - jaune/or
        "#F26C1D",  # Jeudi - orange
        "#E53935",  # Vendredi - rouge
        "#8E24AA",  # Samedi - violet
        "#0097A7",  # Dimanche - turquoise
    ]

    df["JourSemaine"] = df[date_col].dt.dayofweek.apply(lambda i: jours_fr[i])
    ordered_days = pd.CategoricalDtype(jours_fr, ordered=True)
    df["JourSemaine"] = df["JourSemaine"].astype(ordered_days)

    mask = df[ca_col].notnull() & (df[ca_col] > 0)
    box_data = []
    counts = {}

    for i, day in enumerate(jours_fr):
        ca_jour = df.loc[(df["JourSemaine"] == day) & mask, ca_col]
        counts[day] = len(ca_jour)
        if not ca_jour.empty:
            box_data.append(go.Box(
                y=ca_jour,
                name=day,
                boxmean=True,
                marker=dict(color=day_colors[i]),
                line=dict(width=2, color=day_colors[i]),
                boxpoints='outliers',
                hovertemplate=f"<b>{day}</b><br>Recette : %{{y:,.0f}} €<br><span style='color:#888;'>Nb jours : {len(ca_jour)}</span><extra></extra>",
                showlegend=False
            ))
        else:
            box_data.append(go.Box(
                y=[None],
                name=day,
                marker=dict(color="rgba(220,220,220,0.21)"),
                line=dict(width=1.2, color="rgba(220,220,220,0.42)"),
                boxpoints=False,
                hoverinfo='skip',
                showlegend=False
            ))

    fig = go.Figure(box_data)
    fig.update_xaxes(
        tickmode='array',
        tickvals=jours_fr,
        ticktext=[
            f"<span style='color:{day_colors[i]};'><b>{d}</b></span><br><span style='font-size:11px;color:#888;'>{counts[d]} jours</span>"
            for i, d in enumerate(jours_fr)
        ],
        tickfont=dict(size=14, family='Roboto,sans-serif'),
    )

    legend_text = (
        "<span style='font-size:15px;'><b>Légende :</b> "
        "<span style='border-bottom:3px solid #232323;padding-right:5px;'>trait plein = médiane</span> "
        "<span style='border-bottom:2px dashed #232323;padding-right:5px;'>pointillé = moyenne</span> "
        "<span style='color:#bbb'>barre sup/inf = quartiles</span> "
        "<span style='color:#bbb'>• = valeurs extrêmes</span>"
        "</span>"
    )
    fig.update_layout(
        title="<b>Distribution des recettes par jour de la semaine</b>"
              "<br><span style='font-size:14px;color:#888;'>Moyenne, médiane et outliers visibles pour chaque jour</span>",
        xaxis=dict(title="Jour de la semaine"),
        yaxis=dict(
            title="Recettes journalières (€)",
            showgrid=True, gridcolor="rgba(220,220,220,0.44)",
            zeroline=True, zerolinecolor='rgba(220,220,220,0.7)', zerolinewidth=1.1,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        annotations=[
            dict(
                text=legend_text,
                showarrow=False,
                xref="paper", yref="paper",
                x=0.5, y=-0.21, xanchor='center', yanchor='bottom',
                align='center',
                font=dict(size=15, color="#222")
            )
        ],
        template='plotly_white',
        plot_bgcolor="rgba(252,252,255,1)",
        font=dict(family="Roboto, sans-serif", size=16, color="#232323"),
        legend=dict(orientation="h", y=-0.20, x=0.5, xanchor="center"),
        margin=dict(t=80, l=65, r=38, b=140),
        hovermode='closest',
    )

    # Détermination du nom de fichier HTML de sortie
    if filename is None:
        filename = "boxplot_recettes_jour_semaine.html"
    filepath = os.path.join(output_dir, filename)
    
    # Pour le bouton "Enregistrer en PNG" dans Plotly : même base de nom
    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],  # sans extension
            'height': 600,
            'width': 950,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
