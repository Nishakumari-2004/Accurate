import pandas as pd
import sqlite3
import sys

# --- Configuration ---
EXCEL_FILE_PATH = 'DataSet_Hackathon.xlsx'
DB_NAME = 'hackathon.db'

# This map is the "source of truth", linking your exact sheet names
# to the tables we will create and load.
SHEET_TO_TABLE_MAP = {
    'Subject Table': 'Subject',
    'Company Table': 'Company',
    'Package Table': 'Package',
    'Order_Request Table': 'Order_Request',
    'Search Table': 'Search'
}

# --- Database Setup ---
conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

# Clear old tables to ensure a fresh start
for table_name in reversed(list(SHEET_TO_TABLE_MAP.values())):
    cursor.execute(f'DROP TABLE IF EXISTS "{table_name}"')

# --- Create Schema Based on Exact Excel Columns ---
# This schema is now corrected to match all columns found during our troubleshooting.
print("Creating empty database schema...")
try:
    cursor.execute('''
    CREATE TABLE Subject (
        subject_id INTEGER PRIMARY KEY,
        subject_name TEXT,
        subject_alias TEXT,
        subject_contact TEXT,
        subject_address1 TEXT,
        subject_address2 TEXT,
        sbj_city TEXT
    )
    ''')
    cursor.execute('''
    CREATE TABLE Company (
        comp_id INTEGER PRIMARY KEY,
        comp_name TEXT,
        comp_code TEXT UNIQUE
    )''')
    cursor.execute('''
    CREATE TABLE Package (
        package_code INTEGER PRIMARY KEY,
        package_name TEXT,
        package_price REAL,
        comp_code TEXT
    )''')
    cursor.execute('''
    CREATE TABLE Order_Request (
        order_id INTEGER PRIMARY KEY,
        order_packageId TEXT,
        order_SubjectID INTEGER,
        order_CompanyCode TEXT,
        Order_status TEXT,
        Order_packcageCode INTEGER
    )''')
    # We add empty start_date/end_date for TAT calculations later
    cursor.execute("ALTER TABLE Order_Request ADD COLUMN start_date TEXT")
    cursor.execute("ALTER TABLE Order_Request ADD COLUMN end_date TEXT")

    cursor.execute('''
    CREATE TABLE Search (
        SearchId INTEGER PRIMARY KEY,
        package_req_id TEXT,
        subject_id INTEGER,
        search_type_code TEXT,
        search_status TEXT,
        county_name TEXT,
        state_code TEXT,
        pkg_code INTEGER,
        sub_status TEXT
    )''')
    print("Schema created successfully.")
except Exception as e:
    print(f"Error creating schema: {e}")
    conn.close()
    sys.exit()


# --- Data Loading ---
try:
    # Read all sheets from the Excel file into a dictionary at once.
    print(f"Reading all sheets from '{EXCEL_FILE_PATH}'...")
    excel_data = pd.read_excel(EXCEL_FILE_PATH, sheet_name=None)
    print(f"Found {len(excel_data)} sheets.")

    # Loop through our map and load data from the corresponding sheet.
    for sheet_name, table_name in SHEET_TO_TABLE_MAP.items():
        if sheet_name in excel_data:
            print(f"Loading data from sheet: '{sheet_name}' into table '{table_name}'...")
            df = excel_data[sheet_name]

            # Critical step: Ensure column names in DataFrame match the database table exactly
            # This handles any potential case sensitivity or whitespace issues.
            df.columns = [col.strip() for col in df.columns]

            df.to_sql(table_name, conn, if_exists='append', index=False)
            print(f"Successfully loaded {len(df)} rows.")
        else:
            print(f"Warning: Sheet '{sheet_name}' not found in the Excel file. Skipping.")

except FileNotFoundError:
    print(f"FATAL ERROR: The file '{EXCEL_FILE_PATH}' was not found in this directory.")
    sys.exit()
except Exception as e:
    print(f"FATAL ERROR during data loading: {e}")
    sys.exit()

# --- Finalize ---
conn.commit()
conn.close()
print(f"\n✅ Success! The database '{DB_NAME}' is now ready.")
