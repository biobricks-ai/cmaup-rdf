#!/usr/bin/env python3
"""Code-only CMAUP RDF transformation; source redistribution rights are unstated."""
import argparse,json,re
from pathlib import Path
from urllib.parse import quote
import pyarrow.parquet as pq
from rdflib import Literal,URIRef
from rdflib.namespace import DCTERMS,RDF,RDFS,SKOS
from rdflib.plugins.serializers.nt import _quoteLiteral
BASE="https://biobricks.ai/cmaup/";PROV="http://www.w3.org/ns/prov#";DATASET=URIRef(BASE+"dataset/v2.0-2024");IK=re.compile(r"^[A-Z]{14}-[A-Z]{10}-[A-Z]$")
TABLES=("plants","ingredients","targets","ingredient_target_activity","plant_ingredient","ingredient_oral_bioavailability","plant_target_disease_deg","plant_clinical_trials","plant_disease")
PREDICTION="ingredient_oral_bioavailability";CURATED={"plants","ingredients","targets","plant_ingredient"};EXPERIMENTAL="ingredient_target_activity"
def present(v):return v is not None and str(v).strip() not in ("","nan")
def nt(v):return f"<{v}>" if isinstance(v,URIRef) else _quoteLiteral(v)
def emit(f,s,p,o):f.write(f"{nt(s)} {nt(p)} {nt(o)} .\n");return 1
def slug(v):return quote(str(v).strip(),safe="")
def stats(pf):
 out={x:0 for x in pf.schema.names}
 for rg in range(pf.metadata.num_row_groups):
  rows=pf.metadata.row_group(rg).num_rows
  for i,k in enumerate(pf.schema.names):
   st=pf.metadata.row_group(rg).column(i).statistics;out[k]+=rows-(st.null_count if st else 0)
 return out
def entity(row,table,i):
 for key,prefix in (("Plant_ID","plant"),("Ingredient_ID","ingredient"),("np_id","ingredient"),("Target_ID","target"),("NCT_ID","clinical-trial")):
  if present(row.get(key)):return URIRef(BASE+prefix+"/"+slug(row[key]))
 return URIRef(BASE+table+"/row/"+str(i))
