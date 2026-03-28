import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from models.db_utils import get_db_connection
from sklearn.linear_model import LinearRegression
from plotly.subplots import make_subplots

def get_historical_trends_data():
    """Récupère les tendances mondiales (Population, Natalité, Mortalité)."""
    conn = get_db_connection()
    query = """
        SELECT 
            CAST(year AS INT) as year,
            CAST("TOTAL POPULATION. AS OF 1 JULY (THOUSANDS)" AS FLOAT) * 1000 AS total_population,
            CAST("CRUDE BIRTH RATE (BIRTHS PER 1.000 POPULATION)" AS FLOAT) AS birth_rate,
            CAST("CRUDE DEATH RATE (DEATHS PER 1.000 POPULATION)" AS FLOAT) AS death_rate
        FROM fact_population
        WHERE location_code = '900'
        ORDER BY year ASC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    # Transformation pour la lisibilité
    df['pop_milliards'] = df['total_population'] / 1_000_000_000

    # Création d'un graphique à double axe Y
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Courbe de population (Axe principal)
    fig.add_trace(go.Scatter(x=df['year'], y=df['pop_milliards'], name="Population (Mrd)", 
                             line=dict(color='#1f77b4', width=4)), secondary_y=False)
    
    # Natalité et Mortalité (Axe secondaire)
    fig.add_trace(go.Scatter(x=df['year'], y=df['birth_rate'], name="Natalité", 
                             line=dict(color='#2ca02c', dash='dot')), secondary_y=True)
    fig.add_trace(go.Scatter(x=df['year'], y=df['death_rate'], name="Mortalité", 
                             line=dict(color='#d62728', dash='dot')), secondary_y=True)

    fig.update_layout(title="<b>Transition Démographique Mondiale</b>", hovermode="x unified")
    fig.update_yaxes(title_text="Population (Milliards)", secondary_y=False)
    fig.update_yaxes(title_text="Taux pour 1000 hab.", secondary_y=True)

    return fig.to_html(full_html=False), df

def get_regional_analysis_data():
    """Analyse la croissance par région entre 1950 et 2023."""
    conn = get_db_connection()
    query = """
    WITH population_data AS (
        SELECT r.name AS region_name, fp.year,
               SUM(fp."TOTAL POPULATION. AS OF 1 JULY (THOUSANDS)" * 1000) AS total_population
        FROM fact_population fp
        JOIN region r ON fp.location_code = r.location_code
        WHERE fp.year IN (1950, 2023)
        GROUP BY r.name, fp.year
    ),
    growth_calc AS (
        SELECT region_name,
               MAX(CASE WHEN year = 1950 THEN total_population END) AS pop_1950,
               MAX(CASE WHEN year = 2023 THEN total_population END) AS pop_2023
        FROM population_data
        GROUP BY region_name
    )
    SELECT region_name, pop_1950, pop_2023,
           ((pop_2023 - pop_1950) * 100.0 / pop_1950) AS growth_rate
    FROM growth_calc ORDER BY growth_rate DESC;
    """
    df_growth = pd.read_sql_query(query, conn)
    conn.close()

    fig = px.bar(df_growth, x="growth_rate", y="region_name", orientation='h',
                 title="Croissance globale par région (1950-2023)",
                 labels={"growth_rate": "Croissance (%)", "region_name": "Région"},
                 color="growth_rate", color_continuous_scale="Viridis", text_auto='.1f')
    
    return fig.to_html(full_html=False), df_growth

def get_projections_data():
    """Génère des projections via Régression Linéaire Scikit-Learn."""
    conn = get_db_connection()
    query = 'SELECT CAST(year AS INT) as year, CAST("TOTAL POPULATION. AS OF 1 JULY (THOUSANDS)" AS FLOAT) / 1000000 AS pop_milliards FROM fact_population WHERE location_code = "900" ORDER BY year ASC'
    df_hist = pd.read_sql_query(query, conn)
    conn.close()

    # Entraînement du modèle
    model = LinearRegression()
    model.fit(df_hist[['year']].values, df_hist['pop_milliards'].values)

    # Prédictions 2030-2100
    future_years = [[y] for y in range(2030, 2101, 10)]
    predictions = model.predict(future_years)

    # Graphique combiné
    fig = px.line(df_hist, x='year', y='pop_milliards', title="Projection de la Population Mondiale")
    fig.add_scatter(x=[y[0] for y in future_years], y=predictions, mode='lines+markers', 
                    name='Prédictions', line=dict(dash='dash', color='red'))

    df_pred = pd.DataFrame({'year': [y[0] for y in future_years], 'population': predictions})
    return fig.to_html(full_html=False), df_pred