import pandas as pd
import plotly.graph_objs as go
import plotly.offline as po
import calendar
import numpy as np
import os

def export(df, found_cols, paiements_data, output_dir, filename=None):
    date_col = found_cols["Date"]
    ca_col = "CA TTC"
    mois_fr = [
        "Janv.", "Févr.", "Mars", "Avril", "Mai", "Juin",
        "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."
    ]
    jours_fr = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col])
    df = df[df[ca_col].notnull() & (df[ca_col] > 0)]

    # Grouper CA par date
    s = df.groupby(date_col)[ca_col].sum()

    # Trouver tous les mois-année présents dans tes données
    months = sorted(list(set([(d.year, d.month) for d in s.index])))
    data = []
    buttons = []
    zmin, zmax = 0, np.nanmax(s.values) if len(s) > 0 else 0

    for i, (year, month) in enumerate(months):
        # Création du calendrier du mois réel
        first_day = pd.Timestamp(year=year, month=month, day=1)
        ndays = calendar.monthrange(year, month)[1]
        last_day = first_day + pd.Timedelta(days=ndays - 1)
        month_dates = pd.date_range(first_day, last_day)

        # Calcul du premier jour de la grille (lundi de la première semaine)
        grid_start = first_day - pd.Timedelta(days=(first_day.weekday()))
        # Calcul du dernier jour à afficher (dimanche de la dernière semaine)
        grid_end = last_day + pd.Timedelta(days=(6 - last_day.weekday()))
        all_days = pd.date_range(grid_start, grid_end)

        # Grille 6 semaines (6 lignes, 7 colonnes), toujours
        grid = np.full((6, 7), np.nan)
        hover = np.full((6, 7), "", dtype=object)

        for idx, d in enumerate(all_days):
            week = idx // 7
            dow = idx % 7
            if d.month == month and d.year == year:
                val = s.get(d, np.nan)
                grid[week, dow] = val
                if not np.isnan(val):
                    hover[week, dow] = (
                        f"<b>{d.day:02d}/{d.month:02d}/{d.year}</b><br>"
                        f"CA TTC : {val:,.0f} €"
                    )
                else:
                    hover[week, dow] = f"<b>{d.day:02d}/{d.month:02d}/{d.year}</b><br><span style='color:#aaa;'>Aucune donnée</span>"
            else:
                hover[week, dow] = ""

        # Pour la sélection, on n'affiche qu'un mois à la fois
        visible = [False] * len(months)
        visible[i] = True

        # Nom affiché pour le bouton
        mois_nom = f"{mois_fr[month-1]} {year}"

        data.append(go.Heatmap(
            z=grid,
            x=jours_fr,
            y=[f"Semaine {j+1}" for j in range(6)],
            text=hover,
            hoverinfo="text",
            colorscale="YlGnBu",
            zmin=zmin,
            zmax=zmax,
            showscale=True,
            colorbar=dict(
                title="CA TTC (€)",
                tickfont=dict(size=13),
                thickness=15,
                len=0.82,
                y=0.49,
                x=1.02,
            ),
            visible=(i==0)
        ))
        buttons.append(dict(
            label=mois_nom,
            method="update",
            args=[{"visible": visible},
                  {"title": f"<b>CA TTC par jour – {mois_nom}</b>"}]
        ))

    fig = go.Figure(data)
    titre_defaut = f"<b>CA TTC par jour – {buttons[0]['label']}</b>" if buttons else "<b>CA TTC par jour</b>"
    fig.update_layout(
        title=titre_defaut,
        xaxis=dict(
            title="Jour de la semaine",
            tickmode='array', tickvals=jours_fr, ticktext=jours_fr,
            tickfont=dict(size=14, family='Roboto,sans-serif'),
            side='top'
        ),
        yaxis=dict(
            title="",
            autorange="reversed",
            tickmode='array',
            tickvals=[f"Semaine {j+1}" for j in range(6)],
            ticktext=[f"S{j+1}" for j in range(6)],
            tickfont=dict(size=13, family='Roboto,sans-serif'),
        ),
        updatemenus=[dict(
            buttons=buttons,
            direction="down" if len(months) > 8 else "right",
            showactive=True,
            x=0.5, xanchor="center",
            y=1.13, yanchor="top",
            type="buttons",
            bgcolor="#f4f4f7",
            bordercolor="#bbb",
            borderwidth=1,
            font=dict(size=15, color="#333")
        )],
        annotations=[
            dict(
                text="<b>Lecture :</b> Un carré = un jour (calendrier aligné lundi, sur la plage réelle de tes données).<br>"
                     "<span style='color:#888;'>Choisis le mois en haut.</span>",
                showarrow=False,
                xref="paper", yref="paper",
                x=0.5, y=-0.18, xanchor='center', yanchor='top',
                font=dict(size=13, color="#444"),
                align="center"
            )
        ],
        plot_bgcolor="rgba(252,252,255,1)",
        font=dict(family="Roboto, sans-serif", size=15, color="#232323"),
        margin=dict(t=95, l=85, r=70, b=120),
        hovermode='closest',
    )

    # -- Paramètres dynamiques pour le nom de fichier HTML et le PNG --
    if filename is None:
        filename = "calendar_heatmap.html"
    filepath = os.path.join(output_dir, filename)
    config = {
        'displaylogo': False,
        'displayModeBar': True,
        'responsive': True,
        'modeBarButtonsToRemove': ['sendDataToCloud', 'zoomIn2d', 'zoomOut2d'],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': os.path.splitext(filename)[0],  # nom sans extension
            'height': 540,
            'width': 950,
            'scale': 2
        }
    }

    po.plot(fig, filename=filepath, auto_open=False, config=config)
