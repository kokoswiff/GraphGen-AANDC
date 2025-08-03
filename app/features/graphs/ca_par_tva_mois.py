import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd

def export(df, found_cols, paiements_data, output_dir, filename=None):
    # Extraire année/mois si pas déjà fait
    if "Date" in found_cols:
        df['Date'] = pd.to_datetime(df[found_cols["Date"]], errors='coerce')
        df['Année'] = df['Date'].dt.year
        df['Mois'] = df['Date'].dt.month
    elif 'Année' not in df or 'Mois' not in df:
        raise Exception("Impossible de trouver les colonnes Année/Mois.")

    mois_fr = [
        "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
        "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"
    ]

    # Plage glissante complète
    df['Mois-Annee'] = pd.to_datetime(df['Année'].astype(str) + '-' + df['Mois'].astype(str).str.zfill(2) + '-01')
    min_date = df['Mois-Annee'].min()
    max_date = df['Mois-Annee'].max()
    plage = pd.date_range(min_date, max_date, freq='MS')
    idx = pd.DataFrame({'Mois-Annee': plage})
    idx['Mois'] = idx['Mois-Annee'].dt.month
    idx['Année'] = idx['Mois-Annee'].dt.year
    idx['Label'] = [f"{mois_fr[m-1]} {a}" for m, a in zip(idx['Mois'], idx['Année'])]

    # Agrège CA par taux sur la plage complète
    ca_tva_mois = df.groupby(['Année', 'Mois'])[['CA 5,5%', 'CA 10%', 'CA 20%']].sum()
    taux_list = ['CA 5,5%', 'CA 10%', 'CA 20%']
    tva_colors = {
        'CA 5,5%':  'rgba(33, 150, 243, 0.82)',    # bleu
        'CA 10%':   'rgba(250, 190, 45, 0.82)',    # jaune or
        'CA 20%':   'rgba(219, 68, 55, 0.78)',     # rouge léger
    }

    traces = []
    for taux in taux_list:
        values = [ca_tva_mois[taux].get((annee, mois), 0) for annee, mois in zip(idx['Année'], idx['Mois'])]
        y_bar = [v if v > 0 else None for v in values]
        traces.append(go.Bar(
            x=idx['Label'], y=y_bar, name=taux,
            marker=dict(color=tva_colors[taux]),
            hovertemplate=f"<b>%{{x}}</b><br>{taux} : %{{y:,.0f}} €<extra></extra>",
            offsetgroup=taux
        ))

    fig = go.Figure(traces)

    fig.update_layout(
        title="<b>CA par taux de TVA (par mois)</b><br>"
              f"<span style='font-size:14px;color:#888;'>Période : {idx['Label'].iloc[0]} → {idx['Label'].iloc[-1]}</span>",
        xaxis=dict(
            title="Mois",
            tickmode='array', tickvals=idx['Label'], ticktext=idx['Label'],
            showgrid=False,
            tickfont=dict(size=13, family='Roboto,sans-serif'),
        ),
        yaxis=dict(
            title="Montant (€)",
            showgrid=True, gridcolor="rgba(220,220,220,0.4)",
            zeroline=True, zerolinecolor='rgba(220,220,220,0.8)', zerolinewidth=1.5,
            tickfont=dict(size=13, family='Roboto,sans-serif'),
        ),
        barmode='group',
        template='plotly_white',
        plot_bgcolor="rgba(252,252,255,1)",
        font=dict(family="Roboto, sans-serif", size=15, color="#232323"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.07, xanchor="center", x=0.5,
            bgcolor='rgba(255,255,255,0.97)', bordercolor='#ddd', borderwidth=1,
            font=dict(size=13),
        ),
        margin=dict(t=90, l=64, r=34, b=80),
        hovermode='closest',
    )

    # Nom du fichier HTML de sortie dynamique
    if filename is None:
        filename = "ca_par_tva_mois_modern.html"
    filepath = os.path.join(output_dir, filename)

    # Nom du PNG dynamique aussi
    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],  # sans extension
            'height': 600,
            'width': 1100,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
