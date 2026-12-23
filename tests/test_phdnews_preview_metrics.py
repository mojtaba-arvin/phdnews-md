import unittest

from scripts.phdnews_preview_metrics import summarize


def sample(seconds, *, created_at="2026-12-23T09:00:00+00:00", **changes):
    value = {
        "status": "success",
        "deployment_verified": True,
        "cache_hit": True,
        "build_mode": "incremental",
        "changed_path_count": 1,
        "renderer_version": "0.3.0",
        "runner_active_seconds": seconds,
        "runner_to_live_seconds": seconds + 10,
        "queue_seconds": 10,
        "created_at": created_at,
    }
    value.update(changes)
    return value


class PreviewDeploymentMetricsTests(unittest.TestCase):
    def test_waits_until_twenty_comparable_warm_samples(self):
        result = summarize([sample(i + 1) for i in range(19)], "0.3.0")
        self.assertEqual(result["status"], "pending")
        self.assertEqual(result["sample_count"], 19)
        self.assertIsNone(result["p95_runner_active_seconds"])

    def test_uses_nearest_rank_p95_for_twenty_samples(self):
        result = summarize(
            [sample(i + 1, created_at=f"2026-12-23T09:{i:02d}:00+00:00") for i in range(20)],
            "0.3.0",
        )
        self.assertEqual(result["status"], "measured")
        self.assertEqual(result["p95_runner_active_seconds"], 19.0)
        self.assertTrue(result["objective_met"])

    def test_reports_objective_miss(self):
        result = summarize([sample(61 + i) for i in range(20)], "0.3.0")
        self.assertFalse(result["objective_met"])

    def test_excludes_full_builds_and_cache_misses(self):
        values = [sample(i + 1) for i in range(18)]
        values += [sample(5, build_mode="full"), sample(6, cache_hit=False)]
        result = summarize(values, "0.3.0")
        self.assertEqual(result["sample_count"], 18)
        self.assertEqual(result["status"], "pending")

    def test_excludes_empty_change_sets_and_failed_deployments(self):
        values = [sample(i + 1) for i in range(18)]
        values += [
            sample(5, changed_path_count=0),
            sample(6, status="failure"),
        ]
        result = summarize(values, "0.3.0")
        self.assertEqual(result["sample_count"], 18)

    def test_excludes_unverified_deployments(self):
        values = [sample(i + 1) for i in range(19)]
        values.append(sample(3, deployment_verified=False))
        self.assertEqual(summarize(values, "0.3.0")["sample_count"], 19)

    def test_uses_only_the_current_renderer_version(self):
        values = [sample(i + 1) for i in range(19)]
        values.append(sample(2, renderer_version="0.2.9"))
        self.assertEqual(summarize(values, "0.3.0")["sample_count"], 19)

    def test_p95_uses_active_runner_time_not_queue_delay(self):
        values = [sample(5, runner_to_live_seconds=500, queue_seconds=495) for _ in range(20)]
        result = summarize(values, "0.3.0")
        self.assertEqual(result["p95_runner_active_seconds"], 5.0)

    def test_uses_the_latest_twenty_samples(self):
        values = [sample(1, created_at=f"2026-12-23T08:{i:02d}:00+00:00") for i in range(20)]
        values += [sample(70, created_at=f"2026-12-23T09:{i:02d}:00+00:00") for i in range(20)]
        result = summarize(values, "0.3.0")
        self.assertEqual(result["sample_count"], 20)
        self.assertEqual(result["p95_runner_active_seconds"], 70.0)


if __name__ == "__main__":
    unittest.main()
