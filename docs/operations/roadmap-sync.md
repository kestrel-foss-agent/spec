# Overnet roadmap sync

The workflow adds missing open issues and pull requests (including drafts)
from public, active repositories under `overnet-project` to the
[Overnet Roadmap](https://github.com/orgs/overnet-project/projects/2). It
discovers repositories on each hourly run. It does not move, close, remove,
reopen, or set statuses on cards. The board's built-in workflows can assign
**Todo** to new cards and **Done** when an issue closes or a PR merges.

## One-time owner setup

1. [Register an organization-owned GitHub App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app).
   Disable its webhook. Give it organization **Projects: Read and write** and
   repository **Issues: Read-only** and **Pull requests: Read-only**. Leave
   other permissions unset except the required **Metadata: Read-only**.
2. [Install the App on the organization](https://docs.github.com/en/apps/using-github-apps/installing-your-own-github-app).
   Select **All repositories** to cover future repositories without another
   setup step. This grants the App read access to those resources in private
   repositories too, even though the sync never queries them. For a narrower
   installation, select the public repositories and add future public
   repositories to the installation when needed.
3. Generate an App private key. Store its complete PEM in the
   `overnet-project/spec` Actions secret `ROADMAP_APP_PRIVATE_KEY`. Then set the
   Actions variable `ROADMAP_APP_CLIENT_ID` to the App's client ID. Never put the
   key in the repository, chat, or a workflow log.
4. In **Actions → Sync Overnet Roadmap**, run it from the default branch with
   **Add missing items** unchecked to preview. Check the proposed additions.
   Run it with the box checked for an immediate sync. Set the Actions variable
   `ROADMAP_SYNC_ENABLED` to `true` to enable hourly writes. Remove that variable
   to pause the hourly sync without deleting the App credentials.

The public repository and issue inventories use unauthenticated GitHub REST
requests. Only the requests to the GitHub Projects API carry the App token.
If GitHub rejects a page or returns a rate-limit response, the job fails before
adding cards from an incomplete inventory. An interrupted write can leave
already-added cards in place; the next run picks up what is still missing.
The comparison includes archived cards, so a still-open issue you archived
is not added again. An issue or PR opened and closed between hourly runs
may not appear: the board is an open-work queue, not a complete event log.

Run the offline tests without an App or a token:

```sh
python3 -B -m unittest discover -s tools/t -p 'test_roadmap_sync.py'
```
