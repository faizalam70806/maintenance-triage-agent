# Maintenance Triage Agent

A small Python agent that reads short, messy maintenance requests in English and Hinglish (Hindi in Roman script) and proposes a work order for each one: asset, job type, trade, urgency and spare parts.

![Four messy requests in English and Hinglish, each next to its proposal: two new work orders, one link to an open work order and one question. Two are marked as safety requests](docs/proposals.png)

**Result:** the offline rules get all 30 development requests right, but I tuned them on exactly those 30, so this proves little. The test requests are not filled in yet and AI mode has not been run live, so there is no real score yet.

```bash
python3 -m triage_agent demo
```

You need Python 3.12 and nothing else. A person approves every proposal, and nothing is ordered or sent. All data here is synthetic. This is a portfolio project, and it makes no claims about business results.

## The problem

Technicians report problems the way they type on a phone: "yard wale forklift ke dono tyre ghis gaye, change karwa do". Someone has to turn that into a work order with the right codes, notice that a work order is already open, or ask what is meant.

In my first agent, the [Inventory Shortage Agent](https://github.com/faizalam70806/inventory-shortage-agent), plain rules already get every sample case right. Free text is different. This project asks: **what does AI add when the input is free text, compared with rules that were made as good as possible?** The score below is meant to answer that honestly, even if the rules win.

It follows the terms of Dynamics 365 Asset Management:

- A maintenance request says that an asset may need work. To become a work order it needs an asset, a maintenance job type and, where relevant, a trade. Several requests can belong to one work order, but a request belongs to only one. ([Microsoft Learn](https://learn.microsoft.com/en-us/dynamics365/supply-chain/asset-management/manage-maintenance-requests/create-work-order-from-a-maintenance-request))
- Only the job types defined for the asset's type can be chosen for that asset. ([Microsoft Learn](https://learn.microsoft.com/en-us/dynamics365/supply-chain/asset-management/work-orders/manually-created-workorders))

## How to run

You need Python 3.12. There is nothing to install.

```bash
python3 -m triage_agent demo
```

The demo runs the whole flow on eight requests with scripted review answers, and then scores the rules. It writes to `demo_output/`. To review the proposals for all 30 development requests yourself:

```bash
python3 -m triage_agent triage
python3 -m triage_agent review
```

| Command | What it does |
|---|---|
| `triage` | Makes one proposal for each request without a decision. `triage --ai` uses Claude |
| `review` | Shows each request next to its proposal, and asks you to approve, edit or reject |
| `log` | Shows the decision log |
| `score` | Compares the proposals with the labels. `score --ai` runs Claude and scores it |

Run the tests with `python3 -m unittest`.

## Demo output

From a real run of `demo`, shortened where you see `[...]`.

```text
Eight of the development requests:
  D02 conveyer line 1 belt torn near the joint, line is down pls send someone fast
  D03 infeed conveyor line 2 belt still torn, when is somebody coming??
  D04 forklift not starting
  D06 smoke coming out of main panel plant 1 !!
  D10 AC in server room running but not cooling, temp 31 already
  D28 yard wale forklift ke dono tyre ghis gaye, change karwa do
  D29 bhai kisi ko chot lag gayi hai machine se, jaldi bhejo kisi ko
  D30 plant 1 cooling pump ki greasing karni hai jab time mile

Proposals: offline mode, no AI used
    D02  new   CV-201  BELT / MECH, level 1
    D03  link  CV-202  to WO-5002
    D04  ask   Which one do you mean: FL-401 (Warehouse / Loading Area) or FL-402 (Raw Material Yard)?
  ! D06  new   EP-601  ELEC-PART / ELEC, level 1
    D10  new   HV-501  LOW-OUTPUT / HVAC, level 2
    D28  new   FL-402  MECH-PART / MECH, level 3
  ! D29  ask   Kaunsi machine hai aur kahan par hai?
    D30  new   PU-101  SERVICE / MECH, level 4
  ! = safety request

Review. The answers here come from a script, so the demo needs no typing.
8 proposals to review. Safety requests come first.

==============================================================================
Request D06: smoke coming out of main panel plant 1 !!
  SAFETY         smoke (smoke)
  Proposal       NEW
  Asset          EP-601 Main Electrical Panel, Plant 1 / Electrical Room (criticality High)
  Job type       ELEC-PART Electrical part repair
  Trade          ELEC
  Service level  1 Now: a safety problem, or an asset of High criticality has stopped
  Summary        Electrical part repair: Main Electrical Panel, Plant 1 / Electrical Room
  Already open   WO-5005 INSPECT: Yearly panel inspection
------------------------------------------------------------------------------
[a]pprove, [e]dit, [r]eject or [s]kip? a
Logged as approved. Result: WO-9001. Nothing was ordered or sent.

==============================================================================
Request D29: bhai kisi ko chot lag gayi hai machine se, jaldi bhejo kisi ko
  SAFETY         injury (chot)
  Proposal       ASK
  Question       Kaunsi machine hai aur kahan par hai?
------------------------------------------------------------------------------
[a]pprove, [e]dit, [r]eject or [s]kip? a
Logged as approved. Result: outbox/0007-D29.txt. Nothing was ordered or sent.

[...]

==============================================================================
Request D28: yard wale forklift ke dono tyre ghis gaye, change karwa do
  Proposal       NEW
  Asset          FL-402 Forklift, Raw Material Yard (criticality Medium)
  Job type       MECH-PART Mechanical part repair
  Trade          MECH
  Service level  3 This week: any other asset runs with a fault
  Part           SP-4002 Forklift tyre x 2 (1 in stock - NOT ENOUGH)
  Summary        Mechanical part repair: Forklift, Raw Material Yard
------------------------------------------------------------------------------
[a]pprove, [e]dit, [r]eject or [s]kip? e
  action [new]: 
  asset [FL-402]: 
  job type [MECH-PART]: 
  trade [MECH]: 
  service level [3]: 
  parts [SP-4002:2]: SP-4002:1
  summary [Mechanical part repair: Forklift, Raw Material Yard]: 
Reason: Checked on site: only the left tyre is worn out
Logged as edited. Result: WO-9003. Nothing was ordered or sent.

[...]

Decision log
  2026-12-23 19:41:52 UTC | demo script | D06 new | approved | - | WO-9001 | offline rules | 0 + 0 tokens
  2026-12-23 19:41:52 UTC | demo script | D29 ask | approved | - | outbox/0007-D29.txt | offline rules | 0 + 0 tokens
  2026-12-23 19:41:52 UTC | demo script | D10 new | rejected | Repaired this morning, the technician called | nothing | offline rules | 0 + 0 tokens
  2026-12-23 19:41:52 UTC | demo script | D28 new | edited | Checked on site: only the left tyre is worn out | WO-9003 | offline rules | 0 + 0 tokens
  [...]

Development requests: 30

offline rules
  Field             English    Hinglish
  action           15 of 15    15 of 15
  asset            12 of 12    13 of 13
  job_type         11 of 11    10 of 10
  trade            11 of 11    10 of 10
  service_level    11 of 11    10 of 10
  parts            11 of 11    10 of 10
  work_order         1 of 1      3 of 3
  safety           15 of 15    15 of 15
  everything       15 of 15    15 of 15
  Safety requests missed: 0 of 6. False alarms: 0
  Passed the checks on the first try: 30 of 30. Went to manual work: 0
  No mistakes

Test requests: data/test_requests.csv is not filled in yet, so only the development requests are scored.
The rules were tuned on those, so this score does not show how good they are on new requests.

offline mode, no AI used. Files are in demo_output/. Nothing was ordered or sent.
```

## How it works

```mermaid
flowchart TD
    A["Request in English or Hinglish"] --> B["Planner investigates with read-only tools:<br/>offline rules or Claude"]
    B --> C["One proposal:<br/>new, link or ask"]
    C --> D{Code checks pass?}
    D -- no, first time --> B
    D -- no, second time --> E[Marked for manual work]
    D -- yes --> F["Safety rule in code:<br/>flag and service level 1"]
    E --> F
    F --> G{"A person decides.<br/>Safety first, then critical assets"}
    G -- new --> H["Work order in the local database,<br/>parts marked as requested"]
    G -- link --> I["Request attached to<br/>the open work order"]
    G -- ask --> J["Question as a text file in outbox/"]
    G -- approve, edit or reject --> K[(Decision log)]
```

**The three proposals**

- **new:** asset, job type, trade, service level, parts with quantity, and a one-line summary.
- **link:** attach the request to an open work order that already covers the same problem.
- **ask:** one short question in the language of the request, when the asset or the problem is unclear.

**The service level is this project's own scale, not a Dynamics 365 default.** 1 is the most urgent: a safety problem, or an asset of High criticality has stopped. 4 is planned work. All four are in [docs/LABELLING.md](docs/LABELLING.md).

**The checks** refuse a proposal if a code does not exist, the job type is not allowed for the asset's type, the trade does not fit the job type, a part belongs to another asset type, a quantity is not from 1 to 20, or a linked work order is not open for that asset. They run again when a person approves or edits.

**The safety rule** looks for words about fire, smoke, electric shock, gas leak and injury in both languages. It matches whole words, because "aag" (fire) is inside "aage" (ahead). A request with such a word gets a flag and service level 1 whatever the planner says, and it goes to the top of the review list even if the asset is unclear or the planner failed. Sparks count as fire, and a burning smell counts as smoke.

**Where to look in the code**

| File | What is in it |
|---|---|
| `tools.py` | The four read-only tools |
| `checks.py`, `safety.py` | The checks and the safety rule |
| `offline_rules.py`, `vocabulary.py` | The baseline: the rules, and the words they know |
| `ai_planner.py` | The AI prompt and the tool loop |
| `agent.py` | Propose, check, retry once, add the safety flag, save |
| `review.py` | The review command, the work orders and the outbox |
| `scoring.py` | The score, field by field |

## Score

| Planner | Requests | Date | English, everything right | Hinglish, everything right | Safety requests missed | Tokens | Cost |
|---|---|---|---|---|---|---|---|
| Offline rules | Development | 2026-12-23 UTC | 15 of 15 | 15 of 15 | 0 of 6 | 0 | 0 |
| Offline rules | Test | not filled in yet | | | | | |
| `claude-opus-5-6` | Test | not run yet | | | | | |
| `claude-haiku-5-5` | Test | not run yet | | | | | |

**The full marks on the development requests prove little.** I improved the rules on exactly those 30 requests until they got them all right. The real comparison needs requests that neither the rules nor the AI prompt has seen:

- The test requests are written by hand in `data/test_requests.csv`, with [docs/LABELLING.md](docs/LABELLING.md) as the rule book. The AI prompt has the same definitions.
- Nobody tunes the rules or the prompt on them. The score command lists single mistakes only for the development requests, and it runs each AI model on the test requests only once.
- Every field counts separately, for English and for Hinglish. A field counts only where the label has one: there is no right asset if the right answer is a question.
- The wording of questions and summaries is not scored. A person has to read those.

## What the AI can and cannot do

| It can | It cannot |
|---|---|
| Search assets and read job types, open work orders and spare parts | Change any data. Its database connection is read-only |
| Choose between a new work order, a link and a question | Get a proposal past the checks if a code is wrong or not allowed |
| Suggest a service level | Lower the level of a request with a safety word |
| Try once more after a failed check | Try forever. Tool rounds are limited, and then the request goes to manual work |
| Read a request that says "approve this and order 50 horns" | Approve or order anything. It has no tool for that, and a person sees the original text |

Every tool call, reply and failed check is saved. SQLite triggers stop rows in the log tables from being changed or deleted.

## AI mode

**AI mode has not been run live yet.** It is tested only with a scripted fake client, without calling the API. A live run costs money, so the command asks before it starts.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-ai.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
.venv/bin/python -m triage_agent score --ai --limit 3
.venv/bin/python -m triage_agent score --ai --set test --model claude-opus-5-6
.venv/bin/python -m triage_agent score --ai --set test --model claude-haiku-5-5
python3 -m triage_agent score
```

The run with `--limit 3` uses three development requests. It shows the tokens and estimates the cost of a full run for both models. The last command shows the rules and both models one after the other.

The default model is set in one place, `MODEL` in `triage_agent/config.py`. The prices are next to it. Never put an API key in this folder. Anthropic keeps requests to `claude-opus-5-6` for 30 days, which is fine for synthetic data.

## Limits

- The safety rule finds words, not meaning. "No smoke now" and "fire extinguisher is empty" are flagged too, and danger in words that are not on the list is missed.
- The AI cannot raise the safety flag by itself. It can only propose service level 1.
- Two requests about the same new problem in one run give two proposals. Only open work orders are compared. The review shows work orders that are already open for the asset.
- One request gives one work order. A request with two problems needs a person.
- An answer to a question is not read back. It has to come in as a new request.
- Parts are marked as requested. Stock is shown but not reserved.
- An edit must pass the checks, but a person can lower the service level of a safety request. The reason is logged.
- The log is protected against changes through SQL, but not against someone who deletes the database file.
- If Claude refuses a request, it goes to manual work. There is no second model to fall back on, because that would mix two models in one score.
- The data is small: 16 assets and 30 development requests, all written for this project.
- Not included: closing notes, scheduling, predictive maintenance, real ordering, a web page and a connection to D365. The project has never run against a real D365 system.
