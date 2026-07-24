import yaml
import pytest
import pandas as pd
from utils.db_connector import read_sql_file
from utils.data_validators import (
    validate_counts,
    validate_data_comparison,
    validate_nulls,
    validate_duplicates,
    validate_data_types
)


# 1. Helper to load Stage 2 Config
def load_stage2_config():
    with open("config/stage2_tts_to_integrated.yaml", "r") as f:
        return yaml.safe_load(f)["tts_to_integrated_mappings"]


# 2. Dynamic Tagging / Marker support
def get_parameterized_tests():
    mappings = load_stage2_config()
    params = []
    for m in mappings:
        tag = m.get("tag", "all")
        params.append(pytest.param(m, id=m["test_id"], marks=getattr(pytest.mark, tag)))
    return params


# 3. Stage 2 Test Execution
@pytest.mark.parametrize("cfg", get_parameterized_tests())
def test_stage2_tts_to_integrated(cfg, db_connection):
    """Stage 2: TTS Tables to Integrated Table Validation"""
    test_id = cfg["test_id"]
    print(f"\n==================================================")
    print(f" EXECUTION DETAILS FOR: {test_id}")
    print(f"==================================================")

    # A. Fetch Expected Data from Source SQL File
    source_query_path = cfg["source_query_path"]
    print(f"Executing Source Query from File: {source_query_path}...")
    source_sql = read_sql_file(source_query_path)
    df_expected = pd.read_sql(source_sql, db_connection)
    df_expected.columns = df_expected.columns.str.lower()

    # B. Fetch Actual Data from Target SQL File or Target Table
    if "target_query_path" in cfg and cfg["target_query_path"]:
        target_query_path = cfg["target_query_path"]
        print(f"Executing Target Query from File: {target_query_path}...")
        target_sql = read_sql_file(target_query_path)
    else:
        print(f"Fetching Target Data from Table: {cfg['target_table']}...")
        target_sql = f"SELECT * FROM {cfg['target_table']}"

    df_actual = pd.read_sql(target_sql, db_connection)
    df_actual.columns = df_actual.columns.str.lower()

    # Normalize YAML configuration lists to lowercase to match DataFrame columns
    join_keys = [k.lower() for k in cfg.get("join_keys", [])]
    not_null_cols = [k.lower() for k in cfg.get("not_null_cols", [])]
    primary_keys = [k.lower() for k in cfg.get("primary_keys", [])]

    # -------------------------------------------------------------
    # 1. Count Validation
    # -------------------------------------------------------------
    count_ok, count_summary = validate_counts(df_expected, df_actual)
    print(f"\n[1] {count_summary}")

    # -------------------------------------------------------------
    # 2. Null Validation (on Target Table)
    # -------------------------------------------------------------
    null_ok, null_msg = validate_nulls(df_actual, not_null_cols)
    print(f"[2] Null Check Status: {'PASSED' if null_ok else 'FAILED'} -> {null_msg}")

    # -------------------------------------------------------------
    # 3. Duplicate Validation (on Target Table)
    # -------------------------------------------------------------
    dup_ok, dup_msg = validate_duplicates(df_actual, primary_keys)
    print(f"[3] Duplicate Check Status: {'PASSED' if dup_ok else 'FAILED'} -> {dup_msg}")

    # -------------------------------------------------------------
    # 4. Data Type Validation (on Target Table)
    # -------------------------------------------------------------
    expected_types = cfg.get("expected_data_types", {})
    dtype_ok, dtype_msg = validate_data_types(df_actual, expected_types)
    print(f"[4] Data Type Check Status: {'PASSED' if dtype_ok else 'FAILED'} -> {dtype_msg}")

    # -------------------------------------------------------------
    # 5. Data Value Comparison (Expected vs Actual)
    # -------------------------------------------------------------
    data_ok, report, details = validate_data_comparison(df_expected, df_actual, join_keys)
    print(f"[5] Data Value Match Status: {'MATCHED' if data_ok else 'MISMATCH FOUND'}")

    # Print Discrepancy Report if any check fails
    if not (count_ok and null_ok and dup_ok and dtype_ok and data_ok):
        print("\n" + "=" * 20 + " DETAILED DISCREPANCY REPORT " + "=" * 20)
        print(report)
        print("=" * 69)

    # Assertions
    assert count_ok, f"Count Mismatch in [{test_id}]!"
    assert null_ok, f"Null Check Failed in [{test_id}]: {null_msg}"
    assert dup_ok, f"Duplicate Check Failed in [{test_id}]: {dup_msg}"
    assert dtype_ok, f"Data Type Check Failed in [{test_id}]: {dtype_msg}"
    assert data_ok, f"Data Value Mismatch in [{test_id}]!"