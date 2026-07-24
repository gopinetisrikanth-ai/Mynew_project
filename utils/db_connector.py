import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from dotenv import load_dotenv

# 1. Dynamically locate the root directory (Myproject001)
BASE_DIR = Path(__file__).resolve().parent.parent  # Go up from utils/ to Myproject001/
ENV_PATH = BASE_DIR / ".env"

# 2. Force load_dotenv to read from the explicit file path
load_dotenv(dotenv_path=ENV_PATH)


def get_snowflake_engine() -> Engine:
    account = os.getenv("SNOWFLAKE_ACCOUNT")
    user = os.getenv("SNOWFLAKE_USER")
    password = os.getenv("SNOWFLAKE_PASSWORD")
    database = os.getenv("SNOWFLAKE_DATABASE")
    schema = os.getenv("SNOWFLAKE_SCHEMA")
    warehouse = os.getenv("SNOWFLAKE_WAREHOUSE")
    role = os.getenv("SNOWFLAKE_ROLE")

    # Debug check with path info
    if not account:
        raise ValueError(
            f"Could not load SNOWFLAKE_ACCOUNT!\n"
            f"Attempted to read .env file at: {ENV_PATH}\n"
            f"Does this file exist? {ENV_PATH.exists()}"
        )

    connection_url = (
        f"snowflake://{user}:{password}@{account}/{database}/{schema}"
        f"?warehouse={warehouse}&role={role}"
    )

    return create_engine(connection_url)


# 3. Helper function to read .sql files relative to BASE_DIR or path string
def read_sql_file(file_path: str) -> str:
    """Reads and returns the SQL text from a given file path."""
    path = Path(file_path)

    # If path is relative, resolve it against the project root directory
    if not path.is_absolute():
        path = BASE_DIR / file_path

    if not path.exists():
        raise FileNotFoundError(f"SQL file not found at path: {path}")

    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()