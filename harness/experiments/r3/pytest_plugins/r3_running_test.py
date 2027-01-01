"""R4 (harness version 2, every arm): records the test that is running, so a test run stopped by its timeout can name
it. Loaded with `-p r3_running_test` from this directory (`pybuild.PyEnv.run_test`); it writes one line, the test's
node id, to the file named by `R3_RUNNING_TEST_FILE` when each test starts. It changes no test and no outcome.
Standard pytest hook only; no dependency."""
import os


def pytest_runtest_logstart(nodeid, location):
    path = os.environ.get("R3_RUNNING_TEST_FILE")
    if path:
        try:
            with open(path, "w", encoding="utf8") as fh:
                fh.write(nodeid)
        except OSError:
            pass
