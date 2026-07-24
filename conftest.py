import pytest
from dotenv import load_dotenv
from utils.db_connector import get_snowflake_engine

# Explicitly load environment variables
load_dotenv()


@pytest.fixture(scope="session")
def db_connection():
    engine = get_snowflake_engine()
    connection = engine.connect()
    yield connection
    connection.close()
    engine.dispose()


# --- Customizing pytest-html Report ---

def pytest_html_report_title(report):
    """Set a custom title for the report."""
    report.title = "ETL Data Testing Framework - Execution Report"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Hook to capture test output (stdout/stderr) and display
    it inside the HTML report stdout foldout section.
    """
    outcome = yield
    report = outcome.get_result()

    # Attach docstring / test description to the report
    report.description = str(item.function.__doc__)


def pytest_html_results_table_header(cells):
    """Add extra columns to the HTML report table."""
    cells.insert(2, "<th>Description</th>")


def pytest_html_results_table_row(report, cells):
    """Populate extra columns in the HTML report table."""
    description = getattr(report, "description", "")
    cells.insert(2, f"<td>{description}</td>")