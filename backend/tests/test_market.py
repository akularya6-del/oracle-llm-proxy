from oracle.services.market import market_engine


def test_market_engine_exists():
    assert market_engine is not None
