import importlib.util
from pathlib import Path
ROOT=Path(__file__).parents[1];s=importlib.util.spec_from_file_location("c",ROOT/"stages/convert.py");M=importlib.util.module_from_spec(s);s.loader.exec_module(M);SRC=Path("/mnt/raid2/biobricks/cmaup/brick")
def test_bounded_all_tables_evidence_and_hexane(tmp_path):
 r=M.convert(SRC,tmp_path/"x.nt",tmp_path/"r.json",2);t=(tmp_path/"x.nt").read_text()
 assert r["source_tables"]==9 and r["source_rows"]==3379281 and r["field_disposition_coverage"]==1
 assert r["n_hexane_ingredient_rows"]==4
 assert "PredictedOralBioavailability" in t and "ReferenceBackedActivityMeasurement" in t
 assert "VLKZOEOYAKHREP-UHFFFAOYSA-N" in t and "pubchem.ncbi.nlm.nih.gov/compound/8058" in t
 assert "clinicaltrials.gov/study/" in t and "cmaup/target/NPT" in t
def test_rights_and_identifier_boundaries(tmp_path):
 r=M.convert(SRC,tmp_path/"x.nt",tmp_path/"r.json",1);t=(tmp_path/"x.nt").read_text()
 assert r["rights_status"].startswith("code-only")
 assert any("no NCBI Gene IDs" in x for x in r["identifier_limitations"])
 assert "uniprot.org/uniprotkb/" in t and "creativecommons.org" not in t
