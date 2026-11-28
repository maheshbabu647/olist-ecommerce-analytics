"""
Data Profiling Utility Module

Simple, reusable helper functions used by the data profiling notebooks
in notebooks/data_profiling/ to inspect the Olist datasets.
"""

import numpy as np
import pandas as pd


# =============================================================================
# 1. DATASET OVERVIEW
# =============================================================================

def get_dataset_overview(df, name, grain, pk_col=None, date_cols=None):
    """Return a summary table with row count, column count, memory, grain, PK, and date range."""
    total_rows = len(df)
    total_columns = len(df.columns)
    memory_bytes = df.memory_usage(deep=True).sum()
    memory_mb = memory_bytes / (1024 * 1024)

    # Check if the primary key column is unique
    if pk_col is not None and pk_col in df.columns:
        distinct_pk_count = df[pk_col].nunique(dropna=False)
        if distinct_pk_count == total_rows:
            pk_status = "Yes (Unique)"
        else:
            duplicate_count = total_rows - distinct_pk_count
            pk_status = f"No ({duplicate_count} duplicate entries)"
        pk_info = f"{pk_col} — {pk_status}"
    elif pk_col is not None:
        pk_info = pk_col
    else:
        pk_info = "Not Specified"

    # Find the earliest and latest dates across the given date columns
    date_coverage = "N/A"
    if date_cols is not None:
        date_points = []
        for col_name in date_cols:
            if col_name in df.columns:
                parsed_dates = pd.to_datetime(df[col_name], errors="coerce")
                clean_dates = parsed_dates.dropna()
                if len(clean_dates) > 0:
                    date_points.append(clean_dates.min())
                    date_points.append(clean_dates.max())

        if len(date_points) > 0:
            earliest_date = min(date_points).strftime("%Y-%m-%d")
            latest_date = max(date_points).strftime("%Y-%m-%d")
            date_coverage = f"{earliest_date} to {latest_date}"

    overview_rows = [
        ("Dataset Name", name),
        ("Number of Rows (Records)", f"{total_rows:,}"),
        ("Number of Columns (Attributes)", str(total_columns)),
        ("Memory Usage (approx.)", f"{memory_mb:.2f} MB"),
        ("Record Grain", grain),
        ("Primary Key / Identification", pk_info),
        ("Date Coverage", date_coverage),
    ]

    overview_df = pd.DataFrame(overview_rows, columns=["Detail", "Value"])
    return overview_df


# =============================================================================
# 2. COLUMN STRUCTURE AND DATA TYPES
# =============================================================================

def get_column_structure(df, semantic_type_map=None):
    """Return a table describing each column's data type, uniqueness, and sample values."""
    total_rows = len(df)
    column_rows = []

    for col_name in df.columns:
        pandas_dtype = str(df[col_name].dtype)

        if semantic_type_map is not None and col_name in semantic_type_map:
            semantic_type = semantic_type_map[col_name]
        elif semantic_type_map is not None:
            semantic_type = "Inferred " + pandas_dtype
        else:
            semantic_type = pandas_dtype

        non_null_count = int(df[col_name].notna().sum())
        unique_count = int(df[col_name].nunique(dropna=True))

        if total_rows > 0:
            unique_pct = (unique_count / total_rows) * 100
        else:
            unique_pct = 0.0

        # Assign a simple cardinality label
        if unique_count == total_rows:
            cardinality = "Unique (100%)"
        elif unique_pct >= 50.0:
            cardinality = "High (>50%)"
        elif unique_pct >= 5.0 or unique_count >= 100:
            cardinality = "Medium (5%-50%)"
        else:
            cardinality = "Low (<5%)"

        # Collect up to 3 sample values for display
        non_null_values = df[col_name].dropna().unique()
        first_three_values = non_null_values[:3]
        sample_parts = []
        for value in first_three_values:
            sample_parts.append(repr(value))
        sample_text = ", ".join(sample_parts)

        if len(sample_text) > 45:
            sample_text = sample_text[:42] + "..."
        if sample_text == "":
            sample_text = "All Null"

        column_rows.append({
            "Column Name": col_name,
            "Pandas dtype": pandas_dtype,
            "Semantic Type": semantic_type,
            "Non-Null Count": f"{non_null_count:,}",
            "Unique Count": f"{unique_count:,}",
            "Unique %": f"{unique_pct:.2f}%",
            "Cardinality": cardinality,
            "Sample Values": sample_text,
        })

    structure_df = pd.DataFrame(column_rows)
    return structure_df


# =============================================================================
# 3. MISSING-VALUE PROFILING
# =============================================================================

