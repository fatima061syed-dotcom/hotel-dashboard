"""Chart functions. Each one returns a Matplotlib figure."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

COLORS = ["#0F6E78", "#E0913A", "#5B5F97", "#B5495B", "#6A994E", "#8D8D8D"]
sns.set_theme(style="whitegrid", palette=COLORS, font_scale=1.05)


def label(col: str) -> str:
    names = {"adr": "Daily rate", "lead_time": "Lead time (days)"}
    return names.get(col, col.replace("_", " ").capitalize())


def _figure(title, xlabel="", ylabel=""):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.set_title(title, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    return fig, ax


def _top(df, col, n=8):
    """Keep the n most frequent values, group the rest as 'Other'."""
    values = df[col].astype(str)
    keep = values.value_counts().index[:n]
    return values.where(values.isin(keep), "Other")


def _sample(df, n=5000):
    return df.sample(n, random_state=42) if len(df) > n else df


def pie(df, cat):
    counts = _top(df, cat, 5).value_counts()
    fig, ax = _figure(f"Share of bookings by {label(cat).lower()}")
    wedges, _ = ax.pie(counts, colors=COLORS, startangle=90, wedgeprops={"edgecolor": "white"})
    legend = [f"{k} ({v / counts.sum():.1%})" for k, v in counts.items()]
    ax.legend(wedges, legend, loc="center left", bbox_to_anchor=(1, 0.5))
    return fig


def histogram(df, num):
    fig, ax = _figure(f"Distribution of {label(num).lower()}", label(num), "Bookings")
    data = df[num][df[num] <= df[num].quantile(0.99)]
    sns.histplot(data, bins=30, ax=ax, color=COLORS[0])
    ax.axvline(data.median(), color=COLORS[1], linestyle="--", label=f"Median: {data.median():.0f}")
    ax.legend()
    return fig


def line(df, date, num):
    series = df.set_index(date)[num].resample("MS").mean()
    fig, ax = _figure(f"Monthly average {label(num).lower()}", "Month", label(num))
    ax.plot(series.index, series.values, marker="o", color=COLORS[0])
    fig.autofmt_xdate()
    return fig


def bar(df, cat, num):
    data = df.assign(group=_top(df, cat)).groupby("group")[num].mean().sort_values(ascending=False)
    fig, ax = _figure(f"Average {label(num).lower()} by {label(cat).lower()}", label(num), label(cat))
    sns.barplot(x=data.values, y=data.index, ax=ax, color=COLORS[0])
    return fig


def scatter(df, x, y, hue):
    s = _sample(df, 3000)
    fig, ax = _figure(f"{label(y)} vs {label(x).lower()}", label(x), label(y))
    sns.scatterplot(x=s[x], y=s[y], hue=_top(s, hue, 4), alpha=0.5, s=18, ax=ax)
    ax.legend(title=label(hue))
    return fig


def box(df, cat, num):
    s = df.assign(group=_top(df, cat, 6))
    fig, ax = _figure(f"Spread of {label(num).lower()} by {label(cat).lower()}", label(cat), label(num))
    sns.boxplot(data=s, x="group", y=num, ax=ax, color=COLORS[1], fliersize=2)
    ax.set_xlabel(label(cat))
    ax.set_ylabel(label(num))
    ax.tick_params(axis="x", rotation=30)
    return fig


def heatmap(df, nums):
    corr = df[nums].corr()
    size = max(8, len(nums) * 0.6)
    fig, ax = plt.subplots(figsize=(size, size * 0.75))
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    sns.heatmap(corr, mask=mask, cmap="RdBu_r", center=0, vmin=-1, vmax=1, annot=True, fmt=".2f",
                annot_kws={"size": 8}, cbar_kws={"label": "Correlation"}, ax=ax)
    ax.set_title("Correlation between numerical columns", fontweight="bold")
    ax.set_xlabel("Column")
    ax.set_ylabel("Column")
    return fig


def area(df, date, cat):
    s = df.assign(group=_top(df, cat, 4))
    table = s.groupby([s[date].dt.to_period("M").dt.to_timestamp(), "group"]).size().unstack(fill_value=0).cumsum()
    fig, ax = _figure(f"Cumulative bookings by {label(cat).lower()}", "Month", "Bookings")
    ax.stackplot(table.index, table.T.values, labels=table.columns, colors=COLORS, alpha=0.85)
    ax.legend(loc="upper left", title=label(cat))
    fig.autofmt_xdate()
    return fig


def count(df, cat, hue):
    s = df.assign(group=_top(df, cat), split=_top(df, hue, 3))
    fig, ax = _figure(f"Bookings per {label(cat).lower()}", "Bookings", label(cat))
    sns.countplot(data=s, y="group", hue="split", order=s["group"].value_counts().index, ax=ax)
    ax.set_xlabel("Bookings")
    ax.set_ylabel(label(cat))
    ax.legend(title=label(hue))
    return fig


def violin(df, cat, num):
    s = _sample(df.assign(group=_top(df, cat, 4)))
    s = s[s[num] <= s[num].quantile(0.99)]
    fig, ax = _figure(f"Density of {label(num).lower()} by {label(cat).lower()}", label(cat), label(num))
    sns.violinplot(data=s, x="group", y=num, ax=ax, color=COLORS[2], cut=0)
    ax.set_xlabel(label(cat))
    ax.set_ylabel(label(num))
    ax.tick_params(axis="x", rotation=20)
    return fig


def bubble(df, cat, x, y):
    g = df.assign(group=_top(df, cat)).groupby("group").agg(x=(x, "mean"), y=(y, "mean"), n=(x, "size"))
    fig, ax = _figure(f"Bubble chart: {label(cat).lower()} (size = bookings)",
                      f"Average {label(x).lower()}", f"Average {label(y).lower()}")
    ax.scatter(g.x, g.y, s=g.n / g.n.max() * 1500 + 30, color=COLORS[0], alpha=0.5)
    for name, row in g.iterrows():
        ax.annotate(name, (row.x, row.y), fontsize=8, ha="center")
    ax.margins(0.15)
    return fig
