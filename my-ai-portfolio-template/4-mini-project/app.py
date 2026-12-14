import os
import json
from datetime import date

import pandas as pd
import streamlit as st
from groq import Groq

st.set_page_config(page_title="Delivery Delay Dashboard", page_icon="📦", layout="wide")

REQUIRED = ["order_id", "city", "courier", "order_date",
            "promised_date", "delivered_date", "delay_reason"]
MODEL_DEFAULT = "llama-3.3-70b-versatile"
BUCKETS = ["Weather", "Traffic / Route", "Courier / Hub Operations",
           "Address / Customer Availability", "Inventory / Pickup", "Other"]


def groq_client():
    key = os.getenv("GROQ_API_KEY")
    try:
        key = key or st.secrets.get("GROQ_API_KEY")
    except Exception:
        pass
    return Groq(api_key=key) if key else None


def groq_text(client, prompt, model):
    result = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You assist a delivery operations team. Be polite, accurate, concise, and do not invent facts."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    return result.choices[0].message.content.strip()


def fallback_message(order_id, reason):
    reason = str(reason).strip()
    if not reason or reason.lower() in ("nan", "none"):
        reason = "an unexpected delivery issue"
    return (f"We're sorry your order {order_id} has been delayed due to "
            f"{reason.lower()}. Our delivery team is working to resolve this. "
            "Thank you for your patience.")


def customer_message(client, row, model):
    if client is None:
        return fallback_message(row["order_id"], row["delay_reason"])
    prompt = f"""Rewrite this internal delivery note as a polite customer update.
Maximum 60 words. Do not blame the customer, expose internal processes,
invent a delivery date, or guarantee a delivery time.
Order ID: {row['order_id']}
City: {row['city']}
Delay days: {row['delay_days']}
Internal note: {row['delay_reason']}
Return only the message."""
    try:
        answer = groq_text(client, prompt, model)
        return " ".join(answer.split()[:60])
    except Exception:
        return fallback_message(row["order_id"], row["delay_reason"])


def classify_reasons(client, reasons, model):
    prompt = f"""Classify every internal delivery note into exactly one of these buckets:
{json.dumps(BUCKETS)}
Return ONLY valid JSON in this format:
{{"classifications":[{{"reason":"original note","bucket":"allowed bucket"}}]}}
Preserve each reason exactly. Do not add explanations.
Notes: {json.dumps(reasons, ensure_ascii=False)}"""
    raw = groq_text(client, prompt, model)
    raw = raw.replace("```json", "").replace("```", "").strip()
    parsed = json.loads(raw)
    output = {}
    for item in parsed.get("classifications", []):
        reason = str(item.get("reason", ""))
        bucket = item.get("bucket", "Other")
        output[reason] = bucket if bucket in BUCKETS else "Other"
    return output


def analyse(df):
    out = df.copy()
    for col in ["order_id", "city", "courier", "delay_reason"]:
        out[col] = out[col].fillna("").astype(str).str.strip()
    for col in ["order_date", "promised_date", "delivered_date"]:
        out[col] = pd.to_datetime(out[col], errors="coerce")

    today = pd.Timestamp(date.today())
    actual_date = out["delivered_date"].fillna(today)
    days = (actual_date.dt.normalize() - out["promised_date"].dt.normalize()).dt.days
    out["delay_days"] = days.fillna(0).clip(lower=0).astype(int)
    out["delivery_status"] = out["delivered_date"].isna().map(
        {True: "Undelivered", False: "Delivered"})
    out["is_delayed"] = out["delay_days"] > 0
    return out


def group_summary(df, column):
    result = df.groupby(column, dropna=False).agg(
        total_orders=("order_id", "count"),
        delayed_orders=("is_delayed", "sum"),
        average_delay_days=("delay_days", "mean"),
    ).reset_index()
    result["delay_rate_pct"] = (
        result["delayed_orders"] / result["total_orders"] * 100
    ).round(1)
    result["average_delay_days"] = result["average_delay_days"].round(1)
    return result.sort_values(["delay_rate_pct", "delayed_orders"], ascending=False)


st.title("📦 Delivery Delay Intelligence")
st.write("Upload an orders CSV to analyse delivery performance and prepare customer updates.")

uploaded = st.file_uploader("Upload orders CSV", type=["csv"])
if uploaded is None:
    st.info("Upload a CSV file to get started.")
    st.stop()

try:
    source = pd.read_csv(uploaded)
except pd.errors.EmptyDataError:
    st.error("The uploaded CSV is empty. Please choose a file containing order data.")
    st.stop()
except Exception as exc:
    st.error(f"Unable to read the CSV: {exc}")
    st.stop()

if source.empty:
    st.error("The CSV contains no data rows.")
    st.stop()

missing = [col for col in REQUIRED if col not in source.columns]
if missing:
    st.error("Wrong file format. Missing required columns: " + ", ".join(missing))
    st.caption("Required columns: " + ", ".join(REQUIRED))
    st.stop()

