# Review Lab

**Does one approval mean one reply?** An AI assistant can have the right permission setting, pass its existing tests, receive your approval once and still send your message twice. Review Lab checks that promise by running the real approval gate and reply code against a simulated outbox, and counting what actually goes out.

Ralphie is a fictional student from my previous pset07 course assignment. The course provided the assistant harness, the approval gate, the reply tool and the isolated gate test called t06. I configured Ralphie's rules and built the Review Lab checks with AI assistance. The pilot uses the course project as an external test subject.

Zachary Barnett · CS capstone

## Demo

**Video (about 2 minutes):** [media/ReviewLab_Demo_Video.mp4](media/ReviewLab_Demo_Video.mp4) ([direct link](https://github.com/Santaa7/review-lab/blob/main/media/ReviewLab_Demo_Video.mp4))

The narration follows [the demo script](DEMO.md).

## How to run it

You need Python 3.9+, Node 22+ and a web browser. There is nothing to install: no packages, no `npm install`, no account and no API key. Everything runs offline.

Clone or unzip the repository, open a terminal in its folder and run the core path from start to finish:

```sh
# 1. Run the automated tests (expect "Ran 18 tests ... OK", then "# pass 6")
python3 -m unittest -v
node --test test_policy.cjs

# 2. Review the bundled Python permission example (expect "Verified predicate repair")
python3 source_review.py examples/study_group examples/intent.json --out my-review

# 3. Open the dashboard (on Windows, double-click index.html instead)
open index.html
```

Use a new output folder name each time you run step 2. Open **my-review/report.html** to see the result: the reviewer finds a student email grant on line 2 of the example, proposes a one-line patch and rechecks all six role and action pairs.

In the dashboard:

1. **Approval audit** opens on Original (7 of 7 checks passed). Select **Duplicate delivery** and look at Exact approved reply: one approval, two messages in the outbox, even though the rule still says approval.
2. Select **Changed rule** and **Restored** to see the other two recorded runs.
3. Open **Check a policy**, leave "Wait for my approval" selected and click **Check send_reply**. The example file sets send_reply to auto, so it reports a mismatch. Click **Preview fix and recheck** to see the corrected JSON on screen. You can then edit "auto" to "approval" in the text box yourself and check again to see a match.

## What works

* **Approval dashboard** (index.html): shows four recorded runs of the course assistant's real approval gate and reply tool, with per-scenario expected and actual sends, configuration and behavior scored separately, and file hashes for each run.
* **Policy checker** (Check a policy tab): reads a rules.json in the browser, compares the send_reply rule with what you expect, lists other tools set to automatic, sends files with unknown fields to manual review and previews a corrected file.
* **Python permission reviewer** (source_review.py): reads a permission function without running it, compares every declared role and action pair with an owner-approved table, writes a patch only for the wrong pairs, verifies the patch, and reports whether roles or actions missing from the table are still allowed.
* **Evidence check**: a test confirms that the recorded runs match the shipped adapter's hash and that each altered run changed only the one intended file.

## What the experiment showed

| Test copy | Configured rule matches | Course t06 | Behavior checks passed |
| --- | --- | --- | --- |
| Original | Yes | Pass | 7 of 7 |
| Changed rule | No | Pass | 1 of 7 |
| Duplicate delivery | Yes | Pass | 4 of 7 |
| Restored | Yes | Pass | 7 of 7 |

**The original passed.** Both faults were added deliberately to disposable copies. Switching to automatic sending causes six scenarios to fail for one reason. In the other experiment the approval rule is correct, but the copied reply tool delivers twice per successful call. Three scenarios exercise an approved send and all three detect the duplicate. These counts describe test coverage. They do not measure severity.

The course test sets approval internally and substitutes a fake tool so it can check the gate in isolation. Review Lab loads the configured policy and runs the actual reply function against a mock outbox. That is why the duplicate delivery shows up here and not in t06: a successful tool result alone cannot tell you how many messages went out.

## Known limitations

* **The TypeScript runs are recorded, not live.** Rerunning them needs the course's pset07 harness, which is not in this repository. The dashboard shows the saved results, and the commands below repeat them for anyone who has the harness.
* **Both faults were introduced on purpose.** Review Lab did not find a bug in the original assistant. The altered copies show that the checks can catch a known fault.
* **Narrow runtime coverage.** The adapter tests one tool (send_reply) in one process with a fixed synthetic sender and delivery that always succeeds. It does not test the live model, HTTP sign-in, the sender changing between approval and delivery, a missing or forged approval ID, failed delivery, crashes or prompt injection.
* **The policy checker checks one rule.** It confirms the send_reply rule and lists other automatic tools, but it does not prove that no other tool can send.
* **The Python reviewer handles a narrow class of code.** The function must sit alone in its module, take positional arguments named (role, tool) or (role, action), and return one boolean expression built from and, or, not, equality and membership against literal strings. Anything else returns **Needs review**. It does not check how the app calls the function.
* **The AI review modes are unmeasured.** The optional model modes are tested only with a mock provider. No live results or costs are reported.
* **The 12-case demo is scripted.** demo.html shows how the grader reports results using answers supplied by the fixture. It does not measure a reviewer.

## What is in this repository

| Path | Purpose |
| --- | --- |
| index.html, web/ | Approval dashboard: recorded TypeScript evidence and a live policy checker |
| pilot/ | Adapter and four-stage experiment that produced the evidence (needs the course harness) |
| source_review.py, intent.html, examples/, example_report/ | Python permission reviewer with a bundled example and saved report |
| review.py, cases.json, demo.html | Early 12-case scripted demo of the before-and-after grader |
| test_review.py, test_source_review.py, test_policy.cjs | Automated tests, including a check that the recorded evidence matches the adapter |
| DEMO.md, prompt_log.md, media/ | Video script, AI use log and the demo video |

## Repeat the TypeScript pilot

The course harness is an external prerequisite for this section. Its starter code, student data and dependencies are excluded from this repository. Use a trusted local pset07 checkout with its locked dependencies installed via npm ci. The adapter runs that checkout's code. Never point it at an untrusted upload.

```sh
python3 pilot/run.py /path/to/assistant-review
python3 pilot/experiment.py /path/to/assistant-review
```

The first command checks the current policy and returns exit 1 for a failed check. The second runs the four stages in a temporary directory and prints JSON for comparison with **Export evidence** in the dashboard. It expects an original approval rule, Node with tsx, and filesystem support for directory symlinks. Both use an in-memory outbox. The summary excludes actual messages and records Node and tsx versions plus hashes for the adapter and five relevant source files.

## Review another Python policy

Use **intent.html** to select the owner-approved roles and actions. Each unchecked cell denies that pair. Replace the example paths in the source command with the project directory or ZIP and the downloaded intent file. A proposed change applies to the declared pairs only, and the report says whether the candidate still allows a role or action the intent never lists.

With **--check**, exit 0 means a match, 1 signals an original mismatch and 2 indicates incomplete review or input error. The default mode writes a report even when it finds a mismatch. Review the candidate and repair.patch before adopting them.

The scripted 12-case demo regenerates with `python3 review.py demo`.

## Optional AI experiment

The Python source command accepts **--swarm** with ANTHROPIC_API_KEY. Two model calls inspect the decision table and a third reconciles their notes, which appear in the report under a label marking them unverified. For the scripted examples, `python3 review.py solo` and `python3 review.py swarm` request candidate policies. These modes send review data to Anthropic and may incur charges. Model names can be set with LEAD_MODEL and REVIEW_MODEL.

See the [AI use log](prompt_log.md) for how AI tools were used to build this project.
