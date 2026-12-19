import unittest
from concurrent.futures import ThreadPoolExecutor

from backend.store import Store


class StoreConcurrencyTests(unittest.TestCase):
    def test_parallel_reads_and_writes_never_lose_a_profile(self):
        # The pages load profile, checks and expenses at the same time, so reads
        # must not race on the shared SQLite connection.
        store = Store(":memory:")

        def work(index):
            if index % 10 == 0:
                with store.editing("pekerja") as profile:
                    profile["next_id"] = profile.get("next_id", 1) + 1
                return True
            return store.get("pekerja") is not None

        with ThreadPoolExecutor(16) as pool:
            results = list(pool.map(work, range(2000)))
        self.assertTrue(all(results))


if __name__ == "__main__":
    unittest.main()
