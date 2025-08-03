import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd

def export(df, found_cols, paiements_data, output_dir, filename=None):
    """
    Exporte le graphique 'Panier moyen journalier' en HTML.
    Le nom du fichier et le bouton PNG sont personnalisés dynamiquement.
    """
    date_col = found_cols.get("Date", "Date")
    panier_col = "Panier Moyen"

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.sort_values(date_col)
    dates = df[date_col]
    panier = df[panier_col]

    # On ne garde que les jours avec valeur réelle
    mask = panier.notnull()
    dates_valid = dates[mask]
    panier_valid = panier[mask]

    # Moyenne mobile 7 jours
    mov7 = panier_valid.rolling(window=7, min_periods=1).mean()

    # Trace principale
    line_trace = go.Scatter(
        x=dates_valid, y=panier_valid,
        mode="lines+markers",
        name="Panier Moyen journalier",
        line=dict(color='rgba(33,150,243,0.75)', width=3),
        marker=dict(size=7, color='rgba(33,150,243,1)', line=dict(width=0.5, color="#fff")),
        hovertemplate="<b>%{x|%d/%m/%Y}</b><br>Panier moyen : %{y:,.2f} €<extra></extra>",
    )

    # Courbe moyenne mobile 7j
    mov_trace = go.Scatter(
        x=dates_valid, y=mov7,
        mode='lines',
        name='Moyenne mobile 7j',
        line=dict(color='rgba(40,112,200,0.33)', width=4, dash='dash'),
        hoverinfo='skip'
    )

    fig = go.Figure([line_trace, mov_trace])

    fig.update_layout(
        title="<b>Panier moyen journalier</b><br>"
              f"<span style='font-size:14px;color:#888;'>Période : {dates_valid.min().strftime('%d/%m/%Y')} → {dates_valid.max().strftime('%d/%m/%Y')}</span>",
        xaxis=dict(
            title="Date",
            tickformat='%d/%m/%Y',
            showgrid=False,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        yaxis=dict(
            title="Montant (€)",
            showgrid=True, gridcolor="rgba(220,220,220,0.35)",
            zeroline=True, zerolinecolor='rgba(220,220,220,0.8)', zerolinewidth=1.3,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        template='plotly_white',
        plot_bgcolor="rgba(252,252,255,1)",
        font=dict(family="Roboto, sans-serif", size=15, color="#232323"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.08, xanchor="center", x=0.5,
            bgcolor='rgba(255,255,255,0.98)', bordercolor='#ddd', borderwidth=1,
            font=dict(size=13),
        ),
        margin=dict(t=85, l=64, r=34, b=80),
        hovermode='x unified',
    )

    # Gestion du nom du fichier dynamique
    if filename is None:
        filename = "panier_moyen_journalier.html"
    filepath = os.path.join(output_dir, filename)

    # Le bouton PNG prend le nom sans extension
    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],  # base sans extension
            'height': 600,
            'width': 1100,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
