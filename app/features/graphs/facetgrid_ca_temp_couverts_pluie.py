import plotly.graph_objs as go
import plotly.offline as po
import pandas as pd
import numpy as np
import os

def export(df, found_cols, paiements_data, output_dir, filename=None, ville_nom=None, **kwargs):
    date_col = found_cols.get("Date", "Date")
    ca_col = "CA TTC"
    couvert_col = found_cols.get("Couverts", "Couverts")
    temp_col = "TempMax"
    pluie_col = "Pluie"
    ticket_col = "Panier Moyen"

    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col])
    df = df.sort_values(date_col)

    mask = (
        df[ca_col].notnull() & (df[ca_col] > 0) &
        df[couvert_col].notnull() & (df[couvert_col] > 0) &
        df[ticket_col].notnull() & (df[ticket_col] > 0)
    )
    df = df[mask]

    df[pluie_col] = df[pluie_col].fillna(0)
    df[temp_col] = df[temp_col].fillna(df[temp_col].median())

    bins = [0, 2, 10, np.inf]
    labels = ["Jours secs (<2 mm)", "Pluie modérée (2–10 mm)", "Très pluvieux (>10 mm)"]
    df["BinPluie"] = pd.cut(df[pluie_col], bins=bins, labels=labels, include_lowest=True)
    jours_par_bin = df["BinPluie"].value_counts().reindex(labels, fill_value=0)

    colorscale = 'Viridis'
    divs = []

    ca_max = df[ca_col].max() if not df[ca_col].empty else 1000
    try:
        ca_max_plot = float(ca_max) if ca_max and not pd.isnull(ca_max) else 1000.0
    except Exception:
        ca_max_plot = 1000.0

    for i, label in enumerate(labels):
        sub = df[df["BinPluie"] == label]
        nb_jours = len(sub)
        if nb_jours == 0:
            html = f"<div style='margin-bottom:60px'><h2>{label} (0 jour)</h2><p style='color:#888'>Aucune donnée pour ce cas.</p></div>"
            divs.append(html)
            continue

        titre_graph = f"{label} &nbsp; <span style='color:#888;font-size:15px;'>({nb_jours} jour{'s' if nb_jours>1 else ''})</span>"
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=sub[temp_col],
            y=sub[ca_col],
            mode='markers',
            marker=dict(
                size=sub[couvert_col] * 0.25 + 10,
                color=sub[ticket_col],
                colorscale=colorscale,
                colorbar=dict(
                    title="Ticket moyen (€)",
                    thickness=17,
                    len=0.7,
                    y=0.53,
                ),
                opacity=0.88,
                line=dict(width=1, color="#444"),
                showscale=True
            ),
            text=[f"<b>{d:%d/%m/%Y}</b><br>CA : {c:,.0f} €<br>Ticket : {t:.2f} €<br>Couverts : {n:.0f}<br>Temp : {tp:.1f}°C<br>Pluie : {pl:.1f} mm"
                  for d, c, t, n, tp, pl in zip(
                      sub[date_col], sub[ca_col], sub[ticket_col],
                      sub[couvert_col], sub[temp_col], sub[pluie_col]
                  )],
            hoverinfo='text',
            showlegend=False
        ))

        fig.update_layout(
            title=f"<b>{titre_graph}</b>",
            xaxis=dict(
                title="Température max (°C)",
                showgrid=True, gridcolor="rgba(220,220,250,0.13)",
                zeroline=False,
                tickfont=dict(size=15)
            ),
            yaxis=dict(
                title="CA TTC (€)",
                showgrid=True, gridcolor="rgba(220,220,250,0.18)",
                zeroline=False,
                tickfont=dict(size=15),
                range=[0, ca_max_plot * 1.15]
            ),
            template='plotly_white',
            font=dict(family="Roboto, sans-serif", size=17, color="#232323"),
            plot_bgcolor="rgba(252,252,255,1)",
            margin=dict(t=80, l=80, r=90, b=85),
            hovermode='closest',
            height=420,
            width=820,
        )

        html_div = po.plot(
            fig, include_plotlyjs=False, output_type='div', config={
                'displaylogo': False,
                'displayModeBar': True,
                'responsive': True,
                'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
            }
        )
        divs.append(f"<div style='margin-bottom:70px'>{html_div}</div>")

    if filename is None:
        filename = "facetgrid_ca_temp_couverts_pluie_tout.html"
    filepath = os.path.join(output_dir, filename)

    # Ajout du nom de ville au titre principal si fourni
    ville_txt = f" – {ville_nom}" if ville_nom else ""
    full_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>FacetGrid météo CA TTC</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body {{ font-family: "Roboto", Arial, sans-serif; background: #fcfcff; color: #222; }}
        .title-main {{ text-align: center; margin-top: 35px; font-size: 2.1rem; font-weight: bold; }}
        .subtitle {{ text-align: center; color: #555; font-size: 1.15rem; margin-bottom: 18px; }}
        .panel-desc {{ text-align:center; color:#999; margin-bottom:26px; font-size: 1.04rem; }}
        .panel-block {{ background: #fff; border-radius: 12px; box-shadow: 0 2px 8px #0001; margin: 30px auto; padding: 12px 7px; max-width: 900px; }}
        .note-bottom {{ color:#666; text-align: center; font-size: 1.08rem; margin: 32px auto 12px auto; }}
    </style>
</head>
<body>
    <div class="title-main">Température / CA TTC / Affluence / Ticket selon le niveau de pluie{ville_txt}</div>
    <div class="subtitle">Taille = couverts &nbsp; | &nbsp; Couleur = ticket moyen &nbsp; | &nbsp; Un panneau = un niveau de pluie</div>
    <div class="panel-desc">
        <b>Lecture :</b> Survole chaque point pour le détail journalier.<br>
        <span style="color:#888">Nombre de jours par catégorie —&nbsp;
            Sec : <b>{jours_par_bin.iloc[0]}</b> &nbsp;&nbsp;
            Modéré : <b>{jours_par_bin.iloc[1]}</b> &nbsp;&nbsp;
            Très pluvieux : <b>{jours_par_bin.iloc[2]}</b>
        </span>
    </div>
    {''.join([f'<div class="panel-block">{d}</div>' for d in divs])}
    <div class="note-bottom">
        <b>Lecture :</b> Chaque graphique = un niveau de pluie ; axes indépendants ; taille = affluence.<br>
        <span style="color:#aaa;">Fait avec Python + Plotly — {pd.Timestamp.now().strftime('%d/%m/%Y %H:%M')}</span>
    </div>
</body>
</html>
    """

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(full_html)
