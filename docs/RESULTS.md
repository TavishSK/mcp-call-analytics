# Project G — Ten-Question Evaluation Results

## Evaluation details

- Model: `qwen2.5:3b`
- Ollama version: `0.20.7`
- MCP SDK version: `2.4.1`
- Transport: `STDIO`
- Evaluation generated at: `2026-12-30T08:34:34.666400+00:00`
- Questions evaluated: **10**
- Questions with successful MCP tool calls: **10/10**

## Database and independent verification

- Fictional calls in SQLite: **360**
- Event records in SQLite: **1309**
- Independent SQL comparisons: **56**
- Failed comparisons: **0**
- Verification status: **PASS**

The verification script independently queries the SQLite database in read-only mode. It compares the stored MCP arguments and structured results against independently calculated funnel counts, drop-offs, event timelines, durations and ordered call records.

Run the verification again with:

```bash
python scripts/verify_questionnaire.py
```

## Question-by-question results

The assistant answers below are preserved from the raw evaluation. Correctness marks are a separate manual assessment of the answer text; successful tool execution alone does not establish that the model interpreted the returned data correctly.

### Q1. How many calls reached each stage in campaign_alpha during December 2026? Include the drop-offs between stages.

- Tool called: `get_funnel`
- Arguments: `{"campaign": "campaign_alpha", "end_date": "2026-12-31", "start_date": "2026-12-01"}`
- MCP outcome: **success**
- Manual answer assessment: **Correct**

**Structured MCP result, independently verified:**

- Total calls: **180**
- Stage counts:
  - call_answered: 174
  - greeting_played: 140
  - intent_captured: 90
  - payment_promise: 50
  - transferred: 19
- Drop-offs:
  - all_calls → call_answered: 6
  - call_answered → greeting_played: 34
  - greeting_played → intent_captured: 50
  - intent_captured → payment_promise: 40
  - payment_promise → transferred: 31
- Calls with no events: **6**

**Assistant answer:**

```text
In campaign_alpha during December 2026:

- **Call Answered**: 174 calls reached this stage.
- **Greeting Played**: 140 calls reached this stage.
- **Intent Captured**: 90 calls reached this stage.
- **Payment Promise**: 50 calls reached this stage.
- **Transferred**: 19 calls reached this stage.

**Drop-offs between stages are as follows:**
- From all_calls to call_answered: 6 calls dropped off.
- From call_answered to greeting_played: 34 calls dropped off.
- From greeting_played to intent_captured: 50 calls dropped off.
- From intent_captured to payment_promise: 40 calls dropped off.
- From payment_promise to transferred: 31 calls dropped off.

There were 6 calls with no recorded events.
```

**Assessment notes:** All five stage counts, all five drop-off counts and the six calls with no events are accurately reported.

### Q2. Show the funnel performance for campaign_beta during December 2026, including the number of calls reaching each stage and the drop-offs.

- Tool called: `get_funnel`
- Arguments: `{"campaign": "campaign_beta", "end_date": "2026-12-31", "start_date": "2026-12-01"}`
- MCP outcome: **success**
- Manual answer assessment: **Correct**

**Structured MCP result, independently verified:**

- Total calls: **180**
- Stage counts:
  - call_answered: 174
  - greeting_played: 134
  - intent_captured: 90
  - payment_promise: 46
  - transferred: 17
- Drop-offs:
  - all_calls → call_answered: 6
  - call_answered → greeting_played: 40
  - greeting_played → intent_captured: 44
  - intent_captured → payment_promise: 44
  - payment_promise → transferred: 29
- Calls with no events: **6**

**Assistant answer:**

```text
For campaign_beta during December 2026 (from 2026-12-01 to 2026-12-31 UTC):

- **Total Calls**: 180
- **Calls Reaching Each Stage**:
  - Call Answered: 174 calls
  - Greeting Played: 134 calls
  - Intent Captured: 90 calls
  - Payment Promise: 46 calls
  - Transferred: 17 calls

- **Drop-offs Across Stages**:
  - From All Calls to Call Answered: 6 calls dropped
  - From Call Answered to Greeting Played: 40 calls dropped
  - From Greeting Played to Intent Captured: 44 calls dropped
  - From Intent Captured to Payment Promise: 44 calls dropped
  - From Payment Promise to Transferred: 29 calls dropped

- **No Events Recorded**: 6 calls had no recorded events.
```

