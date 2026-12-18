# Delivery Delay Intelligence

A Streamlit application for pandas-based delivery-delay analysis and Groq-assisted
customer/courier insights.

## Live app

Streamlit Community Cloud link: https://my-ai-portfolio-vqcurfjogjscj6appcpabk.streamlit.app/

## Run locally

1. Create an environment and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and set `GROQ_API_KEY`, or configure
   `GROQ_API_KEY` in Streamlit secrets.
3. Start the app:
   ```bash
   streamlit run app.py
   ```

Do not commit `.env` or any API key.

## Required CSV columns

`order_id,city,courier,order_date,promised_date,delivered_date,delay_reason`

The repository sample is [data/orders.csv](data/orders.csv). It contains
synthetic/anonymized order identifiers and locations for demonstration; no real
personal, address, or confidential data is included.

## Problem and dataset source

The app supports delivery operations teams that need to calculate overdue days,
compare courier/city delay rates, summarize delay reasons, and draft safe
customer updates. The dataset source is the provided sample CSV in `data/`;
no external dataset source was supplied.

## AI workflow and prompts

The app sends only the columns and rows needed for the selected prompt:

- Customer-message prompts receive order ID, delay days, and internal note only.
- Classification prompts receive unique delay reasons only.
- Counts, totals, averages, grouping, filtering, and delay calculations are
  performed with pandas, never by the LLM.

Prompt templates are in [prompts/customer_message.txt](prompts/customer_message.txt)
and [prompts/classify_reasons.txt](prompts/classify_reasons.txt).

Groq API errors, invalid JSON/classification output, empty uploads, and empty
results are surfaced in the Streamlit UI. AI message output is checked for
apology, defensive tone, and 60-word limit; unsafe/unavailable output uses a
safe built-in fallback.

## Model

Default model: `openai/gpt-oss-120b`. The model name can be changed in the app
sidebar.

## Testing

The test suite is in [tests/test_app.py](tests/test_app.py) and covers ten
cases, including delivered-early and still-undelivered orders. Because this
refactor requested that tests and app not be run, [test-log.md](test-log.md)
records all results as not executed, with no invented pass/fail claims.

## Responsible AI checks

- No customer names or addresses are accepted or included in the sample dataset.
- Prompts prohibit blame, invented dates, guarantees, and internal-process
  exposure.
- Customer text is reviewed for apologetic tone and defensive wording.
- The app prepares messages only; it does not send bulk messages.
- Human review remains required before customer communication.
- Outputs should be checked for bias or unfair courier/location framing.
- API keys must come from environment/`.env` or Streamlit secrets; `.env` is
  ignored and `.env.example` contains no secret.

## Improvement and re-test

One customer prompt change was made: the template now explicitly requires an
apologetic customer-facing update and safe wording. The before/after re-test was
not run per instruction, so improvement is **not evaluated**, not claimed.
