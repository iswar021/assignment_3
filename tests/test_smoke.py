from sk_assistant import __version__
from sk_assistant.config import Settings


def test_version():
    assert __version__ == "0.1.0"


def test_settings_defaults():
    s = Settings(_env_file=None)
    keys = s.parse_api_keys()
    assert keys.get("hr_key") == "hr"
    assert keys.get("finance_key") == "finance"
    assert keys.get("general_key") == "general"