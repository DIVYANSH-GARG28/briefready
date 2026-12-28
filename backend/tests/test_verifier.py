from app.domain.verifier import resolve_quote_to_spans


def test_exact_match_with_emoji_and_non_bmp():
    # 🚀 is 1 code point in Python, 2 UTF-16 code units in JS; 𐍈 (U+10348) is also non-BMP
    text = "Launch 🚀𐍈 a five-page website."
    res = resolve_quote_to_spans(text, "five-page website")
    assert res.is_valid is True
    assert res.validation_status == "verified"
    assert len(res.spans) == 1
    span = res.spans[0]
    assert text[span.start_offset:span.end_offset] == "five-page website"


def test_ambiguous_repeated_quotation_is_flagged():
    text = "Build a modern website. Keep the design modern."
    res = resolve_quote_to_spans(text, "modern")
    assert res.is_valid is True
    assert res.validation_status == "ambiguous"
    assert len(res.spans) == 2
    assert all(s.is_ambiguous and s.match_count == 2 for s in res.spans)


def test_fabricated_quote_fails_closed():
    text = "Build a five-page website."
    res = resolve_quote_to_spans(text, "ten-page mobile app")
    assert res.is_valid is False
    assert res.validation_status == "rejected"
    assert res.spans == []
