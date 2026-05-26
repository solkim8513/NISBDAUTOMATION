import pandas as pd

from src.excel_reader import infer_column_mapping


def test_due_date_does_not_fuzzy_match_date_added():
    df = pd.DataFrame(
        columns=[
            "Date Added",
            "Follow-up Action (Date)",
            "Name",
            "Source",
            "Status",
            "Quick Summary  (2-3 sentences) - Size, Main Tasks",
        ]
    )

    mapping, warnings = infer_column_mapping(df.columns.tolist(), df)

    assert mapping["date_added"] == "Date Added"
    assert "due_date" not in mapping
    assert not any("due_date" in warning for warning in warnings)
