# Log of open questions for the backend and product

**English** · [Українська](open-questions.uk.md)

> **This is general advice, not the document of a particular project.**
> The questions, answers and teams are invented and only show the approach.

Every feature runs into questions that neither the analyst nor the developer can answer: "what do we show if the promotion has not started yet?", "why does the server accept a password without a digit while the app does not?".
If such a question gets lost in a chat, someone answers it alone, with a guess right in the code.
A guess leaves no trace, so half a year later it can be neither found nor challenged.

The log is one place where every such question has a number, an owner, a status and an answer.

## In short

- A question only the backend or product can answer is a stop, not a reason to invent the behaviour.
- Every question has an ID: `BE-n` for the backend, `PO-n` for product.
- Before asking the backend, the analyst looks at how the server behaves and quotes what they found.
- A good question offers options and a recommendation, so it can be answered in one word.
- An answer changes the documents: the specification, the criteria, the task on the board.
- Closed questions are not deleted but moved to an archive: the answer is needed when someone asks "why is it like this" again.

## Question format

An empty log in this format is in [templates/analysis/open-questions.md](../../templates/analysis/open-questions.md).

```markdown
### BE-2. Does the server return the rejection reason for a promo code?

**Status:** open · **To:** backend · **Blocks:** AC-4…AC-6 on iOS and Android

**What we see now:** for a code that does not exist the server answers `400` with the text "Bad request", and the same for an expired one.
Checked on staging, the request and the response are in the screenshot.

**Why it matters:** the buyer must see different texts for different reasons (AC-4, AC-5, AC-6).
From a generic error the app cannot tell what exactly to show.

**Options:**
1. A `reason` field in the response: `not_found`, `expired`, `not_applicable` (recommended).
2. A different HTTP code for each reason.
3. A ready text for the buyer in the response.

**Recommendation:** option 1.
The texts stay on the clients and are translated together with the interface, and HTTP codes do not mix business errors with technical ones.

**Answer:** —
```

| Part | Why |
|---|---|
| **What we see now** | Facts, not assumptions: a request, a response, code or a screenshot. Without them the backend first spends time reproducing the situation |
| **Why it matters** | Connects the question to a rule or a criterion, so it is clear what breaks without an answer |
| **Options** | Turn an open question into a choice |
| **Recommendation** | Shows that the analyst has thought it through; most often the answer is "yes, option 1" |
| **Blocks** | Explains the priority: a question that blocks the release is answered first |

## Statuses

| Status | What it means | Who changes it |
|---|---|---|
| Draft | The question is still being refined inside the team | Analyst |
| Open | Sent to whoever answers | Analyst |
| Answered | The answer is received, the documents are not updated yet | Analyst |
| Closed | Documents and tasks are updated, the question is in the archive | Analyst |
| Withdrawn | The question is no longer relevant, with a reason | Analyst |

The "Answered" status exists on purpose.
An answer that went into the log but not into the specification and the criteria is the most common reason a developer does it the old way.

## Example log for the promo code

| ID | Question | To | Status | Answer | What changed |
|---|---|---|---|---|---|
| PO-1 | Does the discount apply to delivery? | Marketing | Closed | No | BR-4, [the specification's change history](feature-spec.md#10-change-history) |
| PO-2 | What if the code expires before checkout? | Marketing | Closed | Show the new total and ask for confirmation | BR-7, AC-11 |
| PO-3 | What does the buyer see if the promotion has not started yet? | Marketing | Open | — | Blocks the rejection text |
| PO-4 | Can one code be used several times? | Marketing | Open | — | Blocks the rule on the backend |
| BE-1 | Is the server case-sensitive about the code? | Backend | Closed | No, it compares case-insensitively and trims spaces | BR-8, AC-3 |
| BE-2 | Does the server return the rejection reason? | Backend | Answered | A `reason` field will be added | Update the [API contract](api-contract.md) |

## How to look for the answer yourself before asking

Some questions to the backend can be closed without the backend.
This saves a day of waiting and makes the question more precise if it still has to be asked.

1. **API documentation:** Swagger or OpenAPI, if it is up to date.
2. **The request itself:** send it to the test environment and look at the response (Postman, Proxyman, Charles).
3. **The backend code**, if there is access: field validation usually lives in one schema file, and it can be quoted.
4. **The history of tasks and PRs:** maybe this question has been asked before.

If the answer is found in the code, the question is still recorded, but straight away with the "Answered" status and a link to the line of code.
For example: "The server accepts a password without a digit, while the app requires one: is this on purpose?"
This way the mismatch between the client and the server becomes visible instead of living quietly in two places.

## Where to keep the log

| Option | When it fits | Risk |
|---|---|---|
| A Markdown file in the repository | The team works in Git, the questions are needed next to the code | Product and the customer may have no access |
| A shared document (Google Docs, Confluence) | People outside development answer | Change history is worse, the document grows |
| Issues with a `question` label | The questions are tied to tasks on the board | The questions get scattered among the tasks |

A working option for a mixed team: **the source of truth is a file in the repository**, and the shared document only shows the open questions to those who answer.
Then the rule is simple: first change the file, then sync the document, never the other way round.
The shared document holds only open questions, without closed ones, dates or technical details such as branch names: it is read by people who do not need them.

## Common mistakes

| Mistake | Better |
|---|---|
| A question in a private message | Record it in the log, and give a link in the message |
| "How should the promo code work?" | One concrete question, options and a recommendation |
| A question without facts | Add a request, a response, a line of code or a screenshot |
| The answer is recorded, but the documents are not updated | The "Answered" status until the specification and the criteria are updated |
| The developer decided alone "because the answer is taking too long" | The task waits as Blocked with a link to the question, or the decision is recorded as temporary with the question number in the code |