**Assessment notes:** The funnel counts, drop-offs and no_events count match the independently verified database results.

### Q3. Show the complete event timeline for CALL-0013, including the time gap between consecutive events.

- Tool called: `get_call_timeline`
- Arguments: `{"call_id": "CALL-0013"}`
- MCP outcome: **success**
- Manual answer assessment: **Correct**

**Structured MCP result, independently verified:**

- Call: `CALL-0013`; duration: 121 seconds.
- Event count: **5**

| Event | Timestamp (UTC) | Gap (seconds) |
|---|---|---:|
| call_answered | 2026-12-22T14:50:06Z | — |
| greeting_played | 2026-12-22T14:50:17Z | 11 |
| intent_captured | 2026-12-22T14:51:03Z | 46 |
| intent_captured | 2026-12-22T14:51:03Z | 0 |
| hangup | 2026-12-22T14:51:13Z | 10 |

**Assistant answer:**

```text
Here is the complete event timeline for CALL-0013, including the time gap between consecutive events:

- **Event Type:** call_answered
  - Occurred At: 2026-12-22T14:50:06Z
  - Gap Seconds: None (first event)

- **Event Type:** greeting_played
  - Occurred At: 2026-12-22T14:50:17Z
  - Gap Seconds: 11

- **Event Type:** intent_captured
  - Occurred At: 2026-12-22T14:51:03Z
  - Gap Seconds: 46

- **Event Type:** intent_captured (Duplicate)
  - Occurred At: 2026-12-22T14:51:03Z
  - Gap Seconds: 0

- **Event Type:** hangup
  - Occurred At: 2026-12-22T14:51:13Z
  - Gap Seconds: 10

The time gaps between consecutive events are as follows:
- From call_answered to greeting_played is 11 seconds.
- From greeting_played to intent_captured is 46 seconds.
- There was no gap after the first intent_captured event since it occurred at the same time as another one.
- The final gap from intent_captured to hangup is 10 seconds.
```

**Assessment notes:** All five events are included in chronological order, including the duplicate intent_captured event and its zero-second gap.

### Q4. Did CALL-0001 generate any events? Check its call history.

- Tool called: `get_call_timeline`
- Arguments: `{"call_id": "CALL-0001"}`
- MCP outcome: **success**
- Manual answer assessment: **Correct**

**Structured MCP result, independently verified:**

- Call: `CALL-0001`; duration: 412 seconds.
- Event count: **0**
- No events were recorded.

**Assistant answer:**

```text
Call CALL-0001 did not generate any events during its duration of 412 seconds. Here are all the recorded events for this call:

No Events
```

**Assessment notes:** The call exists, has a duration of 412 seconds and has zero recorded events.

### Q5. Where do most callers drop off in campaign_alpha? Rank all ending categories from highest to lowest.

- Tool called: `top_dropoffs`
- Arguments: `{"campaign": "campaign_alpha", "limit": 10}`
- MCP outcome: **success**
- Manual answer assessment: **Partially correct**

**Structured MCP result, independently verified:**

| Ending category | Calls |
|---|---:|
| greeting_played | 50 |
| intent_captured | 40 |
| call_answered | 34 |
| payment_promise | 31 |
| transferred | 19 |
| no_events | 6 |

**Assistant answer:**

```text
In campaign_alpha, the stages where callers most frequently drop off are ranked as follows from highest to lowest:

1. **greeting_played**: 50 calls ended here.
2. **intent_captured**: 40 calls ended here.
3. **call_answered**: 34 calls ended here.
4. **payment_promise**: 31 calls ended here.
5. **transferred**: 19 calls ended here.

There were no calls that did not end at any stage, indicated by the "no_events" category with 6 calls ending there.
```

**Assessment notes:** All six ending-category counts and their ranking are correct. However, the answer contradicts itself by saying there were no calls in the no_events category and then reporting six.

