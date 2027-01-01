# Imports
from pathlib import Path
import sqlite3


# Project paths
project_root = Path(__file__).resolve().parents[2]
database_path = project_root / "data" / "database" / "polaris.db"


# Database connection
def get_connection():
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    return connection

# Test database connection
if __name__ == "__main__":
    connection = get_connection()

    print("P.O.L.A.R.I.S. database connected successfully!")

    connection.close()