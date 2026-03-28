# controllers/main_controller.py

import csv
import io
import pandas as pd # Nécessaire pour l'export Excel
from flask import Blueprint, render_template, request, Response, send_file
from models import data_utils as du

main = Blueprint('main', __name__)

# --- FONCTION UTILITAIRE POUR RÉCUPÉRER LES DONNÉES DES TABLEAUX ---
def get_data_by_query(query_type):
    """
    Cette fonction permet de ne pas répéter le code de récupération 
    des données pour l'affichage, le CSV et l'Excel.
    """
    if query_type == 'world': 
        data = du.get_world_population_by_year()
        headers = ["Année", "Hommes", "Femmes", "Total"]
    elif query_type == 'region': 
        data = du.get_population_by_region()
        headers = ["Région", "Année", "Population"]
    elif query_type == 'top10': 
        data = du.get_top_10_countries()
        headers = ["Année", "Pays", "Sous-région", "Région", "Continent", "Population"]
    elif query_type == 'europe':
        data = du.get_europe_population_by_year()
        headers = ["Année", "Pays", "Population", "Densité (hab/km²)"]
    elif query_type == 'about':
        data = du.get_about_data()
        headers = ["Information", "Détail"]
    else:
        data = []
        headers = []
    
    return data, headers

# --- ROUTE PRINCIPALE (AFFICHAGE) ---
@main.route('/')
def index():
    query_type = request.args.get('query', 'world')
    view_type = request.args.get('view', 'table')

    # On utilise la fonction utilitaire pour récupérer les données
    data, headers = get_data_by_query(query_type)

    # Titres dynamiques
    titles = {
        'world': "Population mondiale par année",
        'region': "Population par région et par année",
        'top10': "Top 10 des pays les plus peuplés par année",
        'europe': "Population des pays d'Europe par année",
        'about': "Informations sur le projet"
    }
    title = titles.get(query_type, "Aucune donnée")

    # Gestion des graphiques (reste inchangé)
    plot_html = None
    if view_type == 'graph' or 'map' in view_type:
        if query_type == 'world' and view_type == 'graph': 
            plot_html = du.generate_population_plot()
        elif query_type == 'region' and view_type == 'graph': 
            plot_html = du.generate_region_plot()
        elif query_type == 'top10' and view_type == 'graph': 
            plot_html = du.generate_top_10_bar_plot()
        elif query_type == 'europe' and view_type == 'dens_map':
            plot_html = du.generate_europe_dens_map()

    return render_template(
        'index.html',
        data=data,
        title=title,
        headers=headers,
        query_type=query_type,
        view_type=view_type,
        plot_html=plot_html
    )

# --- ROUTE EXPORT CSV ---
@main.route('/export/csv')
def export_csv():
    query_type = request.args.get('query', 'world')
    data, headers = get_data_by_query(query_type)
    
    # Création du buffer texte
    output = io.StringIO()
    writer = csv.writer(output, delimiter=';')
    
    # Ajout du BOM pour qu'Excel lise bien les accents (utf-8-sig)
    output.write('\ufeff')
    
    writer.writerow(headers)
    for row in data:
        writer.writerow(row)
    
    output.seek(0)
    
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename=export_{query_type}.csv"}
    )

# --- ROUTE EXPORT EXCEL ---
@main.route('/export/excel')
def export_excel():
    query_type = request.args.get('query', 'world')
    data, headers = get_data_by_query(query_type)

    # 1. Création d'un DataFrame Pandas (facilite la création de l'Excel)
    df = pd.DataFrame(data, columns=headers)

    # 2. Création d'un buffer binaire (Excel est un fichier binaire, pas du texte)
    output = io.BytesIO()

    # 3. Écriture du fichier Excel dans le buffer
    # engine='openpyxl' est nécessaire pour le format .xlsx
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Données')

    # 4. Remise du curseur au début du fichier
    output.seek(0)

    # 5. Envoi du fichier
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f"téléchargement_{query_type}.xlsx"
    )