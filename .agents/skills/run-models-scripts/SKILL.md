---
name: run-models-scripts
description: Regenerate model definitions and domain catalogs using ed-models/scripts/.
---

# Run Models Scripts

Execute the catalog and model extraction scripts from the repository root:

```bash
.venv/bin/python scripts/compile_catalogs.py
.venv/bin/python scripts/extract_models.py
```

Run `verify-all` after updating catalogs or models.
