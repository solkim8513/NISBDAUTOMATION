from src.models import OpportunityRow
from src.row_matcher import find_related_rows


def test_fuzzy_matching_related_rows():
    rows = [
        OpportunityRow(row_number=2, name="RFI1792165 - DOJ Digital Evidence Review Platform DERP", source="GSA_MAS", status="MRAS", action_text="Watch for RFP - 04.01.26", combined_text=""),
        OpportunityRow(row_number=7, name="DOJ Digital Evidence Review Platform (DERP)", source="GSA_MAS", status="RFP", action_text="Gate + Proceed - 05.26.26", combined_text=""),
        OpportunityRow(row_number=9, name="USDA help desk modernization", source="PIEE", status="RFI", action_text="", combined_text=""),
    ]

    matches = find_related_rows(rows)

    assert matches
    best = matches[0]
    assert best.row_a == 2
    assert best.row_b == 7
    assert best.confidence in {"High", "Medium"}


def test_unrelated_rows_do_not_match_high_confidence():
    rows = [
        OpportunityRow(row_number=1, name="Navy ERP Support Services", source="Seaport_NxG", status="RFI", action_text="", combined_text=""),
        OpportunityRow(row_number=2, name="IRS tax software support", source="GSA_MAS", status="RFP", action_text="", combined_text=""),
    ]

    assert find_related_rows(rows) == []