### Q6. What are the three most common ending stages in campaign_beta? Rank them by the number of calls.

- Tool called: `top_dropoffs`
- Arguments: `{"campaign": "campaign_beta", "limit": 3}`
- MCP outcome: **success**
- Manual answer assessment: **Correct**

**Structured MCP result, independently verified:**

| Ending category | Calls |
|---|---:|
| greeting_played | 44 |
| intent_captured | 44 |
| call_answered | 40 |

**Assistant answer:**

```text
In campaign_beta, the three most common ending stages are:
- Greeting Played: 44 calls ended here.
- Intent Captured: 44 calls ended here.
- Call Answered: 40 calls ended here.
```

**Assessment notes:** The three highest ending categories and their counts (44, 44 and 40) are correct.

### Q7. Find the five longest calls that reached intent_captured and lasted at least 200 seconds. Include their call IDs and durations.

- Tool called: `search_calls`
- Arguments: `{"limit": 5, "min_duration_seconds": 200, "stage": "intent_captured"}`
- MCP outcome: **success**
- Manual answer assessment: **Correct**

**Structured MCP result, independently verified:**

- Stage: `intent_captured`; minimum duration: 200 seconds.
- Returned rows: **5**

| Call ID | Campaign | Duration (seconds) | Agent note present |
|---|---|---:|---|
| CALL-0117 | campaign_alpha | 599 | Yes |
| CALL-0360 | campaign_beta | 597 | Yes |
| CALL-0029 | campaign_alpha | 595 | Yes |
| CALL-0256 | campaign_beta | 595 | Yes |
| CALL-0092 | campaign_beta | 591 | Yes |

**Assistant answer:**

```text
The five longest calls that reached the intent_captured stage and lasted at least 200 seconds are as follows:

- **CALL-0117** in campaign_alpha with a duration of 599 seconds.
- **CALL-0360** in campaign_beta with a duration of 597 seconds.
- **CALL-0029** in campaign_alpha with a duration of 595 seconds.
- **CALL-0256** in campaign_beta with a duration of 595 seconds.
- **CALL-0092** in campaign_beta with a duration of 591 seconds.

These calls are sorted by their durations from longest to shortest.
```

**Assessment notes:** The requested stage and 200-second threshold were used. All five call IDs and durations match SQLite.

### Q8. Find five calls that reached payment_promise and lasted at least 500 seconds. Show their call IDs and durations.

- Tool called: `search_calls`
- Arguments: `{"limit": 5, "min_duration_seconds": 500, "stage": "payment_promise"}`
- MCP outcome: **success**
- Manual answer assessment: **Correct**

**Structured MCP result, independently verified:**

- Stage: `payment_promise`; minimum duration: 500 seconds.
- Returned rows: **5**

| Call ID | Campaign | Duration (seconds) | Agent note present |
|---|---|---:|---|
| CALL-0117 | campaign_alpha | 599 | Yes |
| CALL-0360 | campaign_beta | 597 | Yes |
| CALL-0256 | campaign_beta | 595 | Yes |
| CALL-0092 | campaign_beta | 591 | Yes |
| CALL-0124 | campaign_beta | 591 | Yes |

**Assistant answer:**

```text
Here are five calls that reached the payment_promise stage and lasted at least 500 seconds:

- **CALL-0117** in campaign_alpha with a duration of 599 seconds.
- **CALL-0360** in campaign_beta with a duration of 597 seconds.
- **CALL-0256** in campaign_beta with a duration of 595 seconds.
- **CALL-0092** in campaign_beta with a duration of 591 seconds.
- **CALL-0124** in campaign_beta with a duration of 591 seconds.

All calls have been filtered based on the provided criteria.
```

**Assessment notes:** The requested stage and 500-second threshold were used. All five call IDs and durations match SQLite.

### Q9. Find the five longest transferred calls lasting at least 400 seconds. Show their call IDs and durations.

- Tool called: `search_calls`
- Arguments: `{"limit": 5, "min_duration_seconds": 400, "stage": "transferred"}`
- MCP outcome: **success**
- Manual answer assessment: **Partially correct**

