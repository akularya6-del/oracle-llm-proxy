from oracle.services.bayesian import bayesian_engine


def test_bayesian_posterior():
    posterior = bayesian_engine.calculate_posterior(5.0, 5.0)
    assert posterior == 0.5


def test_bayesian_evidence_support():
    new_alpha, new_beta = bayesian_engine.update_with_evidence(5.0, 5.0, 1.0, "SUPPORTS")
    assert new_alpha > 5.0
    assert new_beta == 5.0
