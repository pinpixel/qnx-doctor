import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from qnx_doctor.cli import scan
from qnx_doctor.scaffold import scaffold
ROOT = pathlib.Path(__file__).parent.parent
def test_good_example_scores_high():
    d = scan(ROOT/"examples/sensor-hub")
    assert d["qnx_evidence"] and d["realtime_score"] >= 90, d
def test_bad_example_flagged():
    d = scan(ROOT/"examples/bad-realtime")
    rules = {f["rule"] for f in d["findings"]}
    assert {"QNX001","QNX002","QNX003","QNX004"} <= rules, rules
def test_scaffold(tmp_path):
    files = scaffold(tmp_path/"app", "app")
    assert any(f.endswith("main.c") for f in files)
    d = scan(tmp_path/"app"); assert d["realtime_score"] >= 90, d
