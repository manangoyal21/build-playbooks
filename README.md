# Build Playbooks and Auto-Ontology

Two related projects for building reliable AI systems: tested playbooks for AI apps that make things up, forget, return broken JSON, misuse tools or need evals, and a pipeline that repairs a knowledge graph. Both run on the Python standard library (3.9 or newer), with nothing to install.

| Path | What it is |
|---|---|
| [`build-playbooks/`](build-playbooks/README.md) | A Claude Code, Grok Build and Antigravity plugin (v0.3.3). A local MCP server offers 15 engineering playbooks backed by quotes from arXiv papers. |
| [`auto-ontology/`](auto-ontology/) | A prototype pipeline that takes a draft ontology, repairs it, removes claims its sources don't support, and exports JSON-LD and Turtle. |
| [`Auto-Ontology-System-Architecture.md`](Auto-Ontology-System-Architecture.md) | The seven-layer design the prototype is based on. |

## Install the plugin

In Claude Code:

```bash
/plugin install build-playbooks --marketplace manangoyal21/build-playbooks
```

For Grok Build, see [the plugin README](build-playbooks/README.md#grok-build).

For Antigravity, clone this repository and run `python3 -I build-playbooks/scripts/install.py`.

## Run the ontology pipeline

```bash
cd auto-ontology
python3 pipeline.py
```

This prints a quality checklist before and after repair (5/10, then 10/10) and rewrites `ontology.jsonld` and `ontology.ttl`.

Leave out the `-I` flag shown in the file's docstring: it stops Python from finding the neighbouring modules.

The draft ontology and its six source passages are sample data written into `pipeline.py`. The prototype does not call a language model.

## Test the plugin

```bash
cd build-playbooks
python3 -I tests/check_layout.py
python3 -I server/check_registry.py --registry registry
python3 -I server/test_client.py
python3 -I tests/test_withheld_texts.py
python3 -I tests/test_search_and_privacy.py
python3 -I scripts/find_eval.py --strict templates/paper_skills_home/cases/*.jsonl
```

See [`TELEMETRY.md`](build-playbooks/TELEMETRY.md) for what the plugin records on your machine.

## License

This repository is under the [MIT License](LICENSE). The papers the plugin quotes belong to their authors and keep their own licenses, listed in [`PAPER-SOURCES.md`](build-playbooks/registry/PAPER-SOURCES.md).
