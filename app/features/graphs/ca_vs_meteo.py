import plotly.graph_objs as go
import plotly.offline as po
import os
import pandas as pd

def export(df, found_cols, paiements_data, output_dir, filename=None, ville_nom=None, **kwargs):
    """
    Exporte le graphique scatter CA vs météo, nom dynamique !
    Args:
        df: DataFrame préparé
        found_cols: mapping des colonnes
        paiements_data: unused here
        output_dir: dossier cible
        filename: nom du fichier HTML de sortie (ex: "graphique_meteo.html")
        ville_nom: nom de la ville pour l'affichage du titre (optionnel)
        **kwargs: compatibilité future (lat/lon si besoin, etc.)
    """
    date_col = found_cols.get("Date", "Date")
    ca_col = "CA TTC"
    temp_col = "TempMax"
    pluie_col = "Pluie"

    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col])
    df = df.sort_values(date_col)

    # On ne garde que les jours où tout est bien renseigné
    mask = df[ca_col].notnull() & (df[ca_col] > 0) & df[temp_col].notnull() & df[pluie_col].notnull()
    df = df[mask]

    ca = df[ca_col]
    temp = df[temp_col]
    pluie = df[pluie_col].fillna(0)
    dates = df[date_col].dt.strftime('%d/%m/%Y')

    # Titre dynamique
    ville_txt = f" ({ville_nom})" if ville_nom else ""
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=temp,
        y=ca,
        mode='markers',
        marker=dict(
            size=pluie * 2.3 + 8,
            color=pluie,
            colorscale='GnBu',
            showscale=True,
            colorbar=dict(
                title="Précipitations (mm)",
                len=0.6,
                y=0.5,
                thickness=18,
            ),
            line=dict(width=1, color="#333"),
            opacity=0.85
        ),
        text=[f"{d}<br>CA : {c:,.0f} €<br>Temp : {t:.1f}°C<br>Pluie : {p:.1f} mm"
              for d, c, t, p in zip(dates, ca, temp, pluie)],
        hoverinfo='text',
        name='Jour'
    ))

    fig.update_layout(
        title=f"<b>Corrélation CA TTC – Météo{ville_txt}</b><br>"
              "<span style='font-size:14px;color:#888;'>Chaque point : 1 jour.<br>"
              "Axe X = température max, Y = CA TTC, Taille/Couleur = pluie.</span>",
        xaxis=dict(
            title="Température max (°C)",
            showgrid=True,
            gridcolor="rgba(230,230,255,0.37)",
            tickfont=dict(size=13, family='Roboto,sans-serif'),
        ),
        yaxis=dict(
            title="CA TTC (€)",
            showgrid=True,
            gridcolor="rgba(230,230,255,0.37)",
            tickfont=dict(size=13, family='Roboto,sans-serif'),
        ),
        template='plotly_white',
        font=dict(family="Roboto, sans-serif", size=15, color="#232323"),
        plot_bgcolor="rgba(252,252,255,1)",
        margin=dict(t=80, l=70, r=70, b=80),
        hovermode='closest',
    )

    # Utilisation du nom dynamique passé par l'UI
    if filename is None:
        filename = "scatter_ca_vs_meteo.html"
    filepath = os.path.join(output_dir, filename)

    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],
            'height': 650,
            'width': 1100,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
