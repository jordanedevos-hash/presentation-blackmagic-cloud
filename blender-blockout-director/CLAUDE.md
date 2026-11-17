# Blockout Director — notes for Claude Code

- Making a cinema shot / camera move / Seedance reference: follow `.claude/skills/plan-cinema/SKILL.md`.
- Layout: `blockout_director/engine/` (pure Python camera engine + `templates/`), `blockout_director/blender/`
  (bpy: sets, pills, build, render), `prompt.py` (six-block prompt + gate), `tein.py` (API client),
  `addon.py` (Blender UI), `cli/bd.py` (CLI), `docs/SPEC.md` (JSON format).
- Engine coordinates are Y-up (three.js convention); Blender conversion is in `blender/build.py` (`to_bl`).
- Tests: `python tests/test_engine.py` (no Blender), `python tests/run_tests.py --render` and
  `python tests/check_ui.py` (need `bpy`). Run them before committing.
- Never send anything to Tein (it costs money) unless the user explicitly asked; `tein-send` needs `--yes`.
- Credit: the engine, templates, rules and prompt wording are ported from Sirio Berati's MIT repo (NOTICE.md).
