import yaml
import pytest
import pandas as pd
from utils.data_validators import (
    validate_counts,
    validate_data_comparison,
    validate_nulls,
    validate_referential_integrity
)

def load_stage3_config():
    with open("config/stage3_integrated_to_consolidated.yaml", "r") as f:
        return yaml.safe_load(f)["integrated_to_consolidated_mappings"]

stage3_mappings = load_stage3_config()

@pytest.mark.parametrize("cfg", stage3_mappings, ids=[m["test_id"] for m in stage3_mappings])
def test_stage3_integrated_to_consolidated(cfg, db_connection):
    df_integrated = pd.read_sql(f"SELECT * FROM {cfg['source_table']}", db_connection)
    df_consolidated = pd.read_sql(f"SELECT * FROM {cfg['target_table']}", db_connection)

    # 1. Count Validation
    count_ok, count_msg = validate_counts(df_integrated, df_consolidated)
    assert count_ok, f"Count Mismatch in {cfg['test_id']}: {count_msg}"

    # 2. Null Check
    null_ok, null_msg = validate_nulls(df_consolidated, cfg["not_null_cols"])
    assert null_ok, f"Null Check Failed in {cfg['test_id']}: {null_msg}"

    # 3. Referential Integrity Check
    fk_info = cfg["foreign_key_check"]
    df_parent = pd.read_sql(f"SELECT {fk_info['parent_pk']} FROM {fk_info['parent_table']}", db_connection)
    ri_ok, ri_msg = validate_referential_integrity(
        child_df=df_consolidated,
        parent_df=df_parent,
        fk=fk_info["child_fk"],
        pk=fk_info["parent_pk"]
    )
    assert ri_ok, f"Referential Integrity Failed in {cfg['test_id']}: {ri_msg}"

    # 4. Data Comparison
    data_ok, report = validate_data_comparison(df_integrated, df_consolidated, cfg["join_keys"])
    if not data_ok:
        print(f"\n--- Discrepancy Report for {cfg['test_id']} ---\n{report}")
    assert data_ok, f"Data Mismatch in {cfg['test_id']}!"