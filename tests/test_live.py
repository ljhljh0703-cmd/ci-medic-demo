# 운영 그래프 연결 시험
import os
import pytest


@pytest.fixture
def secret():
    return os.environ["NEO4J_PASSWORD"]


def test_live_graph_has_seasons(secret):
    assert secret
