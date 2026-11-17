# Notice

This add-on ports to Python and Blender the camera engine, the shot templates, the staging rules and the
prompt wording of:

**AI filmmaking camera control with Seedance 2.5** — Copyright (c) 2026 Sirio Berati (TEIN AI)
https://github.com/sirioberati/ai-filmmaking-camera-control-seedance-2-5 — MIT License

Ported parts (rewritten, not copied as code):

- the shot-size framer (`engine/framer.py` from `engine/cinematic/src/framer.ts`);
- the camera rigs (`engine/rigs.py` from `engine/cinematic/src/kit/rigs.ts`);
- actor paths, heading and body heights (`engine/actors.py` from `kit/actors.ts`, `kit/rig.ts`);
- the speed ramp and path helpers (`engine/core.py` from `kit/stage.ts`, `util.ts`, `templates/action.ts`);
- the template library, names, intents and numbers (`engine/templates/` from `src/templates/*.ts`);
- the lab, avenue, road and studio sets (`blender/sets.py` from `templates/lab.ts`, `action.ts`, `oners.ts`);
- the six-block prompt structure, the locked sentences and the gate's word lists (`prompt.py` from
  `docs/prompt-anatomy.md`, `tools/seedance/gallery_v4.py`, `tools/seedance/qa_gate_common.py`);
- the Tein request fields and billing rule (`tein.py` from `docs/tein-endpoint.md`, `docs/tein/`).

Not ported: the captured motion clips and the CC0 rig by Quaternius, the film camera paths (E.T. dataset),
Remotion, and the templates that depend on them or on location-specific sets.

The MIT License of the original work:

```
MIT License

Copyright (c) 2026 Sirio Berati

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Seedance is a model by ByteDance; Tein is a third-party service. This project is not affiliated with either.
