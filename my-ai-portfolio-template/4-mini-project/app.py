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
