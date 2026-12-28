# Projects in one repo inherit nothing from each other

A project can be inside of another one, e.g. a package in an app's repo, but some things exist once per repo, like the git hook and CI. So each project lists all of its own layers, and a file belongs to the deepest project which contains it. A layer marks its repo-wide parts, and the repo gets them once if any project picks that layer.

## Considered options

- **The inner project gets the outer layers and adds to them**: shorter, but a package would get the service layer of its app, so it'd need a way to drop layers. ESLint worked like this and removed it, as people got settings from files they didn't know about
- **It gets them only without a list of its own**: adding the first layer would silently drop all the others
- **Checks of the outer project run on inner files too**: the same file is checked twice, maybe with different rules or versions
- **Only the project in the root brings repo-wide parts**: a repo with only `backend/` and `frontend/` has no such project
- **A separate list of layers for the repo**: a layer with both kinds of parts has to be listed twice, and if you forget one, its checks are missing

## Consequences

- When the root gets a new layer, nothing tells that the inner projects don't have it. Lists with a name, which projects can share, can be added later without breaking anyone
- ty and similar tools check the whole folder, so Coat has to give their configs the folders of inner projects to exclude
- Adding a layer to one project can add checks for the whole repo
- Repo-wide checks use tools of the first project which brings them, so with several lock files the order of projects can change the version
- Repo-wide files can't use facts, as each project has its own. They use only variables set for the whole repo
