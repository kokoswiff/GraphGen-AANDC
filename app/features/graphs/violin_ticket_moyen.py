import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd
import numpy as np

def hex_to_rgba(hex_color, alpha=0.17):
    """Transforme #RRGGBB → rgba(R,G,B,alpha)"""
    hex_color = hex_color.lstrip('#')
    r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    return f'rgba({r},{g},{b},{alpha})'

def export(df, found_cols, paiements_data, output_dir, filename=None):
    """
    Génère le graphique Violin plot du ticket moyen par mois, avec nom de fichier dynamique.
    """
    ca_col = "CA TTC"
    couvert_col = found_cols.get("Couverts", "Couverts")
    ticket_col = "Ticket Moyen"
    date_col = found_cols.get("Date", "Date")

    mois_fr = ["Janv.", "Févr.", "Mars", "Avril", "Mai", "Juin",
               "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."]

    # Palette de couleurs (plus différenciée)
    mois_colors = [
        "#4F81BD", "#C0504D", "#9BBB59", "#8064A2", "#4BACC6", "#F79646",
        "#2E75B6", "#9E480E", "#7F7F7F", "#DDDDDD", "#7030A0", "#FABF8F"
    ]

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df["Mois"] = df[date_col].dt.month

    df = df[df[ca_col].notnull() & (df[ca_col] > 0) & df[couvert_col].notnull() & (df[couvert_col] > 0)].copy()
    df[ticket_col] = df[ca_col] / df[couvert_col]
    df = df[(df[ticket_col] > 0) & (df[ticket_col] < 200)]

    fig = go.Figure()

    for i, m in enumerate(sorted(df["Mois"].dropna().unique())):
        mois_mask = df["Mois"] == m
        if mois_mask.sum() == 0:
            continue
        fig.add_trace(go.Violin(
            y=df.loc[mois_mask, ticket_col],
            name=mois_fr[int(m)-1],
            box_visible=True,
            meanline_visible=True,
            line_color=mois_colors[i % len(mois_colors)],
            fillcolor=hex_to_rgba(mois_colors[i % len(mois_colors)], 0.17),
            opacity=0.88,
            width=0.70,
            points=False,  # on enlève les outliers pour alléger le rendu !
            spanmode="hard",
            showlegend=False,
            hovertemplate="<b>Ticket moyen : %{y:.2f} €</b><extra></extra>",
            marker=dict(opacity=0.89)
        ))

    fig.update_layout(
        title="<b>Distribution du ticket moyen par mois</b>",
        xaxis=dict(
            title="Mois",
            tickmode='array',
            tickvals=mois_fr,
            ticktext=mois_fr,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        yaxis=dict(
            title="Ticket moyen (€)",
            showgrid=True, gridcolor="rgba(220,220,220,0.45)",
            zeroline=True, zerolinecolor='rgba(220,220,220,0.8)', zerolinewidth=1.1,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        template='plotly_white',
        plot_bgcolor="rgba(252,252,255,1)",
        font=dict(family="Roboto, sans-serif", size=15, color="#232323"),
        margin=dict(t=75, l=62, r=40, b=95),
        hovermode='y',
        annotations=[
            dict(
                text="<b>Lecture :</b> Largeur = dispersion.<br>Trait plein = médiane, pointillé = moyenne.",
                showarrow=False,
                xref="paper", yref="paper",
                x=0.5, y=-0.19, xanchor='center', yanchor='top',
                font=dict(size=13, color="#444"),
                align="center"
            )
        ]
    )

    # Utilisation du nom dynamique
    if filename is None:
        filename = "violin_ticket_moyen.html"
    filepath = os.path.join(output_dir, filename)

    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],  # base du nom choisi, sans extension
            'height': 540,
            'width': 1050,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
