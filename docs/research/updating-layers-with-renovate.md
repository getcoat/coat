# Updating layers with Renovate

Research for [#6](https://github.com/getcoat/coat/issues/6), feeding [#17](https://github.com/getcoat/coat/issues/17). Checked on 2026-12-28 against Renovate `main` at `f9ee0f0` (latest release: 45.57.0), Forgejo docs v17.0 and the GitHub docs of that day.

## What this changes for the decision

- **Moving the tag is solved everywhere Renovate runs.** Renovate can update a tag in `coat.toml`, and a commit saved beside it. One shared preset holds the config.
- **Running `coat sync` in the same commit needs self-hosted Renovate**, or a paid Mend plan. The free hosted app can't do it on request.
- **With the free hosted app, a second workflow has to run `coat sync` and push.** For that to work without a person, it needs a second credential: the built-in token can't push workflow files, and CI after its push waits for approval.
- **Coat writes CI workflows, so on GitHub the credential needs the "Workflows" permission** in every automatic option. The built-in `GITHUB_TOKEN` can't be given it.
- **On Forgejo the hosted app doesn't exist.** Self-hosted Renovate works there. A workflow which pushes back needs its own access token.
- **A project without CI is a trap for a tag-only update.** Nothing fails, so the pull request can be merged with old generated files. Self-hosted Renovate running `coat sync` avoids this, since the project needs no CI of its own.
- **Updating by hand and a scheduled workflow need the same thing from Coat**: a command which finds the newest tag, writes it and syncs. `coat sync` as described today only does the last part. The Renovate options don't need it.

## Options compared

| | A. Hosted Mend app, free, tag only | B. Self-hosted Renovate runs `coat sync` | C. Renovate moves the tag, a workflow runs `coat sync` | D. Scheduled workflow, no Renovate | E. By hand |
| --- | --- | --- | --- | --- | --- |
| Whole update in one PR | No, a person has to sync on its branch | Yes, in one commit | Yes, in two commits | Yes | Yes |
| Setup per project | App installed, one `extends` line | One `extends` line, or none if the global config holds it | One `extends` line, one workflow, one secret | One workflow, one secret | None |
| Setup once | Preset | Preset, scheduled run, app or token, allowed command | Preset, app or token | App or token | None |
| Permissions | Held by Mend | Contents, pull requests, workflows and [a few more](https://docs.renovatebot.com/modules/platform/github/#running-as-a-github-app), on every repo it covers | Contents and workflows, on one repo | Contents, pull requests and workflows, on one repo | Your own |
| What runs with them | Renovate | Renovate and Coat | Coat, or only `git push` if split in two jobs | Coat, or only the push and PR if split | Coat |
| CI starts by itself | Yes | Yes, with an app token or personal token | Only with an app token or personal token | Only with an app token or personal token | Yes |
| GitHub | Yes | Yes | Yes | Yes | Yes |
| Forgejo | No | Yes | Yes, with self-hosted Renovate | Yes | Yes |
| Project without CI | Merges half an update silently | Works | Needs a workflow | Needs a workflow | Works |
| Notices a new version | Yes | Yes | Yes | Yes | No, a person must look |

The paid Mend plan behaves like B, with the credentials held by Mend and no Forgejo.

## Renovate and `coat.toml`

There is no built-in support for `coat.toml`, so it needs a [custom manager](https://docs.renovatebot.com/modules/manager/regex/). Two types fit:

- `regex` matches text. It can also add a missing commit, if given a template which writes one ([docs](https://docs.renovatebot.com/modules/manager/regex/#digest-pinning)). It depends on the order of keys.
- `jsonata` parses the file as TOML, so the order of keys doesn't matter ([docs](https://docs.renovatebot.com/configuration-options/#custommanagersfileformat)). It updates a commit which is there, but can't add one ([docs](https://docs.renovatebot.com/modules/manager/jsonata/#digest-pinning)).

The datasource is [`git-tags`](https://docs.renovatebot.com/modules/datasource/git-tags/). It takes a full repository URL and works with any git host. For known hosts, GitHub and Forgejo included, it asks the host's API first and falls back to `git ls-remote`.

### The commit beside the tag

- Captured as `currentDigest`, the commit is replaced together with the tag. Renovate then reads the file again and rejects the edit if either value is wrong ([source](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/workers/repository/update/branch/auto-replace.ts#L14)).
- For annotated tags, `git ls-remote` lookups give the commit and not the tag object ([source](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/modules/datasource/git-refs/base.ts#L83)).
- If a tag is moved to another commit, Renovate proposes a separate digest update ([source](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/workers/repository/process/lookup/index.ts#L599)). So a moved tag becomes a visible pull request.
- If `coat sync` runs in the same pull request, it could write the commit itself. Then Renovate only has to know the tag.

### One shared preset

`customManagers`, `packageRules` and `postUpgradeTasks` are normal repository options, so a [preset](https://docs.renovatebot.com/config-presets/) can hold them. Renovate ships [presets with custom managers](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/config/presets/internal/custom-managers.preset.ts) itself. A project then needs one line in `extends`. Presets can live on GitHub, GitLab, Gitea or Forgejo, and can be pinned to a tag.

An example preset. The version of Coat is made up:

```json
{
  "customManagers": [
    {
      "customType": "regex",
      "managerFilePatterns": ["/^coat\\.toml$/"],
      "matchStrings": [
        "(?<depName>[\\w-]+)\\s*=\\s*\\{\\s*git\\s*=\\s*\"(?<packageName>[^\"]+)\"\\s*,\\s*tag\\s*=\\s*\"(?<currentValue>[^\"]+)\"(?:\\s*,\\s*commit\\s*=\\s*\"(?<currentDigest>[a-f0-9]{40})\")?"
      ],
      "datasourceTemplate": "git-tags"
    }
  ],
  "packageRules": [
    {
      "matchFileNames": ["coat.toml"],
      "postUpgradeTasks": {
        "commands": ["uvx getcoat@0.1.0 sync"],
        "executionMode": "branch",
        "installTools": { "python": {}, "uv": {} }
      }
    }
  ]
}
```

The `packageRules` part is only for option B. Where the command isn't allowed, Renovate reports an error on the update ([source](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/workers/repository/update/branch/execute-post-upgrade-commands.ts#L233)). So a mix of hosted and self-hosted repos needs two presets.

## Running a command after an update

[`postUpgradeTasks`](https://docs.renovatebot.com/configuration-options/#postupgradetasks) runs commands after the file is changed and before the commit. New, changed and deleted files all go into that commit. It [was added in February 2020](https://github.com/renovatebot/renovate/commit/5b0c431dce), so any current version has it. Each command must match [`allowedCommands`](https://docs.renovatebot.com/self-hosted-configuration/#allowedcommands). Only the person who runs Renovate can set that list, and it's empty by default.

| Where Renovate runs | Can it run `coat sync`? |
| --- | --- |
| Mend app, free | No. Free users [can't add or request commands](https://docs.renovatebot.com/mend-hosted/faq/#how-can-i-run-arbitrary-commands-through-postupgradetasks) |
| Mend app, open source plan | Only if Mend accepts a request for that command |
| Mend app, paid | Yes, with `RENOVATE_ALLOWED_COMMANDS` |
| Self-hosted as a GitHub Action | Yes. [`RENOVATE_` variables are passed to the container](https://github.com/renovatebot/github-action#environment-variables), so the list can be set in the workflow |
| Self-hosted for Forgejo | Yes. [Forgejo is a supported platform](https://docs.renovatebot.com/modules/platform/forgejo/), with the same options |

The Mend app covers GitHub, GitLab, Bitbucket Cloud and Azure DevOps, [not Forgejo](https://docs.renovatebot.com/mend-hosted/overview/). One run of Renovate has [one platform](https://docs.renovatebot.com/self-hosted-configuration/#platform), so GitHub and Forgejo repos need separate runs.

Things to know for option B:

- **The command can reach Renovate's token.** Most environment variables are hidden from it, but git credentials for the known hosts are passed in so that git works ([command](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/workers/repository/update/branch/execute-post-upgrade-commands.ts#L45), [credentials](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/util/git/auth.ts#L186)). That token can write to every repo in the run. Coat's rule that downloading layers never runs code matters most here.
- **Patterns match anywhere in the command** unless they start with `^` and end with `$` ([source](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/workers/repository/update/branch/execute-post-upgrade-commands.ts#L166)). For the example above: `^uvx getcoat@[0-9.]+ sync$`.
- **Python and uv can be installed on demand** with [`installTools`](https://docs.renovatebot.com/configuration-options/#postupgradetasksinstalltools) in the standard image.
- **A project may need no Renovate config at all.** The global config can hold everything, with [onboarding off and `requireConfig: 'optional'`](https://github.com/renovatebot/github-action#configurationfile).

## A workflow which runs `coat sync` and pushes back

### Which token starts CI

- **GitHub, `GITHUB_TOKEN`:** the push creates CI runs, but they wait until a person with write access approves them ([docs](https://docs.github.com/en/actions/concepts/security/github_token#when-github_token-triggers-workflow-runs)). This is new [since June 2026](https://github.blog/changelog/2026-06-11-bot-created-pull-requests-can-run-workflows-if-approved/), before that nothing ran.
- **GitHub, app token or personal token:** CI starts without approval (same docs page).
- **Forgejo, automatic token:** [no workflow is triggered at all](https://forgejo.org/docs/latest/user/actions/basic-concepts/#automatic-token). It needs an access token saved as a secret.

GitHub apps can now get a token in a workflow [without a stored private key](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/workload-federation-in-github-apps). It's in public preview and only for private apps owned by an organization. Each policy trusts one workflow file on one branch, so it fits a scheduled run better than a run on pull requests.

### How Renovate treats the pushed commit

Renovate looks at the author and committer of every commit on its branch. An unknown one makes the branch "modified" ([source](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/util/git/index.ts#L986)). Then:

- Renovate [stops updating it](https://docs.renovatebot.com/updating-rebasing/#no-rebasing-if-you-have-made-edits), so there are no conflict fixes and no newer version in that PR.
- Renovate [doesn't automerge it](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/workers/repository/update/pr/automerge.ts#L102).

There are two ways around it. The workflow's email can go in [`gitIgnoredAuthors`](https://docs.renovatebot.com/configuration-options/#gitignoredauthors), which a preset can hold. Or the workflow commits with the same email as Renovate, which is possible when both use one self-hosted app.

Then Renovate may rebuild the branch from scratch and drop the synced files. That push starts the workflow again, which adds them back. It doesn't loop as long as a second `coat sync` changes nothing, as then there is nothing to commit.

### Is write access safe there

- **`pull_request` is enough.** Renovate's branches are in the same repo, so the job can have secrets and a write token. Pull requests from forks get [a read-only token and no secrets](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request).
- **`pull_request_target` isn't needed, and is a risk.** GitHub warns against running pull request code with it, and now [blocks it by default in public repos](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target).
- **The write token can be kept away from Coat.** One job runs `coat sync` with a read-only token and saves the diff. A second job applies the diff and pushes, and runs nothing else.
- **On Forgejo the `permissions` key is ignored** ([docs](https://forgejo.org/docs/latest/user/actions/github-actions/)), so a job can't be made read-only this way.
- The job should run only for Renovate's branches in the same repo. The version of Coat must be pinned, since it runs next to a write token.

## Generated workflow files

On GitHub, a push which changes `.github/workflows` needs an extra permission:

- An app needs ["Workflows"](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app). A classic personal token needs the [`workflow` scope](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps).
- `GITHUB_TOKEN` [has no such permission in its list](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions). So it's enough only for layer updates which don't touch workflows.
- The Mend app [already has it](https://docs.renovatebot.com/security-and-permissions/#global-permissions). Renovate also lists it for self-hosted apps.
- Without it, GitHub rejects the push. Renovate [only logs a warning and skips the branch](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/util/git/error.ts#L95), so an update can go missing quietly.

Forgejo's [token scopes](https://forgejo.org/docs/latest/user/authentication/token-scope/) list no separate one for workflow files, only write access to the repository.

## A scheduled workflow without Renovate

A workflow runs on a schedule, moves the tag, runs `coat sync` and opens a pull request. It has the same token rules as above, plus:

- With `GITHUB_TOKEN`, opening pull requests must be [allowed in the repo settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository#preventing-github-actions-from-creating-or-approving-pull-requests). It's off by default for new personal repos.
- In public repos, GitHub [turns schedules off after 60 days without activity](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). Small finished projects could stop getting updates.
- Forgejo [supports schedules](https://forgejo.org/docs/latest/user/actions/reference/#onschedule) too.
- Finding the newest tag, reusing an open pull request and closing old ones is our own code, which Renovate already has.

It runs only on trusted code from the default branch, so it has no pull request risk.

## A small project without CI

A person runs one command, looks at the diff and commits. It needs no token or permission and works on any host. Two things are missing today: a command which also moves the tag, and any notice that a new version exists. Commit hooks could still catch a tag which was changed without a sync.

## What was run and what was only read

Run locally, on a made-up `coat.toml` in an empty folder:

- The pattern above, in Node and in ripgrep's default engine. Like Renovate's RE2, that engine has no lookahead or backreferences.
- It found both sources with a tag, with and without a commit. It skipped a local path and a branch.
- A small script replaced the tag and commit the way Renovate's source does. The result was valid TOML with only those values changed.
- It found nothing when `tag` came before `git`, or when the source was its own `[sources.name]` table. So the regex needs Coat to fix the format, or the `jsonata` type has to be used.

Everything else is from docs and source. Renovate itself was not run, so the full preset, `installTools` with uv and the `jsonata` type are untested. No pull request or workflow was created.

## Not established

- Which commands the free Mend app already allows. The list [isn't documented](https://docs.renovatebot.com/mend-hosted/hosted-apps-config/#allowed-post-upgrade-commands) and is only in its logs. `coat sync` can't be assumed to be there.
- Whether Mend would accept a request to allow `coat sync` for an open source project.
- Whether Forgejo's automatic token can write in a pull request from the same repo. One docs page says [only forks lose write access](https://forgejo.org/docs/latest/user/actions/basic-concepts/#automatic-token), another says [every `pull_request` run does](https://forgejo.org/docs/latest/user/actions/security/#pull-requests). It wouldn't start CI either way.
- Whether the Renovate GitHub Action itself runs on a Forgejo runner. Running Renovate's container image directly is the other way, also not tried.
