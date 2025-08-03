import plotly.graph_objs as go
import plotly.offline as po
import os

def export(df, found_cols, paiements_data, output_dir, filename=None):
    date_col = found_cols["Date"]
    ca_n1_col = found_cols.get("CA Y-1")

    # Sélection plage pertinente
    mask_n = df['CA TTC'] > 0
    if mask_n.sum() == 0:
        print("Aucun CA trouvé")
        return
    first_idx, last_idx = mask_n.idxmax(), mask_n[::-1].idxmax()
    idx_range = df.index[first_idx:last_idx+1]
    df_sub = df.loc[idx_range].copy()

    # Remplit les CA N-1 manquants par zéro et calcul cumulé
    df_sub[ca_n1_col] = df_sub[ca_n1_col].fillna(0)
    df_sub["CA N-1 cumulé"] = df_sub[ca_n1_col].cumsum()

    # Calcul variation
    last_n = df_sub['CA Cumulé'].iloc[-1]
    last_n1 = df_sub["CA N-1 cumulé"].iloc[-1]
    var_pct = (last_n - last_n1) / last_n1 * 100 if last_n1 else 0

    # Création figure
    fig = go.Figure()

    # CA journalier N (rouge pastel)
    fig.add_trace(go.Bar(
        x=df_sub[date_col], y=df_sub['CA TTC'],
        name='CA journalier N',
        marker=dict(color='rgba(255,99,132,0.4)'),
        hovertemplate='CA N: %{y:.0f} €<extra></extra>',
    ))

    # CA journalier N-1 (gris clair)
    fig.add_trace(go.Bar(
        x=df_sub[date_col], y=df_sub[ca_n1_col],
        name='CA journalier N-1',
        marker=dict(color='rgba(150,150,150,0.3)'),
        hovertemplate='CA N-1: %{y:.0f} €<extra></extra>',
    ))

    # CA cumulé N (bleu vif)
    fig.add_trace(go.Scatter(
        x=df_sub[date_col], y=df_sub['CA Cumulé'],
        mode='lines+markers',
        name='CA cumulé N',
        line=dict(color='rgba(33,150,243,0.9)', width=2.5),
        marker=dict(size=6, color='rgba(33,150,243,1)'),
        hovertemplate='Cumulé N: %{y:.0f} €<extra></extra>',
    ))

    # CA cumulé N-1 (gris discret, pointillé)
    fig.add_trace(go.Scatter(
        x=df_sub[date_col], y=df_sub["CA N-1 cumulé"],
        mode='lines+markers',
        name='CA cumulé N-1',
        line=dict(color='rgba(120,120,120,0.8)', dash='dot', width=2),
        marker=dict(size=4, color='rgba(120,120,120,1)'),
        hovertemplate='Cumulé N-1: %{y:.0f} €<extra></extra>',
    ))

    # Annotation variation N/N-1
    fig.add_annotation(
        x=df_sub[date_col].iloc[-1], y=df_sub['CA Cumulé'].iloc[-1],
        text=f"<b>Var N/N-1:<br>{var_pct:+.1f}%</b>",
        showarrow=True, arrowhead=1, ax=-40, ay=-50,
        bgcolor="rgba(33,150,243,0.15)", bordercolor="#2196F3",
        font=dict(size=12, color="#2196F3")
    )

    # Layout moderne
    fig.update_layout(
        title="<b>CA Journalier & Cumulé vs N-1</b><br><span style='font-size:14px;color:gray;'>Période comparable</span>",
        template='plotly_white',
        plot_bgcolor="rgba(250,250,250,1)",
        font=dict(family="Roboto, sans-serif", size=13, color="#212121"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.03, xanchor="center", x=0.5,
            bgcolor='rgba(255,255,255,0.9)', bordercolor='#ddd', borderwidth=1
        ),
        xaxis=dict(
            title="Date",
            tickformat='%d/%m/%Y',
            showgrid=True, gridcolor='rgba(224,224,224,0.5)',
        ),
        yaxis=dict(
            title="Montant (€)",
            showgrid=True, gridcolor="rgba(224,224,224,0.5)",
        ),
        hovermode='x unified',
        margin=dict(t=80, l=60, r=40, b=60),
    )

    fig.update_xaxes(rangeslider_visible=True)

    # Détermination du nom de fichier HTML de sortie (dynamique, sinon défaut)
    if filename is None:
        filename = "ca_journalier_cumule_vs_n1.html"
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
            'width': 950,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
