from modules.anonymizer import ResumeAnonymizer


def test_anonymizer_masks_identifiers_and_keeps_skills():
    result = ResumeAnonymizer().anonymize("Rahul Kumar\nMale\nChennai\nrahul@gmail.com\n9876543210\nPython developer with 3 years of experience.")
    assert "rahul@gmail.com" not in result.text
    assert "9876543210" not in result.text
    assert "Python" in result.text
    assert "3 years" in result.text
