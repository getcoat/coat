# Triage Labels

The skills speak in terms of seven canonical triage roles: five states and two categories. This file maps those roles to the actual label strings used in this repo's issue tracker.

| Label in mattpocock/skills | Label in our tracker | Meaning                                  |
| -------------------------- | -------------------- | ---------------------------------------- |
| `needs-triage`             | `needs-triage`       | Maintainer needs to evaluate this issue  |
| `needs-info`               | `needs-info`         | Waiting on reporter for more information |
| `ready-for-agent`          | `ready-for-agent`    | Fully specified, ready for an AFK agent  |
| `ready-for-human`          | `ready-for-human`    | Requires human implementation            |
| `wontfix`                  | `wontfix`            | Will not be actioned                     |
| `bug`                      | `type: bug`          | Something isn't working                  |
| `enhancement`              | `type: feature`      | New capability or improvement            |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table.

Edit the "Label in our tracker" column to match whatever vocabulary you actually use.

## Other labels

Labels outside the triage roles, applied alongside them.

| Label                | Meaning                                                                        |
| -------------------- | ------------------------------------------------------------------------------ |
| `type: docs`         | Documentation only                                                             |
| `type: chore`        | Maintenance, CI, deps, refactoring                                             |
| `type: security`     | Security issue                                                                 |
| `priority: critical` | Production outage, security vulnerability, data loss                           |
| `priority: high`     | Blocks a release or major workflow                                             |
| `priority: medium`   | Should be addressed this cycle                                                 |
| `priority: low`      | Nice to have, no urgency                                                       |
| `priority: backlog`  | Acknowledged but not scheduled                                                 |
| `status: blocked`    | Waiting on something outside this tracker: another team, a vendor, credentials |
| `epic`               | Parent issue, such as a milestone, grouping sub-issues of several types        |
| `duplicate`          | This issue or pull request already exists                                      |
| `invalid`            | Not a bug, can't reproduce, or user error                                      |

An issue carries one `type:` label. `type: docs`, `type: chore` and `type: security` stand in for the category role when they fit better than bug or feature. An issue blocked by another issue in this tracker uses an issue dependency (see `issue-tracker.md`), not `status: blocked`.
