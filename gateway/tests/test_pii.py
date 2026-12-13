from app.pii import redact


def test_redacts_email_nric_phone_card():
    text = ("Contact jane.tan@example.com or +65 9123 4567. NRIC S1234567D. "
            "Card 4111 1111 1111 1111.")
    out, counts = redact(text)
    assert "jane.tan" not in out and "S1234567D" not in out and "4111" not in out and "9123" not in out
    assert counts == {"EMAIL": 1, "NRIC": 1, "CARD": 1, "PHONE": 1}


def test_leaves_ordinary_numbers_alone():
    text = "Quote for 1200 bolts at $3.40 each, lead time 21 days, order 88213."
    out, counts = redact(text)
    assert out == text
    assert counts == {}


def test_card_requires_luhn():
    # 16 digits that fail the Luhn check are an order number, not a card
    out, counts = redact("Ref 1234 5678 9012 3456")
    assert "CARD" not in counts
