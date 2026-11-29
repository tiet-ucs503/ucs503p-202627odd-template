# CUAD v1 (download separately)

Run `python -m scripts.download_cuad` from the `code/` directory. The script
downloads the official 105.9 MB CUAD v1 archive from Zenodo, verifies the
publisher-provided MD5, rejects unsafe ZIP paths, and extracts it here.

The archive is not committed to Git. CUAD is released under CC BY 4.0. Attribute
The Atticus Project and cite Hendrycks et al., “CUAD: An Expert-Annotated NLP
Dataset for Legal Contract Review” (NeurIPS 2021) in reports that use it.

The benchmark loader reads the official training annotations only to count
category support and reads the official test annotations for retrieval metrics.
Keep the test set held out from playbook/query/threshold tuning.
