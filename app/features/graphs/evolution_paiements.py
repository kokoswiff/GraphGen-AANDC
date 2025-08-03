import plotly.graph_objs as go
import plotly.offline as po
import pandas as pd
import os
from datetime import timedelta

def export(df, found_cols, paiements_data, output_dir, filename=None):
    """
    Exporte le nuage des encaissements par moyen de paiement (fichier dynamique)
    Args:
        df: DataFrame source déjà préparé
        found_cols: mapping des colonnes
        paiements_data: dict label -> valeurs
        output_dir: dossier cible
        filename: nom du fichier HTML de sortie (ex: "nuage_paiements.html")
    """
    date_col = found_cols["Date"]

    color_palette = [
        "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
        "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"
    ]
    color_palette *= (len(paiements_data) // len(color_palette)) + 1

    fig = go.Figure()
    all_visible_dates = []
    for i, col in enumerate(paiements_data.keys()):
        x_raw = df[date_col]
        y_raw = paiements_data[col]
        points = [(x, y) for x, y in zip(x_raw, y_raw) if pd.notnull(y) and y != 0]
        if not points:
            continue
        x, y = zip(*points)
        all_visible_dates.extend(x)
        fig.add_trace(go.Scatter(
            x=x,
            y=y,
            name=col,
            mode='markers',
            marker=dict(
                size=11,
                color=color_palette[i],
                line=dict(width=1, color='#fff'),
                opacity=0.89
            ),
            hovertemplate=f"<b>%{{x|%d/%m/%Y}}</b><br>{col} : %{{y:,.0f}} €<extra></extra>",
        ))

    # Padding autour de la plage de dates
    if all_visible_dates:
        min_point_date = min(all_visible_dates)
        max_point_date = max(all_visible_dates)
        min_pad = min_point_date - timedelta(days=3)
        max_pad = max_point_date + timedelta(days=3)
        x_range = [min_pad, max_pad]
    else:
        x_range = None

    fig.update_layout(
        title="<b>Nuage des encaissements par moyen de paiement (jour par jour)</b>",
        title_font=dict(size=22, family="Roboto,sans-serif"),
        xaxis=dict(
            title="Date",
            tickformat='%d/%m/%Y',
            showgrid=True, gridcolor='rgba(230,230,240,0.5)',
            tickfont=dict(size=15, family='Roboto,sans-serif'),
            dtick="M1",
            range=x_range,
        ),
        yaxis=dict(
            title="Montant (€)",
            showgrid=True, gridcolor="rgba(220,220,220,0.3)",
            zeroline=True, zerolinecolor='rgba(220,220,220,0.9)', zerolinewidth=1.3,
            tickfont=dict(size=15, family='Roboto,sans-serif'),
        ),
        plot_bgcolor="rgba(252,252,255,1)",
        paper_bgcolor="rgba(252,252,255,1)",
        font=dict(family="Roboto,sans-serif", size=16, color="#232323"),
        legend=dict(
            orientation="v", yanchor="top", y=0.99, xanchor="left", x=1.01,
            bgcolor='rgba(255,255,255,0.97)', bordercolor='#ddd', borderwidth=1,
            font=dict(size=16)
        ),
        margin=dict(t=80, l=65, r=180, b=65),
        hovermode='closest',
    )

    # Nom dynamique pour l’export HTML + PNG
    if filename is None:
        filename = "nuage_paiements_annee_modern.html"
    filepath = os.path.join(output_dir, filename)

    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],  # base du nom
            'height': 600,
            'width': 1200,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
