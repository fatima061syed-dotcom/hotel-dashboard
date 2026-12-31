# Hotel Booking Demand Dashboard

Interactive Streamlit dashboard. Course: Exploratory Data Analysis (Instructor: Ali Hassan Sherazi).

## Install and run
    pip install -r requirements.txt
    streamlit run app.py

## Dataset
- File: `data/hotels.csv` (119,390 rows, 32 columns)
- Downloaded from TidyTuesday: https://github.com/rfordatascience/tidytuesday/tree/master/data/2020/2020-02-11
- Original source: Antonio, N., Almeida, A., Nunes, L. (2019). "Hotel booking demand datasets", Data in Brief 22, 41-49. https://doi.org/10.1016/j.dib.2018.11.126
- License: CC BY 4.0

## Cleaning
- Removed 31,994 exact duplicate rows. The data has no booking ID, so we assume identical rows are duplicates.
- Missing `agent`/`company` set to "None"; missing `children` set to the median; missing `country` set to "Unknown".
- Built `arrival_date` from year, month and day columns.
- Removed 166 bookings with zero guests and 2 invalid room rates (negative or above 1000).
- Added `booking_status`, `total_nights`, `total_guests`.
- Result: 87,228 rows.

## Main insights (cleaned data, July 2015 to August 2017)
1. 27.5% of bookings were canceled: City Hotel 30.1%, Resort Hotel 23.5%.
2. Longer lead time goes with more cancellations: 8.4% for 0-7 days, 39.7% above 180 days.
3. The average daily rate peaks in August (151.1) and is lowest in January (70.2).
4. Online travel agents bring 59.1% of bookings and cancel more often (35.4%) than direct bookings (14.7%).
5. Portugal (31.4%), the United Kingdom (11.9%) and France (10.1%) are the largest guest markets.

## Using another dataset
Replace the CSV in `data/`. Filters and chart selectors detect numerical, categorical and `*_date` columns.
The page title and description in `app.py` are specific to hotels.