def get_missing_profile(df, group_by_col=None):
    """
    Check missing values in three ways:
    1. Overall missing count and percentage per column.
    2. Co-occurrence patterns of missing values across columns.
    3. Optional breakdown by a grouping column (e.g., order_status).
    """
    total_rows = len(df)

    # Step 1: Overall missing counts per column
    missing_rows = []
    for col_name in df.columns:
        missing_count = int(df[col_name].isna().sum())
        non_missing_count = total_rows - missing_count

        if total_rows > 0:
            missing_pct = (missing_count / total_rows) * 100
        else:
            missing_pct = 0.0
        non_missing_pct = 100.0 - missing_pct

        missing_rows.append({
            "Column Name": col_name,
            "Missing Count": missing_count,
            "Missing %": round(missing_pct, 2),
            "Non-Missing Count": non_missing_count,
            "Non-Missing %": round(non_missing_pct, 2),
        })

    overall_df = pd.DataFrame(missing_rows)
    overall_df = overall_df.sort_values(by="Missing Count", ascending=False)
    overall_df = overall_df.reset_index(drop=True)

    # Step 2: Find which columns have missing values and count co-occurrence patterns
    cols_with_missing = []
    for item in missing_rows:
        if item["Missing Count"] > 0:
            cols_with_missing.append(item["Column Name"])

    if len(cols_with_missing) > 0:
        null_mask = df[cols_with_missing].isna()
        patterns_df = null_mask.value_counts().reset_index(name="Record Count")
        patterns_df["% of Total"] = (patterns_df["Record Count"] / total_rows * 100).round(2)
    else:
        patterns_df = pd.DataFrame([{
            "Pattern": "No missing values in any column",
            "Record Count": total_rows,
            "% of Total": 100.0,
        }])

    # Step 3: Group-wise missingness breakdown (if requested)
    group_df = None
    if group_by_col is not None and group_by_col in df.columns and len(cols_with_missing) > 0:
        group_rows = []
        grouped_data = df.groupby(group_by_col, dropna=False)

        for group_name, group_frame in grouped_data:
            group_total = len(group_frame)
            group_row = {
                group_by_col: str(group_name),
                "Total Records": group_total,
            }
            for col_name in cols_with_missing:
                col_missing = int(group_frame[col_name].isna().sum())
                if group_total > 0:
                    col_pct = (col_missing / group_total) * 100
                else:
                    col_pct = 0.0
                group_row[f"{col_name} (Missing)"] = f"{col_missing:,} ({col_pct:.1f}%)"

            group_rows.append(group_row)

        group_df = pd.DataFrame(group_rows)
        group_df = group_df.sort_values(by="Total Records", ascending=False)
        group_df = group_df.reset_index(drop=True)

    return overall_df, patterns_df, group_df


# =============================================================================
# 4. DUPLICATE PROFILING
# =============================================================================

def get_duplicate_profile(df, pk_cols=None):
    """Check for exact duplicate rows and duplicate primary/candidate keys."""
    total_rows = len(df)

    # Exact duplicate rows across all columns
    full_dup_count = int(df.duplicated().sum())
    if total_rows > 0:
        full_dup_pct = (full_dup_count / total_rows) * 100
    else:
        full_dup_pct = 0.0

    summary_df = pd.DataFrame([{
        "Total Records": total_rows,
        "Complete Row Duplicates": full_dup_count,
        "Complete Row Duplicate %": f"{full_dup_pct:.2f}%",
    }])

    pk_summary_df = None
    repeated_keys_df = None

    if pk_cols is not None:
        valid_pk_cols = []
        for col_name in pk_cols:
            if col_name in df.columns:
                valid_pk_cols.append(col_name)

        if len(valid_pk_cols) > 0:
            dup_key_mask = df.duplicated(subset=valid_pk_cols, keep=False)
            dup_key_row_count = int(dup_key_mask.sum())
            distinct_key_count = len(df[valid_pk_cols].drop_duplicates())

            if total_rows > 0:
                dup_key_pct = (dup_key_row_count / total_rows) * 100
            else:
                dup_key_pct = 0.0

            if dup_key_row_count == 0:
                is_unique_text = "Yes"
            else:
                is_unique_text = "No"

            pk_summary_df = pd.DataFrame([{
                "Key Columns": ", ".join(valid_pk_cols),
                "Distinct Key Combinations": f"{distinct_key_count:,}",
                "Rows with Duplicated Key": dup_key_row_count,
                "Key Duplicate Row %": f"{dup_key_pct:.2f}%",
                "Is Key Unique?": is_unique_text,
            }])

            if dup_key_row_count > 0:
                dup_rows_only = df[dup_key_mask]
                repeated_keys = dup_rows_only.groupby(valid_pk_cols).size()
                repeated_keys = repeated_keys.reset_index(name="Repetition Count")
                repeated_keys = repeated_keys.sort_values(by="Repetition Count", ascending=False)
                repeated_keys_df = repeated_keys.head(10)

    return {
        "summary": summary_df,
        "pk_summary": pk_summary_df,
        "repeated_keys_sample": repeated_keys_df,
    }


