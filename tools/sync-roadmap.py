#!/usr/bin/env python3
"""Add missing public Overnet issues and pull requests to project #2."""
import argparse
import json
import os
import re
import sys
from urllib.error import URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ORG = "overnet-project"
PROJECT = 2
HOST = "https://api.github.com"
BOARD = """
query($org: String!, $number: Int!, $cursor: String) {
  organization(login: $org) {
    projectV2(number: $number) {
      id public closed
      items(first: 100, after: $cursor, archivedStates: [NOT_ARCHIVED, ARCHIVED]) {
        nodes { content { ... on Issue { id } ... on PullRequest { id } } }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""
ADD = """
mutation($board: ID!, $content: ID!) {
  addProjectV2ItemById(input: {projectId: $board, contentId: $content}) {
    item { id }
  }
}
"""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class GitHub:
    def __init__(self, token):
        self.token = token
        self.opener = build_opener(NoRedirect())

    def request(self, url, payload=None):
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.netloc != "api.github.com" or parts.fragment:
            raise ValueError("Unexpected GitHub API URL")
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "overnet-roadmap-sync"}
        data = None
        if payload is not None:
            if url != f"{HOST}/graphql" or not self.token:
                raise ValueError("Project API requires a GitHub App token")
            headers.update(Authorization=f"Bearer {self.token}", **{"Content-Type": "application/json"})
            data = json.dumps(payload).encode("utf-8")
        with self.opener.open(Request(url, data=data, headers=headers), timeout=20) as response:
            return json.load(response), response.headers.get("Link", "")

    def public_list(self, path):
        url = HOST + path
        seen = set()
        while url:
            if url in seen:
                raise ValueError("GitHub REST pagination repeated a page")
            seen.add(url)
            data, links = self.request(url)
            if not isinstance(data, list):
                raise ValueError("Expected a GitHub REST list")
            yield from data
            # GitHub may paginate repository issues using a numeric repository ID.
            matches = re.findall(r'<([^>]+)>;\s*rel="next"', links)
            if links.count('rel="next"') != len(matches) or len(matches) > 1:
                raise ValueError("Cannot determine the next GitHub REST page")
            url = matches[0] if matches else None

    def graphql(self, query, **variables):
        result, _ = self.request(HOST + "/graphql", {"query": query, "variables": variables})
        if result.get("errors") or not isinstance(result.get("data"), dict):
            raise ValueError("GitHub Project API rejected the request; check the app installation and permissions")
        return result["data"]


def inventory(api):
    items = {}
    for repository in api.public_list(f"/orgs/{ORG}/repos?type=public&per_page=100"):
        if (repository["private"] is not False or repository["visibility"] != "public"
                or repository["archived"] or repository["disabled"]):
            continue
        name = repository["name"]
        if repository["owner"]["login"].lower() != ORG or not re.fullmatch(r"[\w.-]+", name, re.ASCII):
            raise ValueError("Unexpected repository in organization inventory")
        if name in {".", ".."}:
            raise ValueError("Unexpected repository name")
        # The issues endpoint includes PRs, but can be unavailable when
        # issues are disabled. Such repositories can still have open PRs.
        endpoint = "issues" if repository["has_issues"] else "pulls"
        path = f"/repos/{ORG}/{quote(name, safe='')}/{endpoint}?state=open&per_page=100"
        for item in api.public_list(path):
            if item["state"] != "open":
                raise ValueError("Unexpected closed item in open-item inventory")
            number = item["number"]
            if type(number) is not int or number < 1 or not item["node_id"]:
                raise ValueError("Invalid issue or pull request identity")
            kind = "pull" if endpoint == "pulls" or "pull_request" in item else "issues"
            # Never use returned issue text or arbitrary URLs in the workflow log.
            items[item["node_id"]] = f"https://github.com/{ORG}/{name}/{kind}/{number}"
    return items


def current_board(api):
    board_id = None
    known, cursors = set(), set()
    cursor = None
    while True:
        board = api.graphql(BOARD, org=ORG, number=PROJECT, cursor=cursor)["organization"]["projectV2"]
        if not board or board["public"] is not True or board["closed"] or not board["id"]:
            raise ValueError("Expected the open public Overnet Roadmap project")
        if board_id is not None and board["id"] != board_id:
            raise ValueError("The roadmap changed during pagination")
        board_id = board["id"]
        for node in board["items"]["nodes"]:
            content = node["content"] if node else None
            if content and content.get("id"):
                known.add(content["id"])
        page = board["items"]["pageInfo"]
        if not page["hasNextPage"]:
            return board_id, known
        cursor = page["endCursor"]
        if not cursor or cursor in cursors:
            raise ValueError("GitHub Project pagination did not advance")
        cursors.add(cursor)


def synchronize(api, apply):
    # Complete both inventories before adding anything, including when a later
    # repository or board page hits the rate limit.
    board_id, known = current_board(api)
    missing = {id_: url for id_, url in inventory(api).items() if id_ not in known}
    print(f"{len(missing)} open public Overnet items missing from the roadmap.")
    for id_, url in sorted(missing.items(), key=lambda row: row[1]):
        if apply:
            # GitHub returns the existing project item if added concurrently.
            # Do not write status or other fields, even on the returned item.
            result = api.graphql(ADD, board=board_id, content=id_)
            if not result["addProjectV2ItemById"]["item"]["id"]:
                raise ValueError("GitHub did not confirm the roadmap addition")
            print(f"On roadmap: {url}")
        else:
            print(f"Would add: {url}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Add missing items; defaults to preview.")
    args = parser.parse_args()
    try:
        synchronize(GitHub(os.environ.get("ROADMAP_TOKEN")), args.apply)
    except (URLError, TimeoutError, ValueError, KeyError, TypeError) as exc:
        # Do not log unchecked server content, request headers or secrets.
        detail = f"HTTP {exc.code}" if hasattr(exc, "code") else type(exc).__name__
        sys.exit(f"Roadmap sync failed ({detail}); check GitHub availability, rate limits and app permissions.")


if __name__ == "__main__":
    main()
