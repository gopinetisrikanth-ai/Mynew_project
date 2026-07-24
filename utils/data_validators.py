import pandas as pd
import datacompy


def validate_counts(df_source: pd.DataFrame, df_target: pd.DataFrame) -> tuple[bool, str]:
    """Validates row counts and returns explicit breakdown if counts differ."""
    count_src = len(df_source)
    count_tgt = len(df_target)
    is_valid = count_src == count_tgt

    summary = (
        f"Row Count Check: {'PASSED' if is_valid else 'FAILED'}\n"
        f"  • Source Rows: {count_src}\n"
        f"  • Target Rows: {count_tgt}\n"
        f"  • Difference : {abs(count_src - count_tgt)} row(s)"
    )
    return is_valid, summary


def validate_data_comparison(
        df_source: pd.DataFrame,
        df_target: pd.DataFrame,
        join_keys: list[str]
) -> tuple[bool, str, dict]:
    """Performs datacompy comparison and extracts specific mismatch metadata."""
    comparison = datacompy.Compare(
        df1=df_source,
        df2=df_target,
        join_columns=join_keys,
        df1_name="Source",
        df2_name="Target"
    )

    is_matched = comparison.matches()

    details = {
        "df1_unq_rows": len(comparison.df1_unq_rows),
        "df2_unq_rows": len(comparison.df2_unq_rows),
        "mismatched_rows": len(comparison.intersect_rows) - len(comparison.intersect_rows.dropna()),
        "report": comparison.report()
    }

    return is_matched, comparison.report(), details


def validate_nulls(df: pd.DataFrame, columns: list[str]) -> tuple[bool, str]:
    """Checks if any specified mandatory columns contain NULL or NaN values."""
    # Ensure all requested columns exist in dataframe
    missing_cols = [col for col in columns if col not in df.columns]
    if missing_cols:
        return False, f"Columns not found in DataFrame: {missing_cols}"

    null_counts = df[columns].isnull().sum()
    failed_cols = null_counts[null_counts > 0].to_dict()
    is_valid = len(failed_cols) == 0

    msg = "No unexpected NULLs found." if is_valid else f"NULLs found in columns: {failed_cols}"
    return is_valid, msg


def validate_duplicates(df: pd.DataFrame, primary_keys: list[str]) -> tuple[bool, str]:
    """Checks for duplicate rows based on primary key column(s)."""
    # Ensure all requested primary key columns exist in dataframe
    missing_cols = [col for col in primary_keys if col not in df.columns]
    if missing_cols:
        return False, f"Primary key columns not found in DataFrame: {missing_cols}"

    dup_count = df.duplicated(subset=primary_keys).sum()
    is_valid = dup_count == 0

    msg = "No duplicates found." if is_valid else f"Found {dup_count} duplicate row(s) on key(s): {primary_keys}"
    return is_valid, msg


def validate_referential_integrity(
        child_df: pd.DataFrame,
        parent_df: pd.DataFrame,
        fk: str,
        pk: str
) -> tuple[bool, str]:
    """Ensures all foreign keys in child_df exist in parent_df primary key list."""
    orphans = child_df[~child_df[fk].isin(parent_df[pk])]
    is_valid = len(orphans) == 0

    msg = "Referential integrity intact." if is_valid else f"Found {len(orphans)} orphan row(s) with missing parent key!"
    return is_valid, msg


# ➕ Added missing function here
def validate_data_types(df: pd.DataFrame, expected_types: dict[str, str]) -> tuple[bool, str]:
    """
    Validates whether specified columns match expected data types in DataFrame.

    Example expected_types input:
        {"customer_id": "int64", "email": "object"}
    """
    if not expected_types:
        return True, "No data type requirements specified."

    mismatches = {}
    for col, expected_type in expected_types.items():
        col_lower = col.lower()
        if col_lower not in df.columns:
            mismatches[col] = "Column not found in DataFrame"
        else:
            actual_type = str(df[col_lower].dtype)
            if actual_type != expected_type.lower():
                mismatches[col] = f"Expected: {expected_type}, Actual: {actual_type}"

    is_valid = len(mismatches) == 0
    msg = "All expected data types match." if is_valid else f"Type mismatches: {mismatches}"
    return is_valid, msg