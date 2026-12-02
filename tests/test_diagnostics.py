from tubeflow.diagnostics import system_diagnostics


def test_diagnostics_returns_expected_fields():
    diagnostics = system_diagnostics()
    assert diagnostics["cpu_count"] >= 1
    assert diagnostics["memory_total_gb"] > 0
    assert diagnostics["disk_total_gb"] > 0
    assert "cpu_percent" in diagnostics
