from flask import Blueprint, render_template, request, Response, send_file
from models import analysis_utils as au
import csv
import io
import pandas as pd

analysis = Blueprint('analysis', __name__)

# Fonction utilitaire pour éviter la répétition dans le contrôleur d'analyse
def get_analysis_data(analysis_type):
    configs = {
        'trends': au.get_historical_trends_data,
        'regions': au.get_regional_analysis_data,
        'projections': au.get_projections_data
    }
    if analysis_type in configs:
        # On récupère le tuple (plot_html, dataframe)
        _, df = configs[analysis_type]()
        return df
    return None

@analysis.route('/analysis')
def show_analysis():
    analysis_type = request.args.get('type', 'trends')
    configs = {
        'trends': ("Tendances Mondiales", au.get_historical_trends_data),
        'regions': ("Comparaisons Régionales", au.get_regional_analysis_data),
        'projections': ("Projections Futures (Régression)", au.get_projections_data)
    }

    if analysis_type in configs:
        title, func = configs[analysis_type]
        plot_html, df = func()
        return render_template('analysis.html', 
                               plot_html=plot_html, 
                               data=df, 
                               title=title, 
                               analysis_type=analysis_type)
    
    return render_template('analysis.html', title="Erreur", analysis_type="none")

# --- NOUVELLE ROUTE EXPORT CSV ---
@analysis.route('/analysis/export/csv')
def export_analysis_csv():
    analysis_type = request.args.get('type', 'trends')
    df = get_analysis_data(analysis_type)
    
    if df is None: return "Erreur", 404

    output = io.StringIO()
    # Utilisation de la méthode to_csv de Pandas pour plus de simplicité
    df.to_csv(output, index=False, sep=';', encoding='utf-16') # utf-16 pour Excel
    
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename=analyse_{analysis_type}.csv"}
    )

# --- NOUVELLE ROUTE EXPORT EXCEL ---
@analysis.route('/analysis/export/excel')
def export_analysis_excel():
    analysis_type = request.args.get('type', 'trends')
    df = get_analysis_data(analysis_type)

    if df is None: return "Erreur", 404

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Analyse')

    output.seek(0)
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f"analyse_{analysis_type}.xlsx"
    )