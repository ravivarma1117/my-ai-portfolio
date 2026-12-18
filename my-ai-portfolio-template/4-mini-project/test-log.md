# Test Log

Tests were **not executed** because the requested refactor explicitly says not to run the tests or app. The table records pass/fail as "Not executed" rather than inventing results.

| ID | Test input / edge case | Expected | Pass / fail |
|---|---|---|---|
| 01 | Delivered on promised date | Delay 0 | Not executed |
| 02 | Delivered early | Delay 0 | Not executed |
| 03 | Delivered 3 days late | Delay 3 | Not executed |
| 04 | Undelivered 5 days past promise | Undelivered, delay 5 | Not executed |
| 05 | Undelivered before promise | Delay 0 | Not executed |
| 06 | Invalid promised date | Delay 0 | Not executed |
| 07 | Apologetic customer message | Accepted | Not executed |
| 08 | Defensive customer message | Rejected | Not executed |
| 09 | Valid Groq classification JSON | Parsed correctly | Not executed |
| 10 | Invalid/unknown Groq classification JSON | Rejected clearly | Not executed |

## Command intended for a user to run

```bash
python -m unittest discover -s tests -p "test_*.py"
```

## Prompt change and re-test

One customer prompt change was applied: the version in `prompts/customer_message.txt` explicitly requires an apologetic, customer-facing update and safe wording. A before/after automated re-test was **not run**, as required by this task, so whether the change helped cannot be reported honestly beyond "not evaluated." The log must be updated from actual executions before marking pass/fail.
