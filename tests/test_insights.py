import json

from lakewatch.stats import insights


def test_insights_are_written_and_consistent(demo_cfg):
    items = insights.run(demo_cfg)
    ids = {i["id"] for i in items}
    assert {"coverage", "funnel", "split", "persistent", "steepest", "region", "flip", "rain"} <= ids
    s = json.loads((demo_cfg.path("processed") / "summary.json").read_text())
    split = next(i for i in items if i["id"] == "split")
    assert f"{s['significant_decline']} of {s['lakes_trend_tested']}" in split["text"]
    md = (demo_cfg.path("figures").parent / "INSIGHTS.md").read_text()
    assert "LakeWatch insights" in md and "P1_winners_and_losers.png" in md


def test_poster_figures_exist(demo_cfg):
    from lakewatch.viz import gallery
    r = gallery.run(demo_cfg)
    for f in ("P1_winners_and_losers.png", "P2_year_by_year.png", "P3_before_after_poster_lakes.png"):
        assert (demo_cfg.path("figures") / f).exists(), (f, r["skipped"])
