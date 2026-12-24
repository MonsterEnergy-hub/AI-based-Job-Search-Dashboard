from app.core.config import Settings, settings


def test_data_directory_is_user_scoped_and_absolute() -> None:
    assert settings.data_dir.is_absolute()
    assert settings.documents_dir == settings.data_dir / "documents"


def test_database_defaults_to_user_data_directory() -> None:
    database_path = settings.database_url.removeprefix("sqlite:///")
    assert str(settings.data_dir) in database_path


def test_custom_data_directory_sets_database_location(tmp_path) -> None:
    custom_settings = Settings(data_dir=tmp_path)
    assert custom_settings.database_url == f"sqlite:///{tmp_path / 'career_dashboard.db'}"
    assert custom_settings.documents_dir == tmp_path / "documents"
