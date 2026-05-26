from datetime import date

from src.action_parser import classify_action_text, parse_action_history


def test_parse_multiline_action_history():
    text = """Continue research / Watch for RFP - 04.01.26

Gate - 04.16.26
(PWS 2019 2023)

Gate + Proceed with Proposal Development - 05.26.26"""

    events = parse_action_history(text)

    assert len(events) == 3
    assert events[0].event_date == date(2026, 4, 1)
    assert events[0].event_type == "Watch for RFP"
    assert events[1].event_type == "Gate Review"
    assert events[2].event_type == "Proceed"
    assert "Proposal Development" in events[2].normalized_note
    assert all(event.raw_text for event in events)


def test_classify_action_text_known_and_unknown():
    assert classify_action_text("Watch for RFP - 04.01.26").event_type == "Watch for RFP"
    assert classify_action_text("Gate - 04.16.26").event_type == "Gate Review"
    assert classify_action_text("Proceed with Proposal Development - 05.26.26").event_type == "Proceed"
    assert classify_action_text("Continue research - 04.01.26").event_type == "Continue Research"
    assert classify_action_text("Follow-up with capture - 04.01.26").event_type == "Follow-up"
    assert classify_action_text("No-Bid - 04.01.26").event_type == "No-Bid"

    unknown = classify_action_text("Need Brenda context - 04.01.26")
    assert unknown.event_type == "Unknown"
    assert unknown.confidence == "Low"
