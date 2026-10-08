# MISE Experiment D — human annotation guide

This local application lets **two real researchers** independently annotate their
own frozen 200-image packages. It is a data-entry interface, not a scientific
experiment or an automatic labeling system. It does not train models, predict
answers, read physical truth/outcomes, compare raters, adjudicate, or calculate
agreement/accuracy. The project lead must register two genuine human identities.

## Quick start

Open a terminal in the MISE repository. Use Python 3.10 or newer on Linux (the
private-file locking uses `fcntl`; the verified research environment is Linux).
The two runtime dependencies are already installed in the research environment.
For a fresh Python environment, install the pinned UI requirements:

```bash
python -m pip install -r requirements-annotation-ui.txt
```

The project lead first runs this **once**, in an interactive terminal:

```bash
python scripts/run_mise_annotation_ui.py --setup
```

Read the staffing confirmation and enter `TWO REAL HUMANS` only if that is true.
Enter the two genuine registered rater IDs and two distinct passwords of at
least 12 characters. Password entry is hidden. Give each human only their own
role and password, privately. Do not share accounts. No human identity or
credential is supplied by the software, and setup does not fill any answers.
Existing configuration cannot be overwritten by rerunning setup.

Then launch:

```bash
python scripts/run_mise_annotation_ui.py
```

Open **http://127.0.0.1:8765** if the browser does not open automatically.
Keep the terminal running while annotating. Stop with Ctrl+C when finished;
durably saved drafts remain available after restarting the same command.
For a headless server, add `--no-browser`.

## The simple two-person workflow

1. Annotator A opens the address, selects **Annotator A**, enters A's password,
   and selects **Sign In**. The first unanswered image opens automatically.
2. Read the official boundary definition. Look at the supplied image. Choose
   **Category**, **Cue**, and **Target visibility**, and write your own rationale.
3. Select **Save & Next**. Continue until all 200 responses are saved.
4. Select **Finish Annotation**, check your registered human ID, and explicitly
   confirm that you personally annotated independently and blinded. Select
   **Confirm & Finish**. Wait for **Annotation Complete** and the save receipt.
5. Select **Sign Out / Return to Welcome Screen**. Do not leave an authenticated
   session or downloaded answer file open for the next person.
6. Annotator B then selects **Annotator B**, enters B's different password, and
   follows the same steps using B's own independent ordering and blank responses.

Work independently. Do not discuss item-specific judgments, show responses to
the other annotator, or use AI-generated answers. The application records a
project-lead identity declaration and a human attestation; two logins do not
prove that two different humans physically performed the work.

## What to judge

The official boundary definition is always shown exactly as supplied by that
item's original manifest. The **Annotation Guide** contains the frozen choices
and plain-language examples. Secondary notes explain but do not replace the
official wording. The application never preselects an answer.

- Category describes whether the relevant condition is current-image observable,
  history-dependent, requires hidden physical information, or is undetermined.
- Cue records a concrete boundary-relevant visible cue as present, absent, or
  uncertain. Absence of a visible failure cue does not establish physical validity.
- Target visibility describes visible, partial, occluded, or uncertain visibility.
  Full visibility does not rule out needing earlier history.
- Rationale is your own image-specific explanation, required for each complete
  row (maximum 4,000 characters).

These are not physical VALID/INVALID labels. Current-image observability does
not necessarily mean failure; history dependence does not mean success.
`OBSERVABILITY_UNDETERMINED` and `uncertain` are valid deliberate human choices,
not blank defaults. Untouched response fields remain null.

## Saving, reviewing, and interruptions

**Save & Next** requires all four fields. Missing fields produce an inline error
and do not advance the image. **Saved** means the server confirmed its durable
file write, not just a browser update.

**Save Draft** preserves a partially entered row. **Previous**, the image
navigator, and **First unanswered image** preserve changed draft fields before
navigating. Returning to an answered image restores your own saved responses.
The progress counter describes complete saved rows; drafts are not submitted
scientific responses. Finish is disabled until all 200 rows are complete and
the current edits are saved.

