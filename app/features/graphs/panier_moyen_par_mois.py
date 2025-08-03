import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd
import numpy as np

def export(df, found_cols, paiements_data, output_dir, filename=None):
    date_col = found_cols.get("Date", "Date")
    panier_col = "Panier Moyen"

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
    idx['Label'] = [f"{mois_fr[m-1]} {a}" for m, a in zip(idx['Mois'], idx['Année'])]

    panier_moyen = df.groupby(['Année', 'Mois'])[panier_col].mean()
    idx['Panier Moyen'] = [panier_moyen.get((annee, mois), None) for annee, mois in zip(idx['Année'], idx['Mois'])]

    s_panier = pd.Series(idx['Panier Moyen'], dtype="float")
    mov_avg = s_panier.rolling(window=3, min_periods=1).mean()

    y_vals = [v if pd.notnull(v) else None for v in idx['Panier Moyen']]
    bar_trace = go.Bar(
        x=idx['Label'], y=y_vals,
        name='Panier Moyen',
        marker=dict(color="rgba(33,150,243,0.78)", line=dict(width=0)),
        hovertemplate="<b>%{x}</b><br>Panier moyen : %{y:,.0f} €<extra></extra>",
    )

    mov_trace = go.Scatter(
        x=idx['Label'], y=mov_avg,
        mode='lines',
        line=dict(color='rgba(40,112,200,0.33)', width=4, dash='dash'),
        name='Moyenne mobile 3 mois',
        hoverinfo='skip',
        showlegend=True
    )

    fig = go.Figure([bar_trace, mov_trace])

    for i in range(1, len(idx)):
        val_prec = idx['Panier Moyen'].iloc[i-1]
        val_now = idx['Panier Moyen'].iloc[i]
        x = idx['Label'].iloc[i]
        if pd.notnull(val_prec) and pd.notnull(val_now) and val_prec != 0:
            var = (val_now - val_prec) / val_prec * 100
            couleur = "#2196F3" if var >= 0 else "#E53935"
            signe = "+" if var >= 0 else ""
            bg = "rgba(33,150,243,0.11)" if var >= 0 else "rgba(229,57,53,0.14)"
            y_pos = max(val_now, val_prec) + max([v for v in y_vals if v is not None], default=0)*0.05
            texte = f"{signe}{var:.1f}%"
            fig.add_annotation(
                x=x,
                y=y_pos,
                text=texte,
                showarrow=False,
                font=dict(size=13, color=couleur, family="Roboto,sans-serif"),
                bgcolor=bg,
                bordercolor=couleur,
                borderwidth=1,
                opacity=0.97,
            )

    fig.update_layout(
        title="<b>Panier moyen par mois</b><br>"
              f"<span style='font-size:15px;color:#888;'>Période : {idx['Label'].iloc[0]} → {idx['Label'].iloc[-1]}</span>",
        xaxis=dict(
            title="Mois",
            tickmode='array', tickvals=idx['Label'], ticktext=idx['Label'],
            showgrid=False,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        yaxis=dict(
            title="Montant (€)",
            showgrid=True, gridcolor="rgba(220,220,220,0.44)",
            zeroline=True, zerolinecolor='rgba(220,220,220,0.8)', zerolinewidth=1.3,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
        ),
        barmode='group',
        template='plotly_white',
        plot_bgcolor="rgba(252,252,255,1)",
        font=dict(family="Roboto, sans-serif", size=16, color="#232323"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.07, xanchor="center", x=0.5,
            bgcolor='rgba(255,255,255,0.97)', bordercolor='#ddd', borderwidth=1,
            font=dict(size=14),
        ),
        margin=dict(t=90, l=65, r=38, b=85),
        hovermode='x',
    )

    # --- Nom du fichier dynamique ---
    if filename is None:
        filename = "panier_moyen_par_mois_modern.html"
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
