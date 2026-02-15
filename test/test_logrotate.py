import os


def test_logrotate_policy_present():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'infrastructure', 'logrotate', 'home_lab')
    assert os.path.exists(path)
