# GitHub PR Reviewer

Preview a code review for an open pull request in a selected public GitHub repository. Forge collects the evidence, runs your configured reviewer, and saves the proposed decision and cited findings in **Runs → preview**. The plugin cannot post reviews, comments, replies, or approvals. A human checks the evidence and posts any review directly on GitHub.

Start with a public test repository and a dedicated Forge actor. Read the [data and runner requirements](#data-and-runner-boundary) before enabling a run.

## Prepare the service account

Use a Forge build that includes [GitHub plugin installation and targeted workflows](https://github.com/soulsteads/soulsteads-agent-forge/pull/130), PostgreSQL, Git 2.31+, OpenSSL and Python 3.10+ with SQLite on Linux. The setup commands also use `jq`. Run the commands from the repository root. The Forge service needs read access to the package, and HTTPS access to github.com and api.github.com.

1. Choose an existing Forge runner profile. The default name is `pr-review`. Generic ACP, OpenCode ACP, Soulsteads ACP and Forge's native Codex, Claude Code, OpenCode, Pi and Soulsteads adapters all use the same read-only harness step. Configure model access in Forge. For a generic ACP process, an example entry under `runners` is

   ```json
   {
     "pr-review": {
       "adapter": "acp",
       "executable": "/opt/bin/copilot",
       "args": ["--acp"],
       "permission_mode": "read-only",
       "timeout_seconds": 300
     }
   }
   ```

   While Forge is stopped, allow the reviewing actor the types `workflow`, `harness` and `plugin.github-pr-reviewer` and the capabilities `read`, `register`, `execute`, `schedule` and `plugins`. Use a dedicated trusted actor. Restart Forge with its existing home and database.

2. Create a [GitHub App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app) with **Contents → Read-only** and **Pull requests → Read-only**. Metadata read is automatic. Leave webhooks disabled unless choosing event delivery below. Install it only on the selected public repositories. Record the numeric App ID and download a private key. The plugin requests a short-lived, repository-specific read token for GitHub metadata. The Git clone and fetch are anonymous.

3. As the Forge service user, create the following private files once. Substitute the downloaded key path. Keep existing settings on upgrades.

   ```sh
   dir="$HOME/.config/soulsteads/github-pr-reviewer"
   install -d -m 700 "$dir"
   install -m 600 /path/to/downloaded-app.pem "$dir/app.pem"
   install -m 600 github-pr-reviewer/config.example.json "$dir/config.json"
   ```

   Edit `config.json` to set `app_id` and exact `owner/repository` and target branch names. Remove the examples you don't want to review. The plugin uses the service account's OS home independently of `FORGE_HOME`. If upgrading from the earlier PR prototype, remove the old `publish` and `approve` keys and downgrade the App to read-only before enabling this build. Those keys are rejected; there is no publication mode.

## Install from GitHub

The default [package](package) uses the Forge runner named `pr-review`. Review the source first. Set `revision` to the full commit ID of that reviewed checkout (or run the commands directly from it). Rebuild its package and verify it locally before using the digest to check or install from GitHub.

```sh
revision=$(git rev-parse HEAD)
repo="https://github.com/soulsteads/soulsteads-forge-plugins/tree/$revision"
path=github-pr-reviewer/package
soulsteads-forge runners test pr-review
python3 -B github-pr-reviewer/build.py --package
git diff --exit-code -- "$path"
soulsteads-forge plugins check --offline "$path" > review-package.json
pin=$(jq -er .manifest_sha256 review-package.json)
work=$(jq -er '.work[0].work_id' review-package.json)
soulsteads-forge plugins check "$repo" --path "$path" --manifest-sha256 "$pin"
soulsteads-forge plugins install "$repo" --path "$path" --manifest-sha256 "$pin"
soulsteads-forge plugins enable github-pr-reviewer
soulsteads-forge work enable "$work"
soulsteads-forge plugins run github-pr-reviewer pending
```

## Build locally for custom profiles

Skip this section if you installed from GitHub. For older Forge builds that cannot stage a first step with workflow parameters, use `--schedule-only`. That build supports unscoped manual and native scheduled reviews. Use a build with the linked Forge changes for targeted runs, the timer helper and HTTPS installation.

Use the same actor throughout. Replace `pr-review` with your profile name.

```sh
soulsteads-forge runners test pr-review
work=$(python3 github-pr-reviewer/build.py --profile pr-review)
echo "$work"
soulsteads-forge plugins check "$PWD/dist/github-pr-reviewer"
soulsteads-forge plugins install "$PWD/dist/github-pr-reviewer"
soulsteads-forge plugins enable github-pr-reviewer
soulsteads-forge work enable "$work"
soulsteads-forge plugins run github-pr-reviewer pending
```

## Run a preview

Look for `pending` and a repository and PR number. If the result is `idle`, check `errors` and open a small, non-draft PR from a branch in the same repository. Run one preview and inspect **Runs** in Forge.

```sh
soulsteads-forge work run "$work" --key preview-1
```

Open the run's **preview** step and check for `status: preview`, the reviewed `head` and `base`, and the proposed decision and citations. `stale` means the PR or selected policy changed during assessment; do not use the old proposal. Before posting any review, independently verify the current head and base, review the diff and every proposed finding, and check the repository's required CI and reviewer rules. Open the PR in GitHub and submit your own review under your own account. Do not copy a proposal blindly.

A completed preview suppresses identical work. A new head, relevant discussion, title, description or policy change can create a new preview. A base update alone does not enqueue another preview, so always check the displayed base before using a result.

## Optional triggers

Keep the native schedule paused while running your first manual preview. Use the same `work` ID and actor when setting up a trigger. Changing the runner profile creates a new workflow ID; keep the old definition disabled.

For a second independent assessment, build with `--profile pr-review --verifier-profile second-reviewer`. Each profile sees the same packet without the other's answer. An approval recommendation requires two complete approvals. A change-request recommendation requires two complete change requests citing at least one common added line. Disagreements become comment proposals; invalid citations reject the preview. Different profile names do not guarantee independent models or infrastructure. A human still decides what to post.

### Target one pull request

With a Forge build that supports workflow parameters, use the repository and PR number to run one preview. Replace the example values and use a fresh run key:

```sh
printf '%s\n' '{"target":{"repository":"soulsteads/soulsteads-agent-forge","number":129}}' |
  soulsteads-forge work run "$work" --key manual-129-1 --params -
```

Forge's [signed GitHub webhook](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/docs/plugins.md#github-webhook-review-preview) returns a request for human review (`human_review_required`, `executed: false`). It does not start a run. Use the manual command above or the polling options below to run the plugin; do not use a webhook receipt as evidence of a completed preview or passing CI.

### Polling

Choose one polling method.

* **Native Forge schedule.** Resume the five-minute UTC schedule. Replace `operator` with the enabling actor. Each tick reviews at most one PR. Forge runs every step, so idle ticks still invoke each configured runner with an idle packet.

  ```sh
  soulsteads-forge schedules resume "operator.$work"
  ```

* **Skip idle model calls.** Leave that schedule paused. Run `python3 github-pr-reviewer/poll.py` from an existing timer every five minutes with the authenticated Forge CLI in PATH. It checks for pending work before admitting a normal Forge run. Selection is checked again at collection, so overlapping callers may still cause an idle turn. The timer needs no GitHub credential.

* **GitHub CLI discovery.** Run `python3 github-pr-reviewer/poll.py --gh-repo soulsteads/soulsteads-agent-forge` with an authenticated `gh` CLI. It discovers PR numbers, asks the installed plugin to check eligibility, and submits one pending target to Forge. Both timer modes leave the actual review and durable execution in Forge. GitHub CLI discovery checks oldest PRs first; if an unsupported diff repeatedly occupies the first slot, use native polling or target a different PR manually.

Pause the schedule with `soulsteads-forge schedules pause "operator.$work"` or stop the external timer. Allow active runs to finish before disabling or upgrading. To replace a build, disable and uninstall `github-pr-reviewer` through `soulsteads-forge plugins`, then repeat the build and installation steps. Re-enabling resets the schedule to paused.

## Reviewer-only skills

The workflow runs `collect`, then the Forge `assess` harness, optionally a separate
`verify` harness, then `preview`. Both harness steps receive the same trusted
[review guidance](guidance/SOURCES.md). General review always applies to a ready
packet. Rust files and Cargo changes enable Rust rules, relevant Rust changes
add DBOS rules, SQL and PostgreSQL changes enable database rules, and prior
discussion adds feedback guidance. The chosen names appear under `packet.skills`.

The builder embeds five fixed, text-only adaptations in the executable. No global
or agent-home skills are installed. A PR can affect selection through its diff
but cannot supply new instruction text. Build with `python3 github-pr-reviewer/build.py --package`
to refresh the default package after editing source or guidance. Verify with
`soulsteads-forge plugins check --offline github-pr-reviewer/package`.

## What gets reviewed

- Open, non-draft, same-repository PRs on selected branches, excluding the app's own PRs. Both repository records must be explicitly public; private, internal, unknown-visibility, and fork PRs are skipped. Repositories and PRs rotate to spread work across the queue.
- The plugin creates a temporary bare Git clone, fetches the base repository's pull ref, checks both commits and diffs from their merge base. It never checks out files, initializes submodules, installs dependencies or runs PR code. The runner receives a bounded patch, selected small changed files, nearby tests by naming convention, PR text and relevant review history through Forge inputs. The clone is temporary and is not the runner workspace.
- Trusted feedback includes PR author, owner, member and collaborator reviews and inline comments, plus PR conversation comments mentioning the app, e.g. `@forge-reviewer please reconsider`. The preview may address the feedback in its summary. Outstanding human change requests prevent an approval recommendation.
- The reviewer skips binary changes, submodules, LFS pointers, sensitive paths, recognized credential patterns, ambiguous merge bases, patches over 60,000 bytes, more than 80 diff paths, or packets over the input budget. The maximum is 1,000 records per paged endpoint. Check **collect** output and `pending` for errors. Assign skipped reviews to a person. Large repositories may need a longer polling interval to stay within GitHub rate limits and Forge's 300-second plugin deadline.

## Data and runner boundary

- GitHub supplies public PR metadata, discussion, and repository objects. Forge passes the selected evidence to the runner, which may forward it to its configured model provider. Forge can retain inputs and outputs in run artifacts and backups; the provider can retain them under its own policy. Public code and comments can still contain personal information or mistakenly published secrets. The plugin's pattern checks are not redaction and are not a confidentiality guarantee.
- Use a dedicated service account and actor, a confined runner with no unrelated filesystem access or tools, and a provider approved to receive this exact class of data. Permit only the required model endpoint from the runner. Keep the GitHub App key and Forge state out of its readable filesystem. The packet does not include either the key or token. Forge's `read-only` permission mode is **not** an OS sandbox and does not establish those restrictions by itself. Before sending any packet, verify the runner cannot read a harmless canary outside its permitted inputs or reach an unapproved endpoint, and verify retention against your policy. Otherwise keep schedules paused and do not enroll repositories.
- Keep `reviews.sqlite3` private. It stores local run claims and the full validated proposals so replay of the same run can recover a lost response. Keep this state and its backups under the same access and retention policy as Forge run artifacts. Claim leases expire after one hour; keep the combined runner timeouts under that limit. Do not delete old run or effect records from a prototype installation; if you used a write-enabled prototype, pause and remove it through the normal Forge lifecycle and inspect any uncertain effects against GitHub before upgrading.

## Test locally

```sh
./validate.sh
```

Validation uses a local Git repository, simulated GitHub responses and the exact built protocol executable. It checks that the checked-in package is reproducible, rejects the old publish action, and cannot send a GitHub review. It needs no App credentials or model account. It does not qualify an operator’s runner isolation, provider retention or GitHub App deployment.
