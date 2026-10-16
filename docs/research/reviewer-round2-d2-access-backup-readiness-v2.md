# D2 access and backup readiness update v2

Prepared 2026-10-16 (Asia/Seoul; observations retain UTC timestamps).
Status: **READINESS PREPARATION — D2 EXECUTION BLOCKED**.

The author confirms that the two annotators are the author and one labmate,
two distinct humans intending to complete their 200-item forms independently
with separate accounts and without sharing judgments. This updates the staffing
record to **AUTHOR CONFIRMED**. It does not establish completion, observed
independence or browser-only access. The author explicitly reports that access
has not been verified and no backup destination is confirmed. The response is
retained exactly in the private [v2 evidence directory](../../artifacts/research/reviewer_round2_d2_readiness_update_v2/author_response_record.json).
It grants readiness work, not scientific execution or changes to the ongoing
annotation service.

The prior [readiness report](reviewer-round2-d2-readiness-v1.md), preparation,
sequencing amendment and evidence manifest remain unchanged. This additive
update records new information without rewriting that historical audit.

## Observed access boundary

The annotation service is PID 36371, UID/GID 0, listening on
`127.0.0.1:8765`. Its actual workspace uses the launcher default:
`data/reviewer_round2_experiment_d_v1/annotations/human_responses_local`.
That directory, both role directories and `annotations/private` are owned by
root with mode `0700`. The source requires private files to use `0600`; this
audit did not inspect the files inside the live response store. Direct POSIX
ACL queries found no extended access/default ACL on the five sampled parent
and private-root directories. This is a local filesystem observation, not a
cloud IAM, storage-client, SSH-identity or control-plane access audit.

Application routes derive the role from the authenticated session. State,
images, saves, finish and completed downloads are role restricted; the
annotation application has no D2-output or arbitrary-filesystem route. Host,
Origin, CSRF, session expiry, private-file and stale-revision checks are present.
Cookies use HttpOnly and SameSite=Strict; Secure is false for the loopback HTTP
deployment. See [route implementation](../../src/mise/annotation_ui_app.py), line 211.

**One operator session is active at a time.** A new successful login replaces
the previous session, including when the other annotator signs in from another
browser. Separate accounts therefore do not provide simultaneous sessions on
this instance. Preserve the current workflow: save and sign out before handing
over this instance; no session was terminated by this audit. See
[session implementation](../../src/mise/annotation_ui_app.py), line 31.

The application controls do not protect either person's responses or future
D2 results from the owning UID, root, a storage administrator, or a tool with
equivalent file access. This project assistant itself executes as UID 0. The
author is also an annotator, so owner-only D2 files under the current project
account are not a boundary that excludes the annotator-author. Separate browser
passwords are not separate OS privileges. The proposed D2 runner's `0700`/`0600`
output modes remain useful against ordinary unrelated accounts, but are
insufficient to establish this study's required exclusion.

**`annotator_access_isolated` remains false.** No claim is made that either human
has viewed prohibited material or that annotation contamination occurred. Exact
human access through SSH, VS Code, notebooks, agents, shared mounts, repository
artifacts and administrative consoles remains to be documented. The full
[access audit](../../artifacts/research/reviewer_round2_d2_readiness_update_v2/access_audit.json)
states the observed facts and limitations.

## Required restrictions before early D2 execution

| Principal | Intended access |
| --- | --- |
| Each human annotator | Own authenticated browser role and own locally protected downloads only; no other person's responses, private maps, scientific outcomes, logs or backup keys. |
| Annotation service | Dedicated service identity with only its public packages and private response workspace after a separately coordinated handoff; no D2 result mount or dashboard. The current service is unchanged. |
| D2 worker | Independently controlled scientific host/account with frozen sources/models/assets and its restricted output directory; no human response workspace. |
| Non-annotating custodian | Controls scientific output storage, access policy, snapshots and recovery keys. Neither annotator may retain an administrative path around the restriction. |
| Author during annotation | Preparation and lifecycle counts only, without task-success totals, predictions, images, traces or derived effects. |