# =============================================================================
# 5. NUMERIC PROFILING
# =============================================================================

def get_numeric_profile(df, cols=None):
    """Calculate summary statistics, zero/negative counts, and IQR outliers for numeric columns."""
    if cols is None:
        cols = df.select_dtypes(include=[np.number]).columns.tolist()

    if len(cols) == 0:
        return pd.DataFrame([{"Message": "No numerical columns detected."}])

    numeric_rows = []
    for col_name in cols:
        values = df[col_name].dropna()
        value_count = len(values)
        if value_count == 0:
            continue

        mean_val = float(values.mean())
        if value_count > 1:
            std_val = float(values.std())
        else:
            std_val = 0.0

        min_val = float(values.min())
        q1_val = float(values.quantile(0.25))
        median_val = float(values.median())
        q3_val = float(values.quantile(0.75))
        max_val = float(values.max())
        iqr_val = q3_val - q1_val

        zero_count = int((values == 0).sum())
        zero_pct = (zero_count / value_count) * 100

        neg_count = int((values < 0).sum())
        neg_pct = (neg_count / value_count) * 100

        lower_bound = q1_val - (1.5 * iqr_val)
        upper_bound = q3_val + (1.5 * iqr_val)
        outlier_mask = (values < lower_bound) | (values > upper_bound)
        outlier_count = int(outlier_mask.sum())
        outlier_pct = (outlier_count / value_count) * 100

        numeric_rows.append({
            "Column": col_name,
            "Count": f"{value_count:,}",
            "Mean": round(mean_val, 2),
            "Std": round(std_val, 2),
            "Min": round(min_val, 2),
            "Q1 (25%)": round(q1_val, 2),
            "Median": round(median_val, 2),
            "Q3 (75%)": round(q3_val, 2),
            "Max": round(max_val, 2),
            "IQR": round(iqr_val, 2),
            "Zero Count": f"{zero_count:,} ({zero_pct:.1f}%)",
            "Neg Count": f"{neg_count:,} ({neg_pct:.1f}%)",
            "Lower Bound": round(lower_bound, 2),
            "Upper Bound": round(upper_bound, 2),
            "Outliers (IQR)": f"{outlier_count:,} ({outlier_pct:.1f}%)",
        })

    return pd.DataFrame(numeric_rows)


# =============================================================================
# 6. CATEGORICAL PROFILING
# =============================================================================

def get_categorical_profile(df, cols=None, top_n=10, rare_threshold_pct=1.0):
    """Profile categorical columns with top category frequencies and text hygiene checks."""
    if cols is None:
        cols = df.select_dtypes(include=["object", "category", "string"]).columns.tolist()

    distributions = {}
    hygiene_rows = []

    for col_name in cols:
        text_values = df[col_name].dropna().astype(str)
        value_count = len(text_values)
        if value_count == 0:
            continue

        # Build frequency table
        freq_series = text_values.value_counts()
        freq_df = freq_series.reset_index()
        freq_df.columns = ["Category Value", "Frequency"]
        freq_df["Percentage"] = (freq_df["Frequency"] / value_count * 100).round(2)
        freq_df["Cumulative %"] = freq_df["Percentage"].cumsum().round(2)
        freq_df["Is Rare (<1%)"] = freq_df["Percentage"] < rare_threshold_pct
        distributions[col_name] = freq_df.head(top_n)

        # Text hygiene checks
        stripped_values = text_values.str.strip()
        whitespace_count = int((text_values != stripped_values).sum())
        empty_str_count = int((stripped_values == "").sum())

        lower_values = text_values.str.lower()
        casing_diff_count = len(text_values.unique()) - len(lower_values.unique())
        rare_category_count = int((freq_df["Percentage"] < rare_threshold_pct).sum())

        hygiene_rows.append({
            "Column": col_name,
            "Unique Categories": len(freq_series),
            "Leading/Trailing Whitespace": whitespace_count,
            "Empty Strings": empty_str_count,
            "Casing Variations": casing_diff_count,
            "Rare Categories Count (<1%)": rare_category_count,
        })

    if len(hygiene_rows) > 0:
        hygiene_df = pd.DataFrame(hygiene_rows)
    else:
        hygiene_df = pd.DataFrame()

    return {
        "distributions": distributions,
        "hygiene_summary": hygiene_df,
    }


# =============================================================================
# 7. DATE AND TIME PROFILING
# =============================================================================

