# Demo Python Shop

This project is a small, deliberately flaky Python shop project used to demonstrate flaky test detection.

The flakiness in the tests is intentional and planted for educational purposes:
- `test_flaky_random`: Uses random.random() in production code.
- `test_flaky_timing`: Relies on time-sensitive reservation logic.
- `test_flaky_shared_state`: Relies on global state that persists between tests.
- `test_flaky_order`: Depends on execution order for shared state.
