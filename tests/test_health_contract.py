import json
from pathlib import Path
R=Path(__file__).parents[1]
def test_health():
 s=json.loads((R/"health/source-audit.json").read_text());o=json.loads((R/"health/ontology-policy.json").read_text());c=json.loads((R/"health/source-coverage.json").read_text())
 assert s["redistribution"]=="blocked pending written permission"
 assert o["prediction_separated"] and o["new_classes"]<=5
 assert c["source_tables"]==9 and c["field_disposition_threshold"]==1.0
def test_code_only_pipeline_and_permission_gate():
 pipeline=(R/"dvc.yaml").read_text();ignore=(R/".gitignore").read_text();readme=(R/"README.md").read_text()
 assert "validate-code-only:" in pipeline and "cmd: pytest -q" in pipeline
 assert "outs:" not in pipeline and "brick/" in ignore
 assert "blocked pending written permission" in json.loads((R/"health/source-audit.json").read_text())["redistribution"]
 assert "must not be published until" in readme