def convert(src,out,report,max_rows=None):
 out.parent.mkdir(parents=True,exist_ok=True);report.parent.mkdir(parents=True,exist_ok=True);c={"source_rows":0,"converted_rows":0,"source_nonempty_cells":0,"mapped_nonempty_cells":0,"excluded_nonempty_cells":0,"triples":0,"n_hexane_ingredient_rows":0};by={}; exclusions={};hexid="NPC150271"
 def ex(k,n=1):exclusions[k]=exclusions.get(k,0)+n;c["excluded_nonempty_cells"]+=n
 with out.open("w") as f:
  for t in ((DATASET,RDF.type,URIRef(PROV+"Entity")),(DATASET,DCTERMS.source,URIRef("https://bidd.group/CMAUP/")),(DATASET,DCTERMS.rights,Literal("Copyright BIDD/NUS; redistribution license unstated"))):c["triples"]+=emit(f,*t)
  for table in TABLES:
   pf=pq.ParquetFile(src/(table+".parquet"));non=stats(pf);c["source_rows"]+=pf.metadata.num_rows;c["source_nonempty_cells"]+=sum(non.values());by[table]={"source_rows":pf.metadata.num_rows,"source_nonempty_cells":sum(non.values()),"converted_rows":0}
   selected=[]
   for batch in pf.iter_batches(batch_size=2048):
    for row in batch.to_pylist():
     ishex=hexid in (row.get("Ingredient_ID"),row.get("np_id"))
     if max_rows is None or by[table]["converted_rows"]<max_rows or ishex:selected.append(row);by[table]["converted_rows"]+=1
     if max_rows is not None and by[table]["converted_rows"]>=max_rows and table not in ("ingredients","plant_ingredient","ingredient_oral_bioavailability"):break
    if max_rows is not None and by[table]["converted_rows"]>=max_rows and table not in ("ingredients","plant_ingredient","ingredient_oral_bioavailability"):break
   for i,row in enumerate(selected,1):
    s=entity(row,table,i);typ=BASE+("PredictedOralBioavailability" if table==PREDICTION else "ReferenceBackedActivityMeasurement" if table==EXPERIMENTAL else "CuratedCMAUPRecord" if table in CURATED else "CMAUPAssociation");c["triples"]+=emit(f,s,RDF.type,URIRef(typ));c["triples"]+=emit(f,s,URIRef(PROV+"wasDerivedFrom"),DATASET)
    for k,v in row.items():
     if not present(v):continue
     if k=="smiles_valid":ex("build-derived-smiles-valid");continue
     obj=Literal(v);pred=URIRef(BASE+"property/"+slug(k.lower().replace(" ","-")))
     if k in ("Species_Tax_ID","Genus_Tax_ID","Family_Tax_ID"):obj=URIRef("https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id="+str(int(v)))
     elif k=="Plant_ID":obj=URIRef(BASE+"plant/"+slug(v))
     elif k in ("Ingredient_ID","np_id"):obj=URIRef(BASE+"ingredient/"+slug(v))
     elif k=="Target_ID":obj=URIRef(BASE+"target/"+slug(v))
     elif k=="NCT_ID":obj=URIRef("https://clinicaltrials.gov/study/"+str(v))
     elif k=="Uniprot_ID":obj=URIRef("https://www.uniprot.org/uniprotkb/"+str(v))
     elif k in ("pubchem_cid",) and float(v).is_integer():obj=URIRef("https://pubchem.ncbi.nlm.nih.gov/compound/"+str(int(v)))
     elif k in ("chembl_id","ChEMBL_ID"):obj=URIRef("https://www.ebi.ac.uk/chembl/explore/compound/"+str(v))
     elif k=="InChIKey" and IK.fullmatch(str(v)):obj=URIRef("https://biobricks.ai/compound/inchikey/"+str(v))
     elif k=="Reference_ID" and row.get("Reference_ID_Type")=="PMID":obj=URIRef("https://pubmed.ncbi.nlm.nih.gov/"+str(v)+"/")
     c["triples"]+=emit(f,s,pred,obj);c["mapped_nonempty_cells"]+=1
    if hexid in (row.get("Ingredient_ID"),row.get("np_id")):
     c["n_hexane_ingredient_rows"]+=1;chem=URIRef("https://biobricks.ai/compound/inchikey/VLKZOEOYAKHREP-UHFFFAOYSA-N")
     for x in ("https://pubchem.ncbi.nlm.nih.gov/compound/8058","https://identifiers.org/cas/110-54-3","https://comptox.epa.gov/dashboard/chemical/details/DTXSID0021917"):c["triples"]+=emit(f,chem,SKOS.exactMatch,URIRef(x))
   c["converted_rows"]+=len(selected);mapped=sum(sum(present(v) for v in r.values()) for r in selected);excluded=sum(non.values())-mapped;ex("bounded-validation-build",excluded) if excluded else None
 r={**c,"source_tables":9,"table_coverage":by,"field_disposition_coverage":(c["mapped_nonempty_cells"]+c["excluded_nonempty_cells"])/c["source_nonempty_cells"],"record_coverage":c["converted_rows"]/c["source_rows"],"explicit_exclusions":exclusions,"evidence_classes":{"curated_source_records":sorted(CURATED),"reference_backed_measurements":[EXPERIMENTAL],"predictions":[PREDICTION],"derived_associations":["plant_target_disease_deg"],"reported_associations":["plant_clinical_trials","plant_disease"]},"identifier_limitations":["Gene symbols are retained as labels only; CMAUP provides no NCBI Gene IDs.","UniProt IDs and NCBI taxonomy IDs are canonicalized where supplied."],"rights_status":"code-only: redistribution license unstated; no RDF artifact may be published without BIDD/NUS permission"};report.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n");return r
def main():
 p=argparse.ArgumentParser();p.add_argument("--source-dir",type=Path,default=Path("/mnt/raid2/biobricks/cmaup/brick"));p.add_argument("--output",type=Path,default=Path("brick/cmaup-rdf.nt"));p.add_argument("--coverage",type=Path,default=Path("reports/source-coverage.json"));p.add_argument("--max-rows",type=int);a=p.parse_args();print(json.dumps(convert(a.source_dir,a.output,a.coverage,a.max_rows),indent=2))
if __name__=="__main__":main()
