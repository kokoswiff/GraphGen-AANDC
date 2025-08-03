import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd
import numpy as np

def export(df, found_cols, paiements_data, output_dir, filename=None):
    date_col = found_cols.get("Date", "Date")
    ca_col = "CA TTC"
    ca_n1_col = found_cols.get("CA Y-1", "CA N-1")

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df['Année'] = df[date_col].dt.year
    df['Mois'] = df[date_col].dt.month

    mois_fr = [
        "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
        "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"
    ]

    df['Mois-Annee'] = pd.to_datetime(df['Année'].astype(str) + '-' + df['Mois'].astype(str).str.zfill(2) + '-01')
    min_date = df['Mois-Annee'].min()
    max_date = df['Mois-Annee'].max()
    mois_pleine_plage = pd.date_range(min_date, max_date, freq='MS')

    idx = pd.DataFrame({'Mois-Annee': mois_pleine_plage})
    idx['Mois'] = idx['Mois-Annee'].dt.month
    idx['Année'] = idx['Mois-Annee'].dt.year

    ca_n = df.groupby(['Année', 'Mois'])[ca_col].sum()
    ca_n1 = df.groupby(['Année', 'Mois'])[ca_n1_col].sum()
    idx['CA N'] = [ca_n.get((annee, mois), 0) for annee, mois in zip(idx['Année'], idx['Mois'])]
    idx['CA N-1'] = [ca_n1.get((annee, mois), 0) for annee, mois in zip(idx['Année'], idx['Mois'])]

    idx['Label'] = [f"{mois_fr[m-1]} {a}" for m, a in zip(idx['Mois'], idx['Année'])]

    # Remplace les 0 par None pour éviter le hover sur les mois vides
    y_n = [v if v > 0 else None for v in idx['CA N']]
    y_n1 = [v if v > 0 else None for v in idx['CA N-1']]

    # Moyenne mobile plus visible
    mov_trace = None
    if len(idx['CA N']) >= 3:
        mov_avg = pd.Series(idx['CA N']).rolling(window=3, min_periods=1).mean()
        mov_trace = go.Scatter(
            x=idx['Label'], y=mov_avg,
            mode='lines',
            line=dict(color='rgba(33,150,243,0.40)', width=3, dash='dash'),
            name='Moyenne mobile 3 mois',
            hoverinfo='skip',
            showlegend=True
        )

    bar_n1 = go.Bar(
        x=idx['Label'], y=y_n1, name="CA TTC N-1",
        marker=dict(color='rgba(110,110,110,0.30)', line=dict(width=0)),
        hovertemplate="<b>%{x}</b><br>CA N-1 : %{y:,.0f} €<extra></extra>",
        offsetgroup=0,
    )
    bar_n = go.Bar(
        x=idx['Label'], y=y_n, name="CA TTC N",
        marker=dict(color='rgba(40,112,200,0.85)', line=dict(width=0)),
        hovertemplate="<b>%{x}</b><br>CA N : %{y:,.0f} €<extra></extra>",
        offsetgroup=1,
    )

    data = [bar_n1, bar_n]
    if mov_trace is not None:
        data.append(mov_trace)
    fig = go.Figure(data)

    # Variation (annotations)
    variations = []
    for n, n1 in zip(idx['CA N'], idx['CA N-1']):
        if n > 0 and n1 > 0:
            var = (n - n1) / n1 * 100
        else:
            var = None
        variations.append(var)

    for label, n, n1, var in zip(idx['Label'], y_n, y_n1, variations):
        if var is not None:
            couleur = "#2870C8" if var >= 0 else "#E53935"
            bg = "rgba(40,112,200,0.09)" if var >= 0 else "rgba(229,57,53,0.13)"
            signe = "+" if var >= 0 else ""
            texte = f"{signe}{var:.1f}%"
            fig.add_annotation(
                x=label,
                y=max(n, n1) + max([v for v in idx['CA N']+idx['CA N-1'] if v is not None], default=0) * 0.04,
                text=texte,
                showarrow=False,
                font=dict(size=13, color=couleur, family="Roboto,sans-serif"),
                bgcolor=bg,
                bordercolor=couleur,
                borderwidth=1,
                opacity=0.97,
            )

    fig.update_layout(
        title="<b>CA TTC par mois : Comparatif N / N-1</b><br>"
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

    # Gestion du nom de fichier dynamique
    if filename is None:
        filename = "ca_par_mois_modern.html"
    filepath = os.path.join(output_dir, filename)

    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],
            'height': 600,
            'width': 1100,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
