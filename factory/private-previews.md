# Private pull request previews

For new projects, use GitHub Actions to build and test each pull request. For a
previewable web application, give each eligible PR a private, verified preview with an authorized
provider. The human owner alone merges. Keep production delivery, live data and application
credentials outside the build and publishing jobs. This guide grants no permissions and installs no
workflow.

## Set up the target project

1. Fill out the delivery section of [the project standard](templates/project.md).
   Identify the protected base branch, human merger, build command, required
   checks, artifact and preview audience. Record unsupported capabilities or
   an approved alternative. A library can use build and test checks without a URL.
2. Commit the factory setup separately before application code. Review workflow
   changes as security-sensitive. Obtain owner authorization for hosted runs,
   quota use, deployment, access rules and permissions before enabling them.
   Bootstrap the trusted workflows on protected `main` before expecting previews.
3. Protect `main` with required PRs and trusted checks. Restrict updates to the
   human owner, disable automatic merge and remove bot bypasses. Verify the
   repository plan and actual protections. Report enforcement gaps explicitly.
4. Use an isolated preview origin and dedicated preview resources. Configure
   the preview provider to deny access outside the approved audience **before
   uploading any files**. Cover every reachable hostname, including deployment
   aliases and provider defaults, or disable them. Verify policy coverage and
   unauthenticated denial. If protection cannot be proved, keep the build local
   or in an authorized private artifact store. Never substitute a public URL.

## Runtime data access

Choose the access model for each environment with the owner. Record synthetic,
isolated or shared data and the permitted read and write operations. Development
and previews may use production data, including writes, only with explicit
authorization covering the environment, principals, records, operations and
consequences. Use a trusted service that enforces these limits independently
of PR code. Check identity, scope, auditing, rollback and external side effects.
Test permitted and denied actions with designated records. Confirm the owner
accepts exposure of any returned data to the preview revision. Revoke temporary
access on retirement. Keep production credentials and privileged sessions
outside untrusted clients and jobs. If required access is unavailable, report
the affected journey as blocked.

## Static application pattern

Rushcast uses a recorded map with Cloudflare and Cloudflare Access as an
example. When a project adopts Cloudflare, make the official `cloudflare`
skill available in the target project's Codex session before Cloudflare work.
Use the reviewed standalone skill and its companion files in
`.agents/skills/cloudflare/`, or use Cloudflare's Codex plugin if its MCP
integration is separately authorized. Start a fresh target session and
verify that Codex discovers the skill. [Cloudflare's installation guide](https://github.com/cloudflare/skills#installing)

In this example, an eligible PR comes from the same repository, targets
`main` and remains open at the tested head revision.

| Stage | Trigger and authority | Required behavior |
| --- | --- | --- |
| Build | `pull_request`, read-only contents, disposable runner | Check out the exact PR head without persisting credentials. Install locked dependencies, build with synthetic data, test the built output and upload only the static files from a passing run. Never pass preview secrets, live captures or production bindings. |
| Publish | A separate trusted `workflow_run` on `main` after the named build completes | Verify the triggering workflow identity, successful conclusion, event, repository, PR association, current head SHA and artifact identity against GitHub metadata. Download only that run's artifact. Skip forks, closed PRs, stale revisions and ambiguous matches. |
| Review | Successful private deployment | Verify the private URL denies anonymous access and the intended reviewer can load the expected revision. Update one PR link with the revision, URL and check results. Keep provider tokens, signed URLs and session information out of comments and logs. |
| Retire | Trusted PR close or merge handler | Recheck closed state and remove only the matching PR deployment, aliases and stale link. Serialize publish and cleanup by repository and PR. Repeat safely after failures and report any orphaned deployments. Keep access protection until removal is confirmed. |

Use a GitHub Environment restricted to the protected `main` branch for deployment
credentials. Scope the deployment credential to preview resources. Pin actions and
deployment tooling to reviewed versions. Grant only the job permissions needed
for reading runs and PRs, deploying and updating the link. Keep comment writes
separate from untrusted builds. Use trusted workflow code for cleanup too.

Treat the artifact as untrusted content. Verify its digest, type, file allowlist,
paths and size limits. Reject links, executable server code, deployment config
and routing overrides. Never check out the PR, execute its scripts, restore its
cache or use its configuration in a privileged job. Serve browser code on a
separate origin with no production sessions or shared privileged cookies.
Recheck the PR head and access policy immediately before publishing. Reconcile
a concurrent close or new commit before posting the URL.

## Demonstrate the boundary

Use a synthetic PR to show the intended reviewer a private, working page.
Verify a failed build, changed head, missing access rule and untrusted artifact
each prevent publication. Verify closure removes the URL. Record each run,
revision, access result and cleanup outcome in the handoff. Missing credentials
or a failed private preview must remain visible as a blocked step.

Keep [protected factory acceptance](workflow.md) independent of the PR build and
preview. Only the protected verifier and authenticated reviews can establish
acceptance. A preview URL or passing build cannot authorize a merge.