To pause, select Save Draft, wait for confirmation, and Sign Out. After a browser
or computer restart, restart the app and sign in: it resumes at the first
incomplete row. Unsaved keystrokes cannot survive a power failure or a forced
browser close; save before leaving. The browser warns about unsaved navigation.
An expired session clears the screen; saved drafts are retained, unsaved edits
are not a confirmed save. Idle sessions expire after 30 minutes; all sessions
expire after 12 hours or a server restart.

Avoid simultaneous tabs. Every save includes a revision number; stale tabs
cannot overwrite newer drafts. A conflict offers **Reload saved draft**, with
confirmation before discarding local edits. Signing in creates one active
operator session and invalidates previous sessions. Other tabs receive only a
session-change notice, never answers or credentials.

If saving fails, stay on the page and contact the project lead. Do not assume
that a failed request was saved, manually edit JSON, delete receipts, or rerun
scientific collection. A crash after final response publication can recover
only the matching completion receipt after validation; it never overwrites a
completed response. Unmatched/corrupt evidence stops with an integrity error.

## Data sources and outputs

Role mapping is fixed in the backend, not selected by a client file path:

| Role | Original read-only input |
| --- | --- |
| Annotator A | `data/reviewer_round2_experiment_d_v1/annotations/public/annotator_1/` |
| Annotator B | `data/reviewer_round2_experiment_d_v1/annotations/public/annotator_2/` |

Each supplies exactly 200 PNGs, `manifest.json`, `rubric.json`, and the original
unanswered `annotation-template.json`. The app preserves each ordering and
matches records/images by exact opaque ID. It checks schemas, original rubric,
IDs, native PNG structure, file paths, and image hashes. It pins all public-file
hashes privately on first configured startup and verifies them on subsequent
startup and Finish. No image or source JSON is rewritten.

The default **private, Git-ignored** workspace is:

```text
data/reviewer_round2_experiment_d_v1/annotations/human_responses_local/
  config.json                    # private identities + salted password hashes
  package-integrity.json          # original public-file hash bindings
  annotator_A/
    draft-state.json
    completed-response.json
    completion-receipt.json
  annotator_B/
    draft-state.json
    completed-response.json
    completion-receipt.json
```

Lock files and transient pending-write files are private implementation details.
Directories are owner-only 0700; private files are 0600. Completed response files
are created without clobbering existing files. Their receipts include SHA256,
byte count, role, configured identity, package binding and v2-validator PASS.
Final documents preserve the original instructions, package SHA and exact v2
record fields. Extra save metadata stays in private sidecars.

Use `--workspace /absolute/private/dedicated-directory` consistently for a
different private location outside the repository. Never point it at source
packages or other scientific evidence. Do not copy or reset only part of an
existing workspace. Credential changes or corrupt evidence require a deliberate
project-lead recovery procedure; no reset/delete endpoint is provided.

The optional **Download my completed JSON** link is restricted to the current
authenticated person. The durable original is already saved by the server.
On a shared computer, avoid downloading into a shared Downloads folder where
the next annotator could see it. Prefer the project lead's private backup.

## Lead-only validation and backup

A read-only check of real public inputs, without creating credentials/responses:

```bash
python scripts/run_mise_annotation_ui.py --check-inputs
```

After the humans finish, the lead can validate each completed form independently:

```bash
python scripts/run_mise_annotation_ui.py --verify-responses
```

This uses the actual unchanged
`reviewer_round2_d_stage1_annotations_v2.validate_template_or_response` validator,
configured identities and private SHA receipts. It does not compare A with B,
adjudicate, calculate agreement, or authorize later scientific analysis.
Keep lead-only terminal output away from the other annotator.

For backup, have both humans sign out and stop the server, then copy the **entire
private workspace** to a lead-controlled encrypted location, preserving owner-only
permissions. It contains private rater metadata and password hashes: never put
it in Git, public storage, a shared annotation folder, or an unencrypted email.
Verify receipt hashes on the private copy. No off-host backup is created or
claimed by this interface task. Later scientific sealing/use needs separate
authorization.

