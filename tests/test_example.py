from src.viz.plots import quick_bar


def test_quick_bar_runs():
    fig, ax = quick_bar(["A", "B"], [1, 2], title="Test", xlabel="X", ylabel="Y")
    assert fig is not None
    assert ax is not None
