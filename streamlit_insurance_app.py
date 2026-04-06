import streamlit as st
import pandas as pd
import altair as alt
from pyathena import connect
import os
import json
from pathlib import Path

CREDS_FILE = Path.home() / ".streamlit_aws_creds.json"

def _load_local_aws_creds():
    if not CREDS_FILE.exists():
        return False
    try:
        data = json.loads(CREDS_FILE.read_text())
    except Exception:
        return False
    # Only set env vars if not already set in environment
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_DEFAULT_REGION"):
        v = data.get(k)
        if v and os.environ.get(k) is None:
            os.environ[k] = v
    return True


_load_local_aws_creds()



MANUAL_AWS_CREDS = {
    "AWS_ACCESS_KEY_ID": "",
    "AWS_SECRET_ACCESS_KEY": "",
    "AWS_SESSION_TOKEN": "",
    "AWS_DEFAULT_REGION": "us-east-1",
}

def _apply_manual_creds():
    # Only apply if both Access Key and Secret are provided (non-empty)
    ak = MANUAL_AWS_CREDS.get("AWS_ACCESS_KEY_ID")
    sk = MANUAL_AWS_CREDS.get("AWS_SECRET_ACCESS_KEY")
    if ak and sk:
        for k, v in MANUAL_AWS_CREDS.items():
            if v:
                os.environ.setdefault(k, v)

# Apply manual creds if present
_apply_manual_creds()
# ---------------------------------------------------------------------------

st.set_page_config(page_title="Insurance Data Explorer", layout="wide")

# Athena configuration
ATHENA_REGION = "us-east-1"
ATHENA_DATABASE = "insurance_db"
ATHENA_TABLE = "insurance"
ATHENA_S3_OUTPUT = "s3://cloud-computing-data-warehouse-medical-cost/athena-results/"

@st.cache_data
def load_data_from_athena():
    """Query data from Athena using PyAthena."""
    try:
        conn = connect(
            region_name=ATHENA_REGION,
            s3_staging_dir=ATHENA_S3_OUTPUT,
            database=ATHENA_DATABASE,
            work_group='primary'
        )
        query = f"SELECT * FROM {ATHENA_TABLE}"
        df = pd.read_sql(query, conn)
        return df
    except Exception:
        return None


@st.cache_data
def load_data():
    local_path = os.path.join(os.getcwd(), 'insurance.csv')
    if os.path.exists(local_path):
        try:
            return pd.read_csv(local_path)
        except Exception:
            pass
    return load_data_from_athena()

@st.cache_data
def clean_df(df: pd.DataFrame):
    
    df = df.copy()
    for c in df.select_dtypes(include=["object"]).columns:
        df[c] = df[c].astype(str).str.strip()
    df = df.drop_duplicates()
    return df


def sidebar_controls(df):
    st.sidebar.header("Filters & Options")
    # Region filter
    regions = ["All"] + sorted(df["region"].unique().tolist())
    region = st.sidebar.selectbox("Region", regions, index=0)

    # Smoker filter
    smoker_opts = ["All"] + sorted(df["smoker"].unique().tolist())
    smoker = st.sidebar.selectbox("Smoker", smoker_opts, index=0)

    # Age range
    min_age, max_age = int(df["age"].min()), int(df["age"].max())
    age_range = st.sidebar.slider("Age range", min_age, max_age, (min_age, max_age))

    # BMI range
    min_bmi, max_bmi = float(df["bmi"].min()), float(df["bmi"].max())
    bmi_range = st.sidebar.slider("BMI range", float(min_bmi), float(max_bmi), (float(min_bmi), float(max_bmi)))

    # Numeric threshold for high charges
    high_charges = st.sidebar.number_input("Highlight charges >", value=float(df["charges"].quantile(0.9)))

    return {
        "region": region,
        "smoker": smoker,
        "age_range": age_range,
        "bmi_range": bmi_range,
        "high_charges": high_charges,
    }


def apply_filters(df: pd.DataFrame, opts: dict):
    df2 = df.copy()
    if opts["region"] != "All":
        df2 = df2[df2["region"] == opts["region"]]
    if opts["smoker"] != "All":
        df2 = df2[df2["smoker"] == opts["smoker"]]
    age_min, age_max = opts["age_range"]
    df2 = df2[(df2["age"] >= age_min) & (df2["age"] <= age_max)]
    bmi_min, bmi_max = opts["bmi_range"]
    df2 = df2[(df2["bmi"] >= bmi_min) & (df2["bmi"] <= bmi_max)]
    return df2


def main():
    st.title("Insurance Dataset Explorer")
    st.markdown("Interactive exploration of medical insurance data: demographics, BMI, smoking status, and charges.")

    df = load_data()
    if df is None:
        st.error("Unable to load data. Ensure `insurance.csv` exists or valid AWS credentials are configured.")
        return

    # Clean data
    df_clean = clean_df(df)

    # Show basic stats
    total_rows = len(df_clean)
    total_duplicates = df.shape[0] - total_rows
    cols = df_clean.columns.tolist()

    c1, c2, c3 = st.columns(3)
    c1.metric("Rows (from Athena)", total_rows)
    c2.metric("Columns", len(cols))
    c3.metric("Duplicates removed", total_duplicates)

    # Sidebar filters
    opts = sidebar_controls(df_clean)
    df_filtered = apply_filters(df_clean, opts)

    # Top-level charts
    st.header("Overview")
    r1, r2 = st.columns((2, 1))

    # Histogram for charges
    with r1:
        st.subheader("Charges distribution")
        charges_hist = alt.Chart(df_filtered).mark_bar().encode(
            alt.X("charges", bin=alt.Bin(maxbins=60)),
            y='count()'
        ).properties(height=300)
        st.altair_chart(charges_hist, use_container_width=True)

    with r2:
        st.subheader("Categorical breakdowns")
        # region counts
        region_counts = df_clean["region"].value_counts().reset_index()
        region_counts.columns = ["region", "count"]
        bar = alt.Chart(region_counts).mark_bar().encode(x="region", y="count")
        st.altair_chart(bar, use_container_width=True)

    # Detailed analysis
    st.header("Detailed Analysis")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Age vs Charges")
        sc = alt.Chart(df_filtered).mark_circle(size=60).encode(
            x='age', y='charges', color='smoker', tooltip=['age','sex','bmi','smoker','charges']
        ).interactive()
        st.altair_chart(sc, use_container_width=True)

        st.subheader("BMI distribution")
        bmi_hist = alt.Chart(df_filtered).mark_bar().encode(
            alt.X('bmi', bin=alt.Bin(maxbins=40)), y='count()'
        )
        st.altair_chart(bmi_hist, use_container_width=True)

    with col2:
        st.subheader("Charges by Smoker")
        box = alt.Chart(df_filtered).mark_boxplot().encode(
            x='smoker', y='charges'
        )
        st.altair_chart(box, use_container_width=True)

        st.subheader("Top High Charges")
        topn = st.number_input('Top N', min_value=1, max_value=100, value=10)
        top_charges = df_filtered.sort_values('charges', ascending=False).head(topn)
        st.dataframe(top_charges)

    # Data download
    st.header("Export")
    st.markdown("Download the filtered dataset for further use.")
    csv = df_filtered.to_csv(index=False).encode('utf-8')
    st.download_button("Download CSV", data=csv, file_name='insurance_filtered.csv', mime='text/csv')

    st.sidebar.markdown("---")
    if st.sidebar.button("Show raw data (first 200 rows)"):
        st.subheader("Raw data (preview)")
        st.dataframe(df_clean.head(200))


if __name__ == '__main__':
    main()