Never share scientific private maps, physical truth/assignment data, continuation
outcomes, recovery outcomes, model predictions, or the other person's response
workspace with annotators. The app does not read or serve those files.

## Local security and remote servers

The server binds **only 127.0.0.1**, uses no cloud/API/CDN, serves no arbitrary
filesystem paths, and logs no HTTP access history. Passwords use random salts
and PBKDF2-HMAC-SHA256 (600,000 rounds); authentication tokens remain in server
memory. Cookies are HttpOnly and SameSite=Strict. Loopback HTTP cannot use a
TLS-only Secure cookie; strict Host/Origin, CSRF, loopback peer and no-CORS checks
restrict this deployment. All responses use no-store caching policies. Logout
invalidates the session and clears sensitive DOM state; Back navigation reloads
session state instead of restoring old answers. No answer data is placed in
browser localStorage or sessionStorage.

These are web-application controls, not protection from a malicious OS
administrator, someone using developer tools with another person's active
session, screen recording, or direct filesystem access under the server's OS
account. Keep the server workspace under project-lead control; use supervised
lab access or separate restricted OS accounts where appropriate. The humans
should use only the browser, not browse the server's private files. Always sign
out before handing over the computer, and do not save passwords in a shared
browser profile.

For a remote lab server, run the app there with `--no-browser`, and on your own
computer establish an SSH tunnel (replace the user/server names):

```bash
ssh -N -L 8765:127.0.0.1:8765 researcher@lab-server
```

Then visit http://127.0.0.1:8765 on your computer. Keep authentication enabled.
Do not expose port 8765 publicly, use a public tunnel, bind 0.0.0.0, or enable
proxy-header trust. A busy port can be changed with `--port 8766`; use that port
consistently in the URL and SSH forwarding command.

## Developer verification (synthetic only)

HTTP tests use the repository's existing test dependency, `httpx==0.28.1`:

```bash
python -m pip install httpx==0.28.1
python scripts/test_mise_annotation_ui.py
```

The runner denies scientific execution imports and repository scientific-payload
access. Fixtures contain generated test-pattern pixels, explicitly synthetic IDs
and responses, in external temporary directories; they are not human annotations.

The optional real-browser smoke uses a local Chromium binary and Node >=22's
built-in WebSocket client, with no Playwright/Selenium package or browser download:

```bash
python scripts/smoke_mise_annotation_ui.py --chromium /path/to/chromium
```

It starts only a temporary synthetic server, enters 200 synthetic responses,
validates Finish, checks B's blank independence and logout/Back behavior, captures
screenshots under a new `/tmp/mise-annotation-ui-smoke-*` directory, and stops
the server/browser. Synthetic outputs and screenshots are not committed. The
normal launcher never accepts a synthetic package override.

The application was added after verified research HEAD
`bb918e2544917b2c9637e3ddb275ff8bad564007`. It does not modify that research's
templates, exporters, validators, ledger, seals, checkpoints or manuscript.

### Implementation verification

The final guarded suite passed **95 tests** (70 storage/input/configuration tests
and 25 HTTP/privacy tests), with no failures or skips. The Chromium smoke passed
a full 200-row synthetic submission through the actual frozen v2 validator,
partial-draft reload, Previous navigation, 199-row Finish blocking, explicit
independence confirmation, separate blank B ordering, logout/Back isolation,
30-minute local privacy expiry, and mobile overflow checks; no JavaScript
exceptions were observed. Both the synthetic server and browser were stopped.
Desktop/mobile screenshots were reviewed locally and are not committed.

Read-only validation of the real public inputs passed. All 406 source-package
files retained their pre-build byte hashes; neither a real response workspace
nor human credentials/answers were created. Existing scientific tracked files
were unchanged. The software tests were confined to external synthetic fixtures
and ran with scientific-import and repository scientific-file access guards.
This is interface verification, not evidence of human staffing or an annotation
result. The real human setup and sessions remain for the project lead and raters.
