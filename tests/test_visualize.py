import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from shiftsmart.generator import demo_scenario  # noqa: E402
from shiftsmart.greedy import greedy_schedule  # noqa: E402
from shiftsmart.visualize import plot_availability, plot_schedule  # noqa: E402


def test_plot_availability_returns_figure():
    fig = plot_availability(demo_scenario())
    assert fig is not None
    plt.close(fig)


def test_plot_schedule_returns_figure():
    s = demo_scenario()
    fig = plot_schedule(s, greedy_schedule(s))
    assert fig is not None
    plt.close(fig)