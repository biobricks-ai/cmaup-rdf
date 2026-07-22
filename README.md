# cmaup-rdf

Code-only RDF transformation for CMAUP v2.0 (2024). It models plants, ingredients, targets, reference-backed activity measurements, predicted oral bioavailability, and provenance across all nine source tables. Predictions, curation flags, measured activities, DEG-derived associations, and reported clinical/disease associations remain distinct evidence classes.

The CMAUP download is marked © BIDD/NUS and offers free downloads, but no explicit redistribution or commercial-use license was found. Generated RDF must not be published until the publisher provides written permission. This repository therefore contains transformation code, tests, and health reports only.

Canonical links are emitted for supplied NCBI Taxonomy, PubChem CID, InChIKey, UniProt, ChEMBL, PubMed, and ClinicalTrials.gov identifiers. CMAUP supplies gene symbols but not NCBI Gene IDs, so gene symbols remain source labels rather than invented Gene links.

n-Hexane is `NPC150271`, PubChem CID 8058, and `VLKZOEOYAKHREP-UHFFFAOYSA-N`. It has two plant links, one predicted oral-bioavailability row, and no target-activity rows.

Run `dvc repro validate-code-only` for the standard output-free validation pipeline. For an authorized local transformation test, run `python stages/convert.py --max-rows 100` and `pytest -q`. Coverage audits all 3,379,281 source rows and counts every nonempty cell as mapped or explicitly excluded. The DVC stage intentionally declares no output, so it cannot publish or cache derived CMAUP data.
