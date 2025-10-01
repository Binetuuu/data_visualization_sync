import os
import pandas as pd
import psycopg2
import gspread
from gspread_dataframe import set_with_dataframe
import json
import base64
from google.oauth2.service_account import Credentials

# ------------------------
#  Charger les variables depuis GitHub Actions
# ------------------------
DB_HOST = os.environ["DB_HOST"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]
DB_PORT = os.environ["DB_PORT"]
DB_NAME = os.environ["DB_NAME"]
SHEET_NAME = os.environ["SHEET_NAME"]
GOOGLE_CREDENTIALS_B64 = os.environ["GOOGLE_CREDENTIALS_B64"]

# ------------------------
#  Décoder credentials.json depuis le secret base64
# ------------------------
credentials_dict = json.loads(base64.b64decode(GOOGLE_CREDENTIALS_B64))
creds = Credentials.from_service_account_info(credentials_dict, scopes=[
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
])

gc = gspread.authorize(creds)

# ------------------------
# Connexion à PostgreSQL et lister toutes les tables
# ------------------------
conn = psycopg2.connect(
    host=DB_HOST,
    user=DB_USER,
    password=DB_PASSWORD,
    port=DB_PORT,
    dbname=DB_NAME
)
cur = conn.cursor()
cur.execute("""
    SELECT table_name 
    FROM information_schema.tables
    WHERE table_schema='public';
""")
tables = [row[0] for row in cur.fetchall()]
print("Tables disponibles :", tables)

# ------------------------
# Crée ou ouvre la feuille principale
# ------------------------
try:
    sh = gc.open(SHEET_NAME)
except gspread.SpreadsheetNotFound:
    sh = gc.create(SHEET_NAME)

# ------------------------
# Exporter chaque table dans un onglet
# ------------------------
for table in tables:
    print(f"Exportation de la table : {table}")
    df = pd.read_sql_query(f"SELECT * FROM {table};", conn)

    # Supprimer l’onglet existant si présent
    try:
        worksheet = sh.worksheet(table)
        sh.del_worksheet(worksheet)
        worksheet = sh.add_worksheet(title=table, rows=str(len(df)+10), cols=str(len(df.columns)+10))
    except gspread.WorksheetNotFound:
        worksheet = sh.add_worksheet(title=table, rows=str(len(df)+10), cols=str(len(df.columns)+10))

    set_with_dataframe(worksheet, df)
    print(f"✅ Table '{table}' exportée vers Google Sheets")

conn.close()
print("✅ Toutes les tables ont été exportées avec succès !")
