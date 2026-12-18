# Portable Motion

An offline video QC and repair workstation for Perplexity Portable Computer Local. Designed as an independent hackathon entry. Inspect a clip, compare cadence repair with camera stabilization, and trace each changed frame. The operator keeps the final decision.

## Installation and quick tour

Use Linux with Python 3.11+, system Python 3, FFmpeg 6+, Zenity and a Chromium browser. Start from the extracted project root. For the tested offline GB10 setup, launch.sh creates an isolated environment inheriting the workstation's preinstalled OpenCV and NumPy. On another workstation, prepare an isolated environment first.

    python3 -m venv .venv
    .venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
    chmod +x launch.sh go
    .venv/bin/python -B -m unittest -q
    ./launch.sh

The clean wheel install is an alternative, not a tested download. No packages are installed during review. The optional command `python3 launch_desktop.py` adds Portable Motion to Linux Applications. It opens a terminal for the life of the local server.

**Repair demo** opens the generated landscape. Drag the task into Perplexity Local to begin an independent investigation. Alternatively choose Both, render and compare the sides. The first shot contains repeated frames. The second is a shaky pan. Use Set in and Set out to limit changes to an inclusive span. Range boundaries can reveal a crop jump. Outside the range the content is re-encoded without synthesis or camera adjustment.

**Camera lab** creates three original test clips. The main view is Original.mp4. Conform picks Plate.mp4 and Transfer picks Handheld.mp4. For your own media use Open clip first, select a tool, then Attach and confirm the reference name. The primary clip always supplies the duration and compatible audio tracks.

| Tool | What to inspect |
| --- | --- |
| Smooth | Periodic drops in motion. Compare the context strip for artifacts. |
| Steady | Local smoothing of translation. Review crop and edge detail. |
| Both | Smooth first and stabilize next. |
| Handheld | Try subtle, documentary, action, floating or custom rotation. Repeat a seed for consistent movement. Locked off attempts to invert dominant movement on one short shot. |
| Transfer | Fit the donor's dominant translation and roll, subtract linear drift and stretch the residual path to the primary duration. Use short single landscape shots. |
| Conform | Attach a generated plate to the original. Keep the strongest match, skip repeats and interpolate isolated missing frames. Check the frame map. |

Conform uses Frame Fixer structural alignment (see NOTICE). It requires matching dimensions, FPS, one shot and 10–900 frames per input. It blocks low or ambiguous matches, missing ends and consecutive gaps. Creative camera tools limit additional zoom to 14%. Poor tracking, parallax and moving foregrounds can distort motion estimates. No 3D reconstruction. Purple marks suggest an A-B-A return using reduced grayscale pHash and SSIM. A return alone never triggers synthesis.

### More agent commands

    ./go CASE render smooth flow 9 17
    ./go CASE render handheld flow documentary 80 42 1 0.4
    ./go CASE reference REF
    ./go CASE render transfer flow REF 75
    ./go CASE render conform flow REF prores

REF is a separate case from ./go scan. Handheld parameters are style, intensity percent, seed, frequency multiplier and custom roll in degrees. Append prores to a render for ProRes 422 HQ MOV. The processing pipeline is 8-bit SDR. The 10-bit encoder does not restore precision or original camera metadata. Previews use muted WebM. System Python runs brief, inspect and review without Conda. Scans and renders use the project environment. Approval requests are controlled by Portable Computer.

Run `.venv/bin/python -B exercise.py` for a CPU integration test of the generated plate, transfer, camera looks and audio hashes. Run `node check_ui.cjs URL` with playwright-core and a fresh demo URL to exercise the live interface. It creates cases and renders versions. Use CHROME_BIN to point to an installed Chromium. Keep runs private.

## Run on the demo GB10
From ~/Projects/PortableMotion run ./launch.sh to open a new private synthetic case. Use ./launch.sh CASE with a saved case ID to reopen it. Pass the absolute path to a clip instead to scan it, or click Open clip. Leave the terminal open. Ctrl+C stops the loopback UI. The saved runs/<case>/index.html replays without a server.

