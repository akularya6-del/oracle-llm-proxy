from oracle.services.retrieval import retrieval_engine


def test_retrieval_engine_exists():
    assert retrieval_engine is not None
