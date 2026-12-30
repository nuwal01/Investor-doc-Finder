"""Synthetic cgroup evidence tests; actual Linux qualification remains required."""
import pytest

from scripts.check_linux_runtime import check_limits


def limits():
    return {'memory.max': '4294967296', 'memory.swap.max': '0',
            'cpu.max': '200000 100000', 'pids.max': '128'}


def test_required_limits():
    check_limits(limits(), ['lo'])


@pytest.mark.parametrize('key,value', [
    ('memory.max', 'max'), ('memory.swap.max', 'max'),
    ('memory.swap.max', '4294967296'), ('cpu.max', '100000 100000'),
    ('pids.max', 'max'),
])
def test_rejects_incorrect_effective_limit(key, value):
    with pytest.raises(AssertionError):
        check_limits({**limits(), key: value}, ['lo'])


def test_rejects_external_network_interface():
    with pytest.raises(AssertionError):
        check_limits(limits(), ['eth0', 'lo'])