Use a compatible Python 3.11+ environment with NumPy and OpenCV. The launcher creates a project .venv with existing site packages if absent. A clean environment can instead be built with python3 -m venv .venv and the dependencies in requirements.txt. Check architecture and wheel support before installation. FFmpeg and ffprobe must be on PATH with libx264 and libvpx-vp9. Zenity provides the Linux file picker. No cloud API or key is required.

RIFE is optional. Choose GPU only on a machine with compatible CUDA PyTorch and a trusted local Practical-RIFE 4.25 installation at ~/Practical-RIFE or RIFE_HOME. Requires model/warplayer.py, train_log/IFNet_HDv3.py and train_log/flownet.pkl. Code and weights from that installation are loaded locally, not included here. The loader checks all inference parameters and excludes training-only keys. The flow option uses OpenCV DIS on CPU.

## Perplexity Local demonstration

1. Run ./launch.sh to start a fresh case. The page displays the case ID and a draggable task. In Portable Computer Local send “Run ~/Projects/PortableMotion/go CASE and follow the brief” with the displayed ID. Keep cloud access off.
2. Let the agent choose inspect ranges and a render mode, then interpret the saved evidence. A render may require GPU or local file approval. The page polls the case log and switches to the new version. The agent must record hold or needs_review. A review locks this case. Use a new scan to repeat. An operator run or test replay is not evidence of an agent-led run.
3. Play at quarter speed, wipe across the previews, inspect flagged frames and download the MP4 and frame map. UI previews are muted. Original audio streams are copied into the MP4 when compatible. The before/after metric counts observed luma dips. It does not certify motion quality.

CLI examples from the project directory, replacing CASE with the returned pm- ID

    ./go scan /absolute/path/clip.mp4
    ./go CASE
    ./go CASE inspect 0 71
    ./go CASE render smooth flow
    ./go CASE render steady flow
    ./go CASE render both rife
    ./go CASE review needs_review "Source ID, time range, evidence and next action"

## Method and limits

- Scan CFR SDR landscape clips at proxy resolution with sparse optical flow. Mark low-change transitions, fast moves, low tracking support and estimated cuts. Periodic candidates need at least three qualifying dips sharing a period between 2 and 24 frames. Isolated dips remain on the timeline.
- Smooth reconstructs selected midpoints from neighboring source frames. It does not estimate a complete nonuniform time map or replace all stutters. The cut guard is heuristic. Fades, large moving foregrounds and missed cuts can produce mistakes. Check for ghosting.
- Steady uses a locally fitted camera translation path, resets at boundaries and tracking failures, caps compensation, and crops once per shot. It cannot correct rolling shutter, rotation, zoom pumping or independent object jitter. Both combines the two steps.
- Default exports are 8-bit H.264 MP4. VFR, HDR, rotated inputs and unsupported audio require suitable proxies. Verify audio sync, color and quality before delivery. Source timecode and mastering metadata are not conformed. No automatic clearance.
- Private runs contain absolute paths, hashes, derived images, exports, data.json and events.jsonl. Keep runs and .venv out of Git. The desktop service binds to 127.0.0.1 with a per-launch capability URL and same-origin controls. No media upload API, CDN, analytics or external assets. Do not publish the session URL.

## Reproduce

    .venv/bin/python -B -m unittest -q
    mkdir -p runs
    .venv/bin/python -B fixture.py runs/new-fixture
    ./go scan runs/new-fixture/Pan.mp4
    ./go CASE render both rife
    .venv/bin/python -B verify_fixture.py runs/CASE

The original six-second fixture has a known pan, one hard cut, 17 holds, camera shake and a test tone. verify_fixture checks stream properties, audio packet hash, cut and repaired frame IDs. The jitter statistic is the Euclidean norm of the standard deviations of x and y median interframe displacements for shot two. Use it only for this controlled constant pan. Browser smoke test requires an existing playwright-core and Chromium. Run node qa.cjs with the fresh studio URL. It renders a version in the case supplied.

