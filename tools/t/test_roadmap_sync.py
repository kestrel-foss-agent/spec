import io
import json
import unittest
from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import Mock

MOD = spec_from_file_location("roadmap", Path(__file__).resolve().parents[1] / "sync-roadmap.py")
roadmap = module_from_spec(MOD)
MOD.loader.exec_module(roadmap)


def repository(name, **changes):
    return dict(name=name, owner={"login": "overnet-project"}, private=False,
                visibility="public", archived=False, disabled=False, has_issues=True) | changes


def item(number, **changes):
    return dict(number=number, state="open", node_id=f"id{number}") | changes


def board(contents, cursor=None, **changes):
    return {"organization": {"projectV2": dict(id="roadmap", public=True, closed=False,
            items=dict(nodes=[{"content": c} for c in contents],
                       pageInfo=dict(hasNextPage=cursor is not None, endCursor=cursor))) | changes}}


class RoadmapSync(unittest.TestCase):
    def fake_api(self):
        api = Mock()
        repos = [repository("irc-server"), repository("future", has_issues=False),
                 repository("archive", archived=True), repository("disabled", disabled=True),
                 repository("private", private=True, visibility="private")]
        api.public_list.side_effect = [repos, [item(1), item(2, pull_request={}, draft=True)], [item(3)]]
        api.graphql.side_effect = [board([{"id": "id1"}, None, {}], cursor="next"),
                                   board([]), {"addProjectV2ItemById": {"item": {"id": "card"}}},
                                   {"addProjectV2ItemById": {"item": {"id": "card2"}}}]
        return api

    def test_preview_includes_draft_and_future_repo_without_changes(self):
        api = self.fake_api()
        with redirect_stdout(io.StringIO()) as out:
            roadmap.synchronize(api, False)
        self.assertIn("Would add: https://github.com/overnet-project/irc-server/pull/2", out.getvalue())
        self.assertIn("Would add: https://github.com/overnet-project/future/pull/3", out.getvalue())
        self.assertEqual(api.graphql.call_count, 2)
        self.assertEqual(api.graphql.call_args.kwargs["cursor"], "next")
        self.assertEqual(api.public_list.call_count, 3)
        self.assertIn("/future/pulls?", api.public_list.call_args.args[0])

    def test_apply_adds_only_missing_items(self):
        api = self.fake_api()
        with redirect_stdout(io.StringIO()):
            roadmap.synchronize(api, True)
        self.assertEqual([c.kwargs for c in api.graphql.call_args_list[2:]],
                         [{"board": "roadmap", "content": "id3"}, {"board": "roadmap", "content": "id2"}])
        self.assertTrue(all(c.args == (roadmap.ADD,) for c in api.graphql.call_args_list[2:]))

    def test_existing_done_and_archived_cards_are_not_added_again(self):
        api = Mock()
        active = board([{"id": "id1"}], cursor="next")
        active["organization"]["projectV2"]["items"]["nodes"][0].update(
            isArchived=False, status="Done"
        )
        archived = board([{"id": "id2"}])
        archived["organization"]["projectV2"]["items"]["nodes"][0]["isArchived"] = True
        api.graphql.side_effect = [active, archived]
        api.public_list.side_effect = [[repository("spec")], [item(1), item(2)]]
        with redirect_stdout(io.StringIO()) as out:
            roadmap.synchronize(api, True)
        self.assertIn("0 open public Overnet items missing", out.getvalue())
        self.assertEqual(api.graphql.call_count, 2)
        for request in api.graphql.call_args_list:
            self.assertIn("archivedStates: [NOT_ARCHIVED, ARCHIVED]", request.args[0])

    def test_incomplete_inventory_does_not_write(self):
        api = self.fake_api()
        api.public_list.side_effect = [[repository("first"), repository("second")],
                                       [item(2)], ValueError("rate limited")]
        with self.assertRaisesRegex(ValueError, "rate limited"):
            roadmap.synchronize(api, True)
        self.assertEqual(api.graphql.call_count, 2)

    def test_closed_or_private_board_does_not_write(self):
        for changes in ({"public": False}, {"closed": True}):
            api = self.fake_api()
            api.graphql.side_effect = [board([], **changes)]
            with self.assertRaisesRegex(ValueError, "public Overnet Roadmap"):
                roadmap.synchronize(api, True)
            api.public_list.assert_not_called()

    def test_repeated_board_cursor_does_not_write(self):
        api = self.fake_api()
        api.graphql.side_effect = [board([], cursor="same"), board([], cursor="same")]
        with self.assertRaisesRegex(ValueError, "pagination did not advance"):
            roadmap.synchronize(api, True)
        api.public_list.assert_not_called()

    def test_rest_paginates_and_refuses_to_follow_off_site_next_link(self):
        api = roadmap.GitHub("app-token")
        api.request = Mock(side_effect=[([1], '<https://api.github.com/p2>; rel="next"'), ([2], "")])
        self.assertEqual(list(api.public_list("/p1")), [1, 2])
        api = roadmap.GitHub("app-token")
        handle = Mock()
        handle.__enter__ = Mock(return_value=handle)
        handle.__exit__ = Mock(return_value=False)
        handle.read.return_value = "[]"
        handle.headers = {"Link": '<https://elsewhere.example/p2>; rel="next"'}
        api.opener = Mock()
        api.opener.open.return_value = handle
        with self.assertRaisesRegex(ValueError, "Unexpected GitHub API URL"):
            list(api.public_list("/p1"))
        self.assertEqual(api.opener.open.call_count, 1)

    def test_authentication_only_on_fixed_graphql_endpoint(self):
        api = roadmap.GitHub("app-token")
        handle = Mock()
        handle.__enter__ = Mock(return_value=handle)
        handle.__exit__ = Mock(return_value=False)
        handle.read.side_effect = [json.dumps([]), json.dumps({"data": {}})]
        handle.headers = {}
        api.opener = Mock()
        api.opener.open.return_value = handle
        api.request(roadmap.HOST + "/repos")
        api.graphql(roadmap.BOARD)
        requests = [call.args[0] for call in api.opener.open.call_args_list]
        self.assertIsNone(requests[0].get_header("Authorization"))
        self.assertEqual(requests[1].get_header("Authorization"), "Bearer app-token")
        with self.assertRaisesRegex(ValueError, "Unexpected GitHub API URL"):
            api.request("https://example.com/graphql", {})
        self.assertEqual(api.opener.open.call_count, 2)
