---
name: run-models-scripts
description: Extract upstream sources and compile domain models, static catalogs, and canonical-key localisation via the Pattern B SDD CLIs.
---

# Run Models Scripts

Extract upstream sources into `data/derived/` and compile `src/ed_models/_generated/` from the repository root:

```bash
# 1. Extract TypeScript journal event interfaces
uv run ed-ts-extract build --source kayahr_ed_journal

# 2. Extract static catalogs and canonical-key localisation mappings
uv run ed-catalog-extract build --source all

# 3. Compile _generated/ modules and derived reference docs, then check zero drift
uv run ed-model-compile build
uv run ed-model-compile check
```

Run `verify-all` after updating catalogs, localisation mappings, or models.
