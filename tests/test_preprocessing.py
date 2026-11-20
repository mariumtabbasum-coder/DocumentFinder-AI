from services.preprocessing_service import clean_text

def test_clean_text():
    assert clean_text('  Hello   world\n\n\nNext  ')=='Hello world\n\nNext'
