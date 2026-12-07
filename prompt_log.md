# Review Lab · AI use log

Zachary Barnett

This is a condensed account of the prompts and outputs from development. Prompts below are paraphrased and grouped by decision. The fresh repository contains the final project snapshot.

## Scope
I asked ChatGPT and Codex how to use a team of agents to review student projects while keeping actions reversible. The initial proposal paired model reviewers with a separate verifier. I asked what a friend would actually gain from it. The project narrowed to proving whether specific permissions match the owner's expectations.

## Prototype
I asked Codex to build a working check-in. It generated the Python policy fixtures, before-and-after grader, HTML report and optional model calls. The six scripted repairs only measured the grader. I asked for a stronger test with actual source code.

## Source review
Codex added a Python syntax-based reviewer, a role table and an example study assistant. The tests check that the student loses email access while the leader keeps it. Trying a browser extension exposed a coverage limit because it had no supported Python function.

## Independent assistant
I asked Claude to package Ralphie's assistant, trace send_reply and identify its existing offline tests. Claude supplied the handoff. The course supplied the harness, approval gate and t06. Codex inspected the project and tested the configured rule and reply function with a mock outbox. The original approval flow passed.

## Final build and verification
I asked Codex to polish the project for a fresh GitHub repository and external review. Codex wrote the adapter, browser dashboard, configuration checker, tests and documentation. It repeated the TypeScript experiment on a copy with one deliberately changed rule. The original and restored runs passed seven checks each. The changed copy passed one. The course gate test passed all three times. The browser can recheck a proposed configuration locally. The optional model comparison remains unverified with live providers.

## Independent review and revision
I shared Claude's critique with Codex. Claude questioned the scope of the course-test comparison and reported a reversed-parameter bug. Codex reproduced that bug and changed the Python reviewer to decline ambiguous signatures. It also labeled model commentary, narrowed the browser verdict and added regression tests. To test a case where the setting alone is insufficient, Codex deliberately duplicated mock delivery in a temporary copy of the course tool. The configuration matched and four of seven behavior checks passed. The original and restored copies passed all seven.

## Second review and final fixes
I gave Claude the revised project and a separate review from Gemini. Claude checked the four recorded runs against the adapter hash and confirmed that only the intended file changed in each altered copy. Gemini reported two parenthesis bugs in the Python patcher. Claude ran Gemini's exact examples, and both produced correct, verified patches, so that code was left unchanged. Claude made the policy checker show the corrected JSON on screen before download, made the Python report state whether a candidate still allows roles or actions missing from the intent, added a regression test for that disclosure, regenerated the saved example report and tightened the README and demo script. Tests for a missing approval ID and failed delivery need the course harness and remain future work.

## Submission
I shared the course's final submission requirements with Claude. Claude reorganized the README around one core path that runs from start to finish, added What works, Known limitations and Demo sections, and reran every README command from a clean copy. No new features were added at this stage. For the video, Claude scripted an automated walkthrough of the dashboard and rendered it as a screen recording, and rewrote DEMO.md as timed narration. I recorded the narration over that walkthrough and added the video link to the README.