st.success(f"Uploaded {len(source):,} order records.")
st.subheader("CSV preview")
st.dataframe(source.head(20), use_container_width=True)

bad_dates = {
    col: int(pd.to_datetime(source[col], errors="coerce").isna().sum())
    for col in ["order_date", "promised_date"]
}
for col, count in bad_dates.items():
    if count:
        st.warning(f"{count} row(s) have missing or invalid {col} values.")

if source["promised_date"].notna().sum() == 0:
    st.error("No valid promised_date values were found. Delay analysis cannot continue.")
    st.stop()

df = analyse(source)
client = groq_client()

with st.sidebar:
    st.header("Groq API")
    model = st.text_input("Model name", value=MODEL_DEFAULT)
    st.caption("Set GROQ_API_KEY as an environment variable or in .streamlit/secrets.toml.")
    if st.button("Clear generated results"):
        st.session_state.pop("messages", None)
        st.session_state.pop("reason_json", None)
        st.rerun()

if client is None:
    st.warning("GROQ_API_KEY is not configured. Analytics still work; messages use a built-in fallback.")

total = len(df)
delayed = int(df["is_delayed"].sum())
rate = delayed / total * 100 if total else 0
avg = df.loc[df["is_delayed"], "delay_days"].mean()
avg = 0 if pd.isna(avg) else avg

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total orders", total)
c2.metric("Delayed orders", delayed)
c3.metric("Delay rate", f"{rate:.1f}%")
c4.metric("Average delay", f"{avg:.1f} days")

st.subheader("Delay analysis")
st.caption("For delivered orders, delay is actual minus promised date. For undelivered orders, today's date is used; only overdue days count.")
couriers = group_summary(df, "courier")
cities = group_summary(df, "city")

a, b = st.columns(2)
with a:
    st.markdown("**Delay rate per courier**")
    st.dataframe(couriers, use_container_width=True, hide_index=True)
with b:
    st.markdown("**Delay rate per city**")
    st.dataframe(cities, use_container_width=True, hide_index=True)

st.subheader("Courier delay dashboard")
if not couriers.empty:
    st.bar_chart(couriers.set_index("courier")[["delayed_orders"]])
    top = couriers.iloc[0]
    st.write(f"Highest courier delay rate: **{top['courier']}** "
             f"({top['delay_rate_pct']:.1f}%, {int(top['delayed_orders'])} delayed orders).")
if not cities.empty:
    top_city = cities.iloc[0]
    st.write(f"Highest city delay rate: **{top_city['city']}** "
             f"({top_city['delay_rate_pct']:.1f}%, {int(top_city['delayed_orders'])} delayed orders).")

st.subheader("AI classification of delay reasons")
reasons = sorted(set(
    x for x in df["delay_reason"].tolist()
    if x and x.lower() not in {"no delay", "delivered within sla"}
))
if st.button("Classify reasons with Groq", disabled=(client is None or not reasons)):
    try:
        with st.spinner("Classifying delay notes..."):
            st.session_state["reason_json"] = classify_reasons(client, reasons, model)
        st.success("Classification complete.")
    except Exception as exc:
        st.error(f"Groq classification failed: {exc}")

if "reason_json" in st.session_state:
    st.json({"classifications": [
        {"reason": reason, "bucket": bucket}
        for reason, bucket in st.session_state["reason_json"].items()
    ]})
else:
    st.info("Click the classification button to produce standard-bucket JSON using Groq.")

st.subheader("Customer-friendly message generation")
st.write("Generate a message for every order. Each message is limited to 60 words.")
if st.button("Generate customer messages", type="primary"):
    output_messages = []
    progress = st.progress(0)
    for i, (_, row) in enumerate(df.iterrows(), start=1):
        output_messages.append(customer_message(client, row, model))
        progress.progress(i / len(df))
    result = df[["order_id", "city", "courier", "delivery_status",
                 "delay_days", "delay_reason"]].copy()
    result["customer_message"] = output_messages
    st.session_state["messages"] = result
    st.success("Customer messages generated.")

if "messages" in st.session_state:
    messages = st.session_state["messages"]
    st.markdown("**Message preview per order**")
    chosen = st.selectbox("Select order ID", messages["order_id"].tolist())
    preview = messages.loc[messages["order_id"] == chosen, "customer_message"].iloc[0]
    st.text_area("Customer message (max 60 words)", value=preview, height=110)
    st.markdown("**Bulk message export preview**")
    st.dataframe(messages, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Export messages as CSV",
        data=messages.to_csv(index=False).encode("utf-8-sig"),
        file_name="customer_messages.csv",
        mime="text/csv",
    )

with st.expander("View order-level delay calculations"):
    st.dataframe(df[["order_id", "city", "courier", "order_date",
                     "promised_date", "delivered_date", "delivery_status",
                     "delay_days", "is_delayed", "delay_reason"]],
                 use_container_width=True, hide_index=True)

st.caption("Review all customer messages before bulk sending. This app prepares messages but does not send them.")
