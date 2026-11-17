# Shot spec (JSON)

A spec describes one film: a set, actors with paths, timed shots with camera rigs, and the prompt
information. Claude Code writes these; Blender opens them (panel 1 > "Ouvrir un projet JSON") and the
CLI builds them (`scripts/bd build spec.json --out DIR`).

## Coordinates (important)

The engine uses the convention of the three.js engine it was ported from:

- metres and seconds;
- **Y is up**, the ground is the **X/Z** plane;
- a ground point is `[x, z]`, a 3D point is `[x, y, z]`;
- `yaw` is in **degrees**; yaw 0 faces **+Z**, yaw 90 faces +X;
- an angle *round the subject* (`deg` in a frame) is measured from where the subject faces:
  0 = in front, 90 = its left, 180 = behind, -90 = its right.

Blender shows the same scene with Z up: engine (x, y, z) is Blender (x, -z, y).

## Two forms

### 1. A template (the quickest)

```json
{"template": "CAM42-DroneDive", "aspect": "21:9", "fps": 24,
 "set": {"kit": "city", "seed": 3},
 "prompt": { ... see below ... }}
```

`set` is optional (default: the template's own set). `actors_override` can rename or retint actors:
`{"ALEX": {"name": "Maya"}}`.

### 2. A custom film

```json
{
  "title": "Rooftop - the decision",
  "aspect": "21:9",            // 21:9, 16:9, 4:3, 1:1, 3:4, 9:16
  "fps": 24,
  "set": {"kit": "rooftop", "seed": 4, "scale": 1.0},
  "objects": [{"type": "box", "at": [x, y, z], "size": [w, h, d], "yaw": 0, "label": "car"}],
  "actors": [ ... ],
  "shots": [ ... ],
  "prompt": { ... }
}
```

Set kits: `lab` (plaza with a colonnade; the templates' default), `avenue`, `road`, `studio`,
`city`, `corridor`, `pillars`, `stairs`, `arena`, `rooftop` (roof at y = 0, the street 60 m below,
the parapet at z = 12.2), `canyon`, `empty`. The centre of every kit is kept clear for the action.

## Actors

```json
{"id": "MAYA", "name": "Maya", "kind": "human", "height": 1.78, "tint": "red",
 "path": [{"t": 0, "at": [0, 2], "yaw": 0}, {"t": 6.5, "at": [0, 10.6]}],
 "acts": [{"kind": "crouch", "t0": 3.0, "t1": 4.2}],
 "look": "SAM"}
```

- `kind`: `human` (a striped pill), or `prop` with `model` (`suitcase`, `car`, `statue`, `monolith`,
  `crate`, `barrel`, `doorway`, `pine`, `ship`) and `size` [w, h, d], or `flyer`.
- `tint`: label colour, in this order for people: red, yellow, green, blue, magenta, orange, cyan.
- `path`: timed marks. The body walks between them on a smooth curve; it stands still before the
  first and after the last. Speed = distance / time (walk ~1.4 m/s, jog ~3, sprint ~5+).
  The heading follows the motion; a `yaw` on a mark turns the body when it stands there.
  `at` can be `[x, y, z]` for jumps, flyers, objects on a table.
- `acts`: `kneel`, `crouch`, `sit`, `fall` (the pill tips over), with `t0`, optional `t1`, `ease`.
  Pills have no limbs: hands, punches, gestures go in the prompt's `performance`.
- `look`: another actor id; the head (facing) turns most of the way to them.

## Shots

```json
{"start": 0, "end": 7, "subject": "MAYA", "label": "35mm ORBIT",
 "camera": {"rig": "orbit", "frame": {"size": "MS", "mm": 35, "deg": 20, "rise": 0},
            "a0": 20, "a1": 140, "hold": 0.6}}
```

Several shots in a row are cuts (one Blender camera each, switched by timeline markers).
`frame` = the planned framing: `size` (ECU, CU, MCU, MS, MWS, FS, WS, EWS, INSERT), `mm` (lens),
`deg` (angle round the subject), `rise` (metres above/below eye level), `at` (screen position of the
eyes, [-1..1, -1..1]). The framer computes the distance from size and lens.
`t0`/`t1` default to the shot's start/end; `hold` = seconds held still at each end of the move.

| rig | parameters | what it does |
|---|---|---|
| `locked` | frame, t | framed once, never moves |
| `pan_with` | frame, t, lag | fixed position, head follows the subject |
| `zoom` | frame, mm_end, t | camera still, lens changes (crash zoom: short t0..t1) |
| `tilt_reveal` | pos, from, to, mm | fixed head turns from point to point |
| `truck` | a, b, dir, mm, look | slides a to b, aim parallel (or on `look`) — parallax |
| `dolly` | frame, size_end | push in / pull out along one line |
| `dolly_zoom` | frame (size, mm, deg), mm1 | vertigo: lens and distance driven together |
| `orbit` | frame, a0, a1, rise1 | arc round the subject (deg), optional rise |
| `crane` | frame, rise0, rise1, dist1 | arm up/down, `dist1` swings out (x start distance) |
| `follow` | frame (deg 180 behind, 0 leading), lag | Steadicam |
| `track_side` | frame, side (1/-1), lead | travels alongside |
| `ots` | over (actor), onto, mm, side, back, off, drift | over the shoulder |
| `whip` | a (camera), b (camera), at, dur | hold on a, whip to b at time `at` |
| `chase` | back, up, mm, side, lag | chase drone behind and above |
| `fpv` | back, up, mm, weave | FPV drone, banks into turns |
| `chain` | segments [{from, camera}], blend | one take: moves blended into each other |
| `spline` | keys [{t, pos, look, mm}] | programmed path through points |
| `snorricam` | off [x, y, z], mm | rig on the body, facing back at the face |
| `dive` | a, b, mm0, mm1 | drop or dive with gravity's ease |
| `pov` | mm, bob, look_down, turn {from, to, t0, t1} | the subject's eyes |

Any rig also takes `"shake": 1..6` (handheld: 1 calm, 3 run-and-gun, 6 impact) and
`"roll": 14` or `"roll": {"from": 0, "to": 16, "t0": 0.3, "t1": 6.7}` (degrees).

Points (`pos`, `a`, `b`, `from`, `to`, spline `pos`) are `[x, y, z]` or
`{"actor": "MAYA", "mark": "eye"|"top"|"sole", "t": 0, "offset": [0, 0.5, 0]}`;
`look` can also be an actor id (its eyes, moving).

## Prompt information (English: it goes to Seedance as is)

```json
"prompt": {
  "goal": "optional: one or two sentences; default from the template",
  "place_short": "a rooftop high above a city at dusk",
  "place": "the real place: materials, colours, light, haze, wear",
  "set_real": "what the grey set pieces really are",
  "characters": {"MAYA": {"description": "a woman in her late twenties...", "wardrobe": "...",
                           "face_image": false, "face_traits": "short black hair"}},
  "props": {"CASE": "a battered brown leather suitcase"},
  "performance": "what they do and feel: a motive and a change; no timestamps, no camera words",
  "dialogue": [{"who": "MAYA", "line": "Not today.", "shot": 1, "delivery": "quietly"}],
  "sound": "wind across the roof and the city's hum",
  "mood": "tense and resolved",
  "mood_image": false
}
```

The builder writes the six blocks with the locked sentences and runs the gate (`bd prompt SPEC`).
Avoid: "still / motionless / frozen" (statues), "tripod" (gets drawn), round brackets (music syntax),
durations / aspect ratios / resolutions (request settings), film or franchise names (copyright filter).
