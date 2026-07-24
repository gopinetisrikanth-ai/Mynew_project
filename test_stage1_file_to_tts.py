import yaml
import pytest
import pandas as pd
from utils.data_validators import validate_counts, validate_data_comparison

# 1. Base function to load raw YAML mapping data
def load_stage1_config():
    with open("config/stage1_file_to_tts.yaml", "r") as f:
        return yaml.safe_load(f)["file_to_tts_mappings"]


# 2. INSERT HERE: Function to attach dynamic markers (tags) to each YAML item
def get_parameterized_tests():
    mappings = load_stage1_config()
    params = []
    for m in mappings:
        tag = m.get("tag", "all")
        # Attach custom pytest marker dynamically based on the 'tag' field in YAML
        params.append(pytest.param(m, id=m["test_id"], marks=getattr(pytest.mark, tag)))
    return params


# 3. Update @pytest.mark.parametrize to use get_parameterized_tests()
@pytest.mark.parametrize("cfg", get_parameterized_tests())
def test_stage1_file_to_tts(cfg, db_connection):
    """Stage 1: File to TTS Table Validation"""
    test_id = cfg["test_id"]
    print(f"\n==================================================")
    print(f" EXECUTION DETAILS FOR: {test_id}")
    print(f"==================================================")

    # 1. Load Datasets
    df_file = pd.read_csv(cfg["file_path"])
    query = f"SELECT * FROM {cfg['table_name']}"
    df_table = pd.read_sql(query, db_connection)
    df_table.columns = df_table.columns.str.lower()

    # 2. Count Validation & Logging
    count_ok, count_summary = validate_counts(df_file, df_table)
    print(count_summary)
    print("-" * 50)

    # 3. Data Value Comparison
    data_ok, report, details = validate_data_comparison(df_file, df_table, cfg["join_keys"])

    print("Data Value Comparison Summary:")
    print(f"  • Rows unique to CSV       : {details['df1_unq_rows']}")
    print(f"  • Rows unique to Snowflake : {details['df2_unq_rows']}")
    print(f"  • Overall Data Match Status: {'MATCHED' if data_ok else 'MISMATCH FOUND'}")

    if not data_ok or not count_ok:
        print("\n" + "=" * 20 + " DETAILED DISCREPANCY REPORT " + "=" * 20)
        print(report)
        print("=" * 69)

    # Assertions
    assert count_ok, f"Count Mismatch in [{test_id}]!"
    assert data_ok, f"Data Value Mismatch in [{test_id}]!"