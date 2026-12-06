"""Failure-injection helper for kv_load_error.py; start with that script.

vLLM imports this module. It forces an external cache hit so the upstream
example connector attempts a load and reports its simulated failure.
"""

from load_recovery_example_connector import LoadRecoveryExampleConnector


class FailingConnector(LoadRecoveryExampleConnector):
    def _found_match_for_request(self, request):
        return True
