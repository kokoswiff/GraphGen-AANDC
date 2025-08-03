import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd

def export(df, found_cols, paiements_data, output_dir, filename=None):
    ca_col = "CA TTC"
    couvert_col = found_cols.get("Couverts", "Couverts")
    date_col = found_cols.get("Date", "Date")
    mois_col = found_cols.get("Mois", "Mois")

    mois_fr = ["Janv.", "Févr.", "Mars", "Avril", "Mai", "Juin",
               "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."]

    # Nettoyage et calculs
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df[df[ca_col].notnull() & (df[ca_col] > 0) & df[couvert_col].notnull() & (df[couvert_col] > 0)].copy()
    df["Ticket Moyen"] = df[ca_col] / df[couvert_col]
    df["Mois"] = df[date_col].dt.month
    df["LabelMois"] = df["Mois"].apply(lambda m: mois_fr[m-1] if pd.notnull(m) and m >= 1 else "")

    couleurs = [
        "#264E86", "#4386D6", "#76B041", "#E8C547", "#FFA500", "#E15D44",
        "#F26C1D", "#E53935", "#9C27B0", "#4DD0E1", "#009688", "#A1887F"
    ]

    traces = []
    for m in sorted(df["Mois"].dropna().unique()):
        dfx = df[df["Mois"] == m]
        if dfx.empty:
            continue
        traces.append(go.Scatter(
            x=dfx[couvert_col],
            y=dfx["Ticket Moyen"],
            mode="markers",
            name=mois_fr[int(m)-1],
            marker=dict(
                size=11,
                color=couleurs[int(m)-1],
                line=dict(width=0.8, color="#fff"),
                opacity=0.85,
                symbol="circle"
            ),
            hovertemplate="<b>%{text}</b><br>Ticket moyen : %{y:.2f} €<br>Couverts : %{x:,.0f}<extra></extra>",
            text=dfx[date_col].dt.strftime('%d/%m/%Y')
        ))

    fig = go.Figure(traces)
    fig.update_layout(
        title="<b>Relation entre fréquentation et ticket moyen</b><br>"
              "<span style='font-size:15px;color:#888;'>Chaque point = 1 jour. Couleur : mois.</span>",
        xaxis=dict(
            title="Nombre de couverts (par jour)",
            showgrid=True, gridcolor="rgba(200,200,220,0.45)",
            zeroline=True, zerolinecolor="rgba(180,180,180,0.7)", zerolinewidth=1,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        yaxis=dict(
            title="Ticket moyen (€)",
            showgrid=True, gridcolor="rgba(220,220,220,0.47)",
            zeroline=True, zerolinecolor='rgba(180,180,180,0.7)', zerolinewidth=1,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.04, xanchor="center", x=0.5,
            bgcolor='rgba(252,252,255,0.95)', bordercolor='#bbb', borderwidth=1,
            font=dict(size=13),
        ),
        font=dict(family="Roboto, sans-serif", size=15, color="#232323"),
        plot_bgcolor="rgba(252,252,255,1)",
        margin=dict(t=90, l=65, r=28, b=80),
        hovermode='closest',
        annotations=[
            dict(
                text="<b>Lecture :</b> Si les points descendent quand on va à droite,<br>plus de couverts = ticket moyen plus bas.",
                showarrow=False,
                xref="paper", yref="paper",
                x=0.5, y=-0.20, xanchor='center', yanchor='top',
                font=dict(size=13, color="#444"),
                align="center"
            )
        ]
    )

    # --- Nom du fichier de sortie HTML
    if filename is None:
        filename = "scatter_ticket_vs_couverts.html"
    filepath = os.path.join(output_dir, filename)

    # Config Plotly avec le bon nom pour l'export PNG
    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],
            'height': 540,
            'width': 1060,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