The concept was inspired by the user-provided Happy Wan Smooth overview. The test scenes are original. Frame Fixer code is identified in NOTICE. No external model files or client footage are distributed.

## Frame inspector

A red outline marks a periodic repair candidate on the source. Amber marks a low-change frame excluded from synthesis. REBUILT refers to a generated frame in the selected version only. Toggle Source markers to hide the overlay. Next dip steps through flagged frames. Disable Candidates only to see amber cases. The inspector stays on the last selected dip while stepping through its neighbors.

The strip shows previous, flagged, absolute grayscale difference amplified 12×, then next. The percentage counts full-resolution decoded grayscale differences strictly above 32 before preview encoding. Zero percent does not mean pixel equality. The independent identical field compares decoded color arrays. Compression and intentional pauses can produce tiny changes. Neither metric changes the repair plan.

Create a separate annotated 0.25× silent review MP4 with `.venv/bin/python -B proof.py CASE RENDER_DIRECTORY_NAME`. The clean render is unchanged. The outline and difference strip were inspired by the public [DupliKay comparison examples](https://github.com/GameOwerMedia/duplikay-app#readme). No DupliKay code or assets are bundled.

### Extended cadence for UHD
For intermittent missed near-duplicates within an established repeating pattern, choose Smooth, enable Extended cadence and render. CLI equivalent: `./go CASE render smooth rife extended`. Optional bounds go before extended. This opt-in check requires at least six periodic anchors plus very high proxy SSIM, small pHash distance and low changed-pixel fraction. It can include low-confidence motion, so inspect the extra frames. Large RIFE inputs use overlapping tiles. Check for ghosting and tile boundaries. A positive video start relative to the container is reapplied by stream copy after encoding.

## Native review and evidence limits

Select a Smooth or Both version with at least one reconstructed frame. Click **Native review** to create a separate inspection folder. This also works after an agent locks its review. Return with the browser Back button. For the CLI, use `.venv/bin/python -B native_review.py CASE VERSION` and open the generated index.html. Keep the input connected. Each selected frame produces up to four full-size PNGs, so reserve disk space, particularly for UHD footage.

- A and B switch between the input frame and the rendered replacement. J and L show the neighboring output frames. Arrows move through the repair list.
- Select Extended only to focus on the additional candidate set. Choose 100% pixels to inspect seams, hands, text and fine edges. This is a decoded RGB inspection, not a calibrated color viewer.
- Export notes before leaving. A human review is separate from the agent's recommendation. No automated check issues clearance.

The logged synthetic frame IDs and the frame map determine the count. The source-pair SSIM and pHash values help find holds. Neither measures the quality of an interpolated frame. Keep the original, inspect the actual output and check sync before delivery.

### Agent-led cadence comparison

Open a fresh case, drag **Drag stutter check to Local** into Perplexity Portable Computer Local. Send the task with cloud models disabled. The agent can inspect the evidence and choose a single full-clip comparison command.

    ./go CASE render smooth rife compare

Use flow instead of rife for the CPU backend. One invocation can still require permission for the project interpreter, GPU or source. This action creates a standard MP4 and scans the decoded result. It checks video packet presentation times and durations, plus audio packet timestamps, durations and SHA-256 payload hashes, against the original. These checks preserve recorded timing but cannot establish whether the source itself was in sync.

If a residual dip overlaps the extended cadence plan and packet checks pass, a second render starts from the original using the full extended plan. This can replace additional frames beyond the residuals. Both versions remain available. Compare **Standard** and **Extended** at the same playhead position. Select a frame number to inspect a residual or additional repair. The comparison event lists resolved and introduced dips. The agent should weigh any reduction against new issues and extra synthetic frames, then record one recommendation. An unavailable packet check, a failed render or visual uncertainty requires review. Fewer dips alone do not establish visual quality.