**Structured MCP result, independently verified:**

- Stage: `transferred`; minimum duration: 400 seconds.
- Returned rows: **5**

| Call ID | Campaign | Duration (seconds) | Agent note present |
|---|---|---:|---|
| CALL-0256 | campaign_beta | 595 | Yes |
| CALL-0250 | campaign_beta | 535 | Yes |
| CALL-0027 | campaign_alpha | 511 | Yes |
| CALL-0349 | campaign_alpha | 509 | Yes |
| CALL-0342 | campaign_beta | 507 | Yes |

**Assistant answer:**

```text
The five longest transferred calls lasting at least 400 seconds are as follows:

- **CALL-0256** in campaign_beta with a duration of 595 seconds and no additional notes.
- **CALL-0250** in campaign_beta with a duration of 535 seconds and no additional notes.
- **CALL-0027** in campaign_alpha with a duration of 511 seconds and no additional notes.
- **CALL-0349** in campaign_alpha with a duration of 509 seconds and no additional notes.
- **CALL-0342** in campaign_beta with a duration of 507 seconds and no additional notes.

These calls are the longest transferred calls meeting your criteria.
```

**Assessment notes:** The transferred-call filter, 400-second threshold, five call IDs and durations are correct. However, the answer incorrectly says the calls have no additional notes. All five returned database records have non-empty agent_note values.

### Q10. Find the five longest calls that reached greeting_played. Show their call IDs and durations.

- Tool called: `search_calls`
- Arguments: `{"limit": 5, "min_duration_seconds": 0, "stage": "greeting_played"}`
- MCP outcome: **success**
- Manual answer assessment: **Correct**

**Structured MCP result, independently verified:**

- Stage: `greeting_played`; minimum duration: 0 seconds.
- Returned rows: **5**

| Call ID | Campaign | Duration (seconds) | Agent note present |
|---|---|---:|---|
| CALL-0117 | campaign_alpha | 599 | Yes |
| CALL-0360 | campaign_beta | 597 | Yes |
| CALL-0029 | campaign_alpha | 595 | Yes |
| CALL-0256 | campaign_beta | 595 | Yes |
| CALL-0092 | campaign_beta | 591 | Yes |

**Assistant answer:**

```text
The five longest calls that reached the stage of greeting_played are as follows:

- **CALL-0117** in campaign_alpha with a duration of 599 seconds.
- **CALL-0360** in campaign_beta with a duration of 597 seconds.
- **CALL-0029** in campaign_alpha with a duration of 595 seconds.
- **CALL-0256** in campaign_beta with a duration of 595 seconds.
- **CALL-0092** in campaign_beta with a duration of 591 seconds.

These calls are ordered from longest to shortest.
```

**Assessment notes:** The model correctly used a zero-second minimum because the question did not specify a duration threshold. All five call IDs and durations match SQLite.

## Overall assessment

- Fully correct answers: **8/10**
- Partially correct answers: **2/10**
- Completely incorrect answers: **0/10**
- Successful MCP executions: **10/10**
- Independent SQL checks passed: **56/56**

### Observations

1. Qwen correctly selected an available MCP tool for every question and used the required filters and result limits.
2. The previous uppercase-stage failure in Q9 was resolved. The corrected run used `transferred` and succeeded.
3. Q1 and Q3 now accurately describe the no-event count and include the duplicate timeline event.
4. Q10 correctly uses a zero-second minimum when the question does not specify a duration threshold.
5. Q5 still contains a contradictory statement about the `no_events` category.
6. Q9 adds an inaccurate statement that the returned calls have no additional notes, although all five have non-empty `agent_note` values.

## Reproduction

To rerun the ten questions using the local Ollama model and the MCP server:

```bash
PYTHONPATH=src python scripts/run_questions.py
```

Then independently verify the new raw results and rebuild this report:

```bash
python scripts/verify_questionnaire.py
python scripts/build_results_report.py
```

The raw model responses and structured MCP tool results are stored in `docs/questionnaire_raw_results.json`.
