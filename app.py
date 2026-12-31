"""Streamlit dashboard. Run with: streamlit run app.py"""
import matplotlib.pyplot as plt
import streamlit as st

import charts
from charts import label
from filters import apply_filters, column_types, load_data

st.set_page_config(page_title="Hotel Booking Dashboard", page_icon="🏨", layout="wide")


@st.cache_data(show_spinner="Loading and cleaning data...")
def get_data():
    return load_data()


df, report = get_data()
dates, nums, cats = column_types(df)


def pick(options, preferred, skip=()):
    """Index of the preferred column, else the first usable one."""
    if preferred in options:
        return options.index(preferred)
    return next((i for i, c in enumerate(options) if c not in skip), 0)


# Columns suited to grouping (not thousands of unique values)
groups = [c for c in cats if 1 < df[c].nunique() <= 200] or cats

# ---------- Sidebar filters ----------
st.sidebar.header("Filters")
if "reset" not in st.session_state:
    st.session_state.reset = 0
if st.sidebar.button("Reset all filters", width="stretch"):
    st.session_state.reset += 1
k = st.session_state.reset  # new keys put every widget back to its default

params = {}
date_col = ("arrival_date" if "arrival_date" in dates else dates[0]) if dates else None
if date_col:
    lo, hi = df[date_col].min().date(), df[date_col].max().date()
    params["date_col"] = date_col
    params["date_range"] = st.sidebar.date_input(label(date_col) + " range", (lo, hi), lo, hi, key=f"date{k}")

cat_col = st.sidebar.selectbox("Category column", groups, pick(groups, "hotel"), format_func=label, key=f"cc{k}")
params["cat_col"] = cat_col
params["cat_values"] = st.sidebar.multiselect(f"{label(cat_col)} (empty = all)",
                                              sorted(df[cat_col].unique()), key=f"cv{k}_{cat_col}")

multi_col = st.sidebar.selectbox("Multi-select column", groups, pick(groups, "market_segment"),
                                 format_func=label, key=f"mc{k}")
params["multi_col"] = multi_col
params["multi_values"] = st.sidebar.multiselect(f"Pick {label(multi_col).lower()} values",
                                                sorted(df[multi_col].unique()), key=f"mv{k}_{multi_col}")

num_col = st.sidebar.selectbox("Numerical column", nums, pick(nums, "adr"), format_func=label, key=f"nc{k}")
lo, hi = float(df[num_col].min()), float(df[num_col].max())
params["num_col"] = num_col
params["num_range"] = st.sidebar.slider(f"{label(num_col)} range", lo, hi, (lo, hi), key=f"nr{k}_{num_col}")

params["search"] = st.sidebar.text_input("Search text (e.g. PRT, Resort, Online)", key=f"q{k}")

data = apply_filters(df, **params)

# ---------- Header and KPI cards ----------
st.title("Hotel Booking Demand Dashboard")
st.write("Explore bookings at a city hotel and a resort hotel in Portugal: who books, when they "
         "arrive, what they pay and how often they cancel. Use the sidebar to filter every chart.")

if data.empty:
    st.warning("No rows match these filters. Widen a range or press 'Reset all filters'.")
    st.stop()

main = "adr" if "adr" in nums else nums[0]
second = "lead_time" if "lead_time" in nums else nums[-1]
cards = [("Total records", f"{len(data):,}"),
         (f"Average {label(main).lower()}", f"{data[main].mean():,.1f}"),
         (f"Average {label(second).lower()}", f"{data[second].mean():,.1f}"),
         (f"Highest {label(main).lower()}", f"{data[main].max():,.1f}"),
         (f"Lowest {label(main).lower()}", f"{data[main].min():,.1f}")]
if "is_canceled" in data:
    cards.append(("Cancellation rate", f"{data['is_canceled'].mean():.1%}"))
for row in (cards[:3], cards[3:]):
    for col, (name, value) in zip(st.columns(3), row):
        col.metric(name, value, border=True)


def show(column, fig):
    column.pyplot(fig, width="stretch")
    plt.close(fig)


def choose(column, text, options, preferred, key):
    return column.selectbox(text, options, pick(options, preferred), format_func=label, key=key)


overview, trends, relations, table = st.tabs(["Overview", "Trends", "Distributions and relationships", "Data"])

with overview:
    a, b = st.columns(2)
    cat = choose(a, "Category to compare", groups, "market_segment", "g1")
    num = choose(b, "Measure", nums, main, "g2")
    a, b = st.columns(2)
    show(a, charts.pie(data, cat))                    # 1
    show(b, charts.bar(data, cat, num))               # 4
    a, b = st.columns(2)
    split = "booking_status" if "booking_status" in groups else groups[0]
    show(a, charts.count(data, cat, split))           # 9
    show(b, charts.bubble(data, cat, second, main))   # bonus

with trends:
    if date_col:
        a, b = st.columns(2)
        show(a, charts.line(data, date_col, main))    # 3
        area_cat = "hotel" if "hotel" in groups else groups[0]
        show(b, charts.area(data, date_col, area_cat))  # 8
    else:
        st.info("This dataset has no date column, so trend charts are not available.")

with relations:
    a, b, c = st.columns(3)
    x = choose(a, "Number (X)", nums, second, "r1")
    y = choose(b, "Number (Y)", nums, main, "r2")
    grp = choose(c, "Group by", groups, "hotel", "r3")
    a, b = st.columns(2)
    show(a, charts.histogram(data, x))                # 2
    show(b, charts.scatter(data, x, y, grp))          # 5
    a, b = st.columns(2)
    show(a, charts.box(data, grp, y))                 # 6
    show(b, charts.violin(data, grp, y))              # 10
    chosen = st.multiselect("Columns in heatmap", nums, nums[:12], format_func=label)
    if len(chosen) >= 2:
        show(st, charts.heatmap(data, chosen))        # 7

with table:
    st.dataframe(data.head(1000), width="stretch")
    st.caption("Showing the first 1,000 filtered rows.")
    st.subheader("Cleaning summary")
    st.table({"Step": list(report), "Value": [f"{v:,}" for v in report.values()]})
