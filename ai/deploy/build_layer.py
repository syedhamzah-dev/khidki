# -*- coding: utf-8 -*-
"""Build AWS Lambda layers: dist/khidki_rules_layer.zip and dist/khidki_ai_layer.zip."""
import os
import zipfile

DEPLOY_DIR = os.path.dirname(os.path.abspath(__file__))
AI_DIR = os.path.dirname(DEPLOY_DIR)
REPO_ROOT = os.path.dirname(AI_DIR)
DIST_DIR = os.path.join(AI_DIR, "dist")


def _add_dir(zf: zipfile.ZipFile, src_dir: str, arc_prefix: str) -> None:
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache", ".venv", "dist", "whisper")]
        for fn in files:
            if fn.endswith((".pyc", ".pyo")):
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, src_dir)
            zf.write(full, os.path.join(arc_prefix, rel).replace("\\", "/"))


def build() -> tuple[str, str]:
    os.makedirs(DIST_DIR, exist_ok=True)
    rules_zip = os.path.join(DIST_DIR, "khidki_rules_layer.zip")
    with zipfile.ZipFile(rules_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        _add_dir(zf, os.path.join(AI_DIR, "khidki_rules"), "python/khidki_rules")
        _add_dir(zf, os.path.join(AI_DIR, "registry"), "python/registry")

    ai_zip = os.path.join(DIST_DIR, "khidki_ai_layer.zip")
    with zipfile.ZipFile(ai_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        _add_dir(zf, os.path.join(AI_DIR, "khidki_ai"), "python/khidki_ai")
        _add_dir(zf, os.path.join(AI_DIR, "prompts"), "python/prompts")
        _add_dir(zf, os.path.join(AI_DIR, "lexicon"), "python/lexicon")
        _add_dir(zf, os.path.join(AI_DIR, "tools"), "python/tools")
        knowledge_dir = os.path.join(AI_DIR, "knowledge")
        if os.path.isdir(knowledge_dir):
            _add_dir(zf, knowledge_dir, "python/knowledge")
        models_dir = os.path.join(AI_DIR, "models")
        if os.path.isdir(models_dir):
            _add_dir(zf, models_dir, "python/models")
        zf.write(os.path.join(AI_DIR, "dataset", "utterances.json"), "python/dataset/utterances.json")
        zf.write(os.path.join(AI_DIR, "dataset", "block_probes.json"), "python/dataset/block_probes.json")
        for rel in ("shared/contracts/parsed_response.schema.json", "shared_contracts/parsed_response.schema.json"):
            schema_path = os.path.join(REPO_ROOT, rel)
            if os.path.exists(schema_path):
                zf.write(schema_path, "shared/contracts/parsed_response.schema.json")
                break

    for path in (rules_zip, ai_zip):
        sz_kb = os.path.getsize(path) / 1024.0
        print(f"Built {path} ({sz_kb:.1f} KB)")
    return rules_zip, ai_zip


if __name__ == "__main__":
    build()
