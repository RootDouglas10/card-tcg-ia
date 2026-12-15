from card_tcg_ia import __version__


def test_version_is_defined() -> None:
    assert isinstance(__version__, str)
    assert len(__version__) > 0