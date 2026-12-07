# Data Dictionary

Source: *Administrative Request and Document Routing Survey (Responses)*, sheet
`Form Responses 1`, 31 rows x 24 columns. `mining.COLUMN_MAP` renames the long form
headers to the short names below (matched by keywords in the question text).

## Eligibility

| Short name | Original question | Values |
|---|---|---|
| `timestamp` | Timestamp | datetime |
| `consent` | Do you voluntarily agree to participate? | Yes, I agree (all 31) |
| `is_student` | Are you currently an ADSSU student? | Yes / No |
| `prior_request` | Have you previously requested an administrative service or document? | Yes / No |

Analysis keeps rows where `is_student` = Yes and `prior_request` = Yes (27 rows).

## Respondent profile

| Short name | Original question | Values |
|---|---|---|
| `year_level` | Current year level | First Year ... Fourth Year, Graduate |
| `college` | College or department | CCIS, CEIT, CA, CTE, CAS (free-text answers standardized) |
| `frequency` | How often do you request services? | Once, 2-3 times, 4-5 times, More than 5 times |

## The request

| Short name | Original question | Values |
|---|---|---|
| `service_type` | Type of service or document requested | Certificate of Enrollment, Certificate of Grades, Clearance, Transcript of Records, Good Moral Certificate, Approval or authorization, Other |
| `office` | Office approached | Registrar's Office, College or Department Office, Student Affairs Office, Accounting or Finance Office, Other administrative office |
| `submission` | How the request was submitted | Personally visited, Email, Online form, Through another person |
| `referred` | Referred to another office? | Yes / No / Not sure |
| `offices_visited` | Offices visited or contacted | 1, 2, 3, 4 or more |
| `requirements_clarity` | Requirements clearly explained? | Unclear, Neutral, Clear, Very clear |
| `extra_docs` | Needed additional documents after first submission? | Yes / No / Not sure |

## Time, delays, and outcome

| Short name | Original question | Values |
|---|---|---|
| `processing_time` | Time to process the request | Same day, 1-3 days, 4-7 days, 1-2 weeks, More than 2 weeks |
| `first_response` | Wait before first response | Same day, 1-3 days, 4-7 days, More than 7 days |
| `delays` | Experienced delays? | Yes / Sometimes / No / Not sure |
| `delay_reason` | Main reason for delay | Staff or office availability, Waiting for approval or signature, Incomplete requirements, Not informed about the reason, High number of requests, Transfer between offices, No delay experienced |
| `status_updates` | Received status updates? | Never, Rarely, Sometimes, Always |
| `request_status` | Current status of request | Completed, Still pending, Not completed, Rejected |
| `challenges` | Challenges experienced (select all) | Multi-select: Long waiting time, Difficulty contacting the office, Being referred to multiple offices, Lack of updates about request status, Incomplete or missing documents, Unclear requirements, No challenges encountered |
| `experience` | Overall experience description | Smooth, Delayed, Difficult, Uncompleted (with a sentence after the dash) |

## Ratings (1 = lowest, 5 = highest)

| Short name | Original question |
|---|---|
| `ease` | How easy was submitting and following up on the request? |
| `helpfulness` | How helpful were the staff? |

## Derived columns (created by the dashboard)

| Column | Definition |
|---|---|
| `<scale>_level` | 0-based position on an ordered answer scale. For `processing_time_level` and `first_response_level`, higher = slower. For `requirements_clarity_level` and `status_updates_level`, higher = better. |
| `experience_short` | First word of `experience` (Smooth, Delayed, Difficult, Uncompleted) |
| `referred_flag`, `extra_docs_flag` | 1 = Yes, 0 = No, blank = Not sure |
| `delayed_flag` | 1 = Yes or Sometimes, 0 = No, blank = Not sure |
| `multi_office` | 1 if 2 or more offices visited |
| `slow_processing` | 1 if processing took more than 3 days |
| `slow_first_response` | 1 if the first response took more than 3 days |
| `poor_updates` | 1 if updates were Never or Rarely received |
| `unclear_req` | 1 if requirements were rated Unclear |
| `unresolved` | 1 if status is anything other than Completed |
| `smooth` | 1 if experience is Smooth |
| `Service quality index` | Mean of `ease` and `helpfulness` |
| `cluster` | K-Means label (only in the export after clustering) |

## Data quality notes

- 4 respondents answered "No" to being a student or to having requested a service but still described a request; they are excluded by default.
- "Not sure" answers are treated as missing for the yes/no flags, and as "not present" in association rule mining.
- College names were typed inconsistently (for example "Bachelor Of Science in Iformation System"); they are standardized to CCIS (assumption, see README).
- "Still pending" requests may be recent, so non-completion is not always a failure.