The preferred arrangement is a **segregated D2 host and backup destination
controlled by a lab administrator who is not either annotator**. Exclude both
humans from its terminal, cloud console, container administration, attached
volumes, agent/notebook tools, logs, dashboards, CI artifacts and decryption
keys. Do not push D2 outcome artifacts into a repository or artifact store either
annotator can read while blinding is required. Reviewed authority/source
publication and outcome publication have different access requirements.

For annotation access, retain loopback binding and use a restricted encrypted
forwarding route. If OpenSSH is used, a separately reviewed tunnel-only policy
can combine local forwarding to `127.0.0.1:8765` (`PermitOpen`),
`AllowTcpForwarding local`, `MaxSessions 0`, and disabling TTY, agent/X11,
stream-local and remote forwarding. OpenSSH documents that `MaxSessions 0`
blocks shell/subsystem sessions while permitting forwarding. Existing keys,
groups, other login paths and effective server policy must also be checked;
restricting one tunnel does not revoke another privileged identity.
[OpenSSH server documentation](https://man.openbsd.org/sshd_config.5).

Before marking isolation verified, the custodian must enumerate both humans'
actual privileges and demonstrate denied access using harmless synthetic
canaries with the same access policy, without logging into the live annotation
accounts or exposing private data. Record effective identity, tested access
paths, deny results, storage/IAM policy and custody attestation. No chmod,
credential change, firewall edit, migration or restart was performed here.
If protected custody cannot be established, D2 stays stopped while eligibility
and authorization are resolved; owner-only files are not a substitute.

## Measured backup scope and capacity

The bounded capacity scan used `lstat`/`scandir`, not payload reads or model,
image, response or outcome parsing. The retained final scan excluded private
workspaces/maps, dependency caches and one unrelated root archive. Its exact
exclusions and the discontinued preliminary metadata-walk limitation are
recorded in the [capacity audit](../../artifacts/research/reviewer_round2_d2_readiness_update_v2/backup_capacity.json).
Private bytes remain unknown, rather than estimated from response counts.

| Measured scope | Apparent bytes | Regular files |
| --- | ---: | ---: |
| Retained non-private baseline | 123,816,747,586 | 31,994 |
| D1 retained data plus complete D model directory | 89,721,581,778 | 4,955 |
| Broader D evidence, code/Git/assets and original input directories | 100,440,561,744 | 18,800 |
| Ten selected D2 checkpoint payloads | 457,497,325 | 10 |

The scopes overlap; they must not be summed. Smaller filename-defined scopes
have not been proved dependency complete, so the provisional retention budget
uses the full 123.82 GB baseline. Source allocation reports 123,824,646,144
bytes. The storage is a Ceph mount at `/root/project`, device `0:579`,
filesystem ID `18446744069635633143`. Its approximately 307.89 TB available
capacity is shared filesystem capacity, not a project quota, reservation,
persistent independent backup or restore proof. Backend replication is not
proof of a separate recoverable backup.

Reserve a **provisional 25 GB engineering allowance for future D2 outputs**.
It is not a measured output size or a hard upper bound: logs and integrity
evidence vary. Existing six-cell commissioning directories contain only
8,760–26,092 bytes each and empty logs; multiplying them by 900 cannot establish
scientific storage requirements. The preparation guard's 5 GB free-space check
is likewise not a backup-capacity guarantee. No scientific episode or new
commissioning worker was launched for this estimate.

Request **at least 500 GB usable private off-host quota provisionally**, with
the final quota satisfying this conservative no-compression/no-deduplication
planning formula:

`required bytes = 2.5 × (123,816,747,586 + 25,000,000,000 + P)`

`P` is the private and other required excluded material, to be measured by its
authorized custodian. The factor budgets two full generations and 25% margin.
With `P=0`, the lower bound is 372,041,868,965 bytes. A 500 GB quota accommodates
up to 51,183,252,414 additional private bytes under that formula; it must grow
if the measured scope, overhead or retention requires more. None is reserved.
A full local staging archive would need additional local capacity; direct
streaming avoids assuming a second complete archive fits locally. Runtime,
render-library and reproducible-environment installation space is separate.

## Proposed secure backup arrangement and acceptance checks

Use institution-managed private storage in a documented different failure
domain, with a dedicated custodian account and encrypted transport. A practical
option is a client-encrypted restic repository over SFTP; store the encryption
secret through a protected secret mechanism and retain recovery access with
the non-annotating custodian. Do not share secrets in chat, Git or annotator
browser storage. [Restic repository documentation](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html).

Retain versioned copies and independent delete protection or an offline copy.
The working host should not be able to erase every recovery copy. Encryption
alone is not deletion protection. CISA recommends encrypted offline backups and
regular restoration checks.
[CISA backup guidance](https://www.cisa.gov/stopransomware/ransomware-guide).

Separate scientific-evidence and private-annotation backup repositories/access
policies. Do not sweep the live human workspace into a broad repository backup.
The current guide requires both annotators to sign out and the server to stop
before copying the entire private workspace consistently. That is a **future
coordinated window**, not an action taken or requested during ongoing work here.
An alternative snapshot procedure needs its own consistency review. Keep the
entire original workspace, not a hand-selected subset of drafts or receipts;
validate a restored private copy only under the appropriate custodian's access.

Before a backup PASS, record the destination, custodian, failure domain,
persistence, measured usable quota, included/excluded paths, snapshot IDs,
manifest hashes, access-denial evidence and recovery-key custody. Verify full
stored data, then perform an isolated restore and compare restored scientific
hashes with their frozen descriptors without deserializing models or inspecting
outcomes. For restic, ordinary `check` is not the full-data check;
`check --read-data` reads all repository pack data. A restore drill is a separate
step. [Integrity checks](https://restic.readthedocs.io/en/stable/045_working_with_repos.html),
[restore documentation](https://restic.readthedocs.io/en/stable/050_restore.html).

Measure actual transfer throughput and verify the backup schedule can preserve
completed-cell evidence without competing with annotation. Do not infer a
backup duration from theoretical link speed. No backup software was installed,
repository initialized, data copied, credentials changed or destination
contacted by this audit. **Backup remains PENDING.**

## Verification and next prerequisite

Forty-two existing synthetic annotation access tests passed in 46.275 seconds,
using external temporary fixtures. Guards denied real repository data/artifact
access, scientific imports, live network connections and subprocesses. They
cover role access, CSRF/Host/Origin, sessions, private permissions and stale
writes; they establish application behavior on fixtures, not actual human
privileges. The prior 149 D2 preparation/statistical tests remain the previous
unchanged-code validation; they were not unnecessarily repeated.

All 24 prior preparation-evidence entries and 234 bound source/asset entries
were reverified unchanged. HEAD remains
`c7afc27b8c5651ac149a0a45482b01ff37628179` on `research-paper`.
The original dirty working tree is preserved. Live `research/main` verification
again failed authentication. The pending preparation still reports incompatible
runtime versions, no activated authority and no scientific D2 namespace.
No new checkpoint deserialization, inference, model training, effect analysis
or scientific attempt occurred. Assigned/attempted/completed/technical-missing/
integrity-failed counts remain **900/0/0/0/0**.

The next prerequisite is a named non-annotating custodian, a verified human
access inventory and an actual private backup destination/quota. The machine
readable [requirements](../../eval/research/reviewer_round2_d2_access_backup_requirements_v2.yaml)
remain proposed operational conditions, not a changed scientific protocol or
execution authority. Matching runtime, resource reservation, separate explicit
scientific approval, committed/pushed authority and authenticated live-private-
remote verification remain required. No approval is inferred from the author's
readiness response.

The [v2 evidence manifest](../../artifacts/research/reviewer_round2_d2_readiness_update_v2/evidence_manifest.json)
binds this report, proposed requirements, author response, source/permission
audit, capacity measurement and synthetic-test records. All additions remain
local and uncommitted; no private response payload is included.
