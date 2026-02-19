from src.providers.router import ProviderRouter


class StubProvider:
    def __init__(self, responses):
        self.responses = responses
        self.calls = 0

    def call(self, messages):
        idx = min(self.calls, len(self.responses) - 1)
        self.calls += 1
        return self.responses[idx]


def test_router_escalates_after_unparseable_local_retries():
    local = StubProvider(["nope", "still bad", "again bad"])
    remote = StubProvider(['{"message_to_user":"ok","shell_commands":[],"file_edits":[]}'])
    router = ProviderRouter(local, remote)

    raw, source = router.call([{"role": "user", "content": "hi"}], context={})

    assert source == "remote"
    assert '"message_to_user"' in raw
    assert local.calls == 3
    assert remote.calls == 1


def test_router_escalates_on_uncertainty():
    local = StubProvider(["I am not sure"])
    remote = StubProvider(['{"message_to_user":"ok","shell_commands":[],"file_edits":[]}'])
    router = ProviderRouter(local, remote)

    _, source = router.call([{"role": "user", "content": "hi"}], context={})

    assert source == "remote"


def test_router_escalates_on_keywords():
    local = StubProvider(['{"message_to_user":"ok","shell_commands":[],"file_edits":[]}'])
    remote = StubProvider(['{"message_to_user":"remote","shell_commands":[],"file_edits":[]}'])
    router = ProviderRouter(local, remote)

    raw, source = router.call(
        [{"role": "user", "content": "hi"}],
        context={"user_text": "need final customer-ready output"},
    )

    assert source == "remote"
    assert "remote" in raw