def get_datetime_profile(df, date_cols, chronological_checks=None):
    """Profile datetime columns for parse health, date range, monthly counts, and order rules."""
    total_rows = len(df)
    summary_rows = []
    monthly_distributions = {}
    parsed_dates_map = {}

    for col_name in date_cols:
        if col_name not in df.columns:
            continue

        raw_series = df[col_name]
        parsed_series = pd.to_datetime(raw_series, errors="coerce")
        parsed_dates_map[col_name] = parsed_series

        non_null_raw = int(raw_series.notna().sum())
        valid_count = int(parsed_series.notna().sum())
        failed_count = non_null_raw - valid_count
        missing_count = total_rows - non_null_raw

        if valid_count > 0:
            earliest = parsed_series.min()
            latest = parsed_series.max()
            earliest_str = earliest.strftime("%Y-%m-%d %H:%M:%S")
            latest_str = latest.strftime("%Y-%m-%d %H:%M:%S")
            span_days_str = f"{(latest - earliest).days:,}"

            month_counts = parsed_series.dt.to_period("M").value_counts().sort_index().reset_index()
            month_counts.columns = ["Year-Month", "Record Count"]
            month_counts["% of Total"] = (month_counts["Record Count"] / valid_count * 100).round(2)
            monthly_distributions[col_name] = month_counts
        else:
            earliest_str = "N/A"
            latest_str = "N/A"
            span_days_str = "N/A"

        summary_rows.append({
            "Column": col_name,
            "Parsed Valid": f"{valid_count:,}",
            "Parse Failures": failed_count,
            "Missing Count": f"{missing_count:,}",
            "Earliest Date": earliest_str,
            "Latest Date": latest_str,
            "Span (Days)": span_days_str,
        })

    summary_df = pd.DataFrame(summary_rows)

    # Check chronological order between pairs of date columns
    chrono_df = None
    if chronological_checks is not None:
        chrono_rows = []
        for earlier_col, later_col, rule_description in chronological_checks:
            if earlier_col in parsed_dates_map and later_col in parsed_dates_map:
                earlier_dates = parsed_dates_map[earlier_col]
                later_dates = parsed_dates_map[later_col]

                both_present = earlier_dates.notna() & later_dates.notna()
                comparable_count = int(both_present.sum())

                if comparable_count > 0:
                    valid_mask = earlier_dates[both_present] <= later_dates[both_present]
                    valid_pairs = int(valid_mask.sum())
                    violations = comparable_count - valid_pairs
                    violation_pct = (violations / comparable_count) * 100

                    if violations == 0:
                        consistent_text = "Yes"
                    else:
                        consistent_text = "No (Violations Found)"

                    chrono_rows.append({
                        "Rule Description": rule_description,
                        "Earlier Column": earlier_col,
                        "Later Column": later_col,
                        "Comparable Pairs": f"{comparable_count:,}",
                        "Valid Pairs": f"{valid_pairs:,}",
                        "Violations": f"{violations:,}",
                        "Violation %": f"{violation_pct:.2f}%",
                        "Consistent?": consistent_text,
                    })

        chrono_df = pd.DataFrame(chrono_rows)

    return summary_df, monthly_distributions, chrono_df


# =============================================================================
# 8. RELATIONSHIP AND REFERENTIAL CONSISTENCY PROFILING
# =============================================================================

def check_referential_integrity(
    child_df,
    parent_df,
    fk_col,
    pk_col,
    child_name="Child Table",
    parent_name="Parent Table",
):
    """Check whether every non-null foreign key in child_df exists in parent_df."""
    total_child_rows = len(child_df)
    child_fks = child_df[fk_col].dropna()
    distinct_child_fks = int(child_fks.nunique())
    parent_pks = set(parent_df[pk_col].dropna())

    orphan_mask = ~child_fks.isin(parent_pks)
    orphan_row_count = int(orphan_mask.sum())
    orphan_distinct_fks = int(child_fks[orphan_mask].nunique())

    if total_child_rows > 0:
        orphan_pct = (orphan_row_count / total_child_rows) * 100
    else:
        orphan_pct = 0.0

    if orphan_row_count == 0:
        integrity_status = "100% Intact"
    else:
        integrity_status = f"Violated ({orphan_distinct_fks} orphan keys)"

    summary_df = pd.DataFrame([{
        "Child Dataset": child_name,
        "Child FK Column": fk_col,
        "Parent Dataset": parent_name,
        "Parent PK Column": pk_col,
        "Total Child Records": f"{total_child_rows:,}",
        "Distinct Child FKs": f"{distinct_child_fks:,}",
        "Distinct Parent PKs": f"{len(parent_pks):,}",
        "Orphan Rows": f"{orphan_row_count:,}",
        "Orphan %": f"{orphan_pct:.2f}%",
        "Referential Integrity": integrity_status,
    }])

    orphan_sample_df = None
    if orphan_row_count > 0:
        missing_keys = child_fks[orphan_mask]
        orphan_rows = child_df[child_df[fk_col].isin(missing_keys)]
        orphan_sample_df = orphan_rows.head(5)

    return summary_df, orphan_sample_df
