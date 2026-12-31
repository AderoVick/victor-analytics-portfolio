import matplotlib.pyplot as plt


def quick_bar(x, y, title: str = "Bar Chart", xlabel: str = "", ylabel: str = ""):
    """Render a simple bar chart using Matplotlib (1 chart per figure, no seaborn)."""
    fig = plt.figure()
    ax = plt.gca()
    ax.bar(x, y)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    return fig, ax
