# This fork (JosephCW/openpilot)

A personal fork that adds **drive narration** — spoken, one-line captions of what openpilot is doing — on top of a
Honda-focused sunnypilot dev branch. This file explains where the branch came from and how to keep it current. The
other `README.md` in this repo is sunnypilot's, inherited unchanged.

## How we ended up on this branch

The lineage, newest last:

1. **comma.ai/openpilot** — the upstream driver-assistance stack.
2. **sunnypilot** (sunnyhaibin) — a community fork of openpilot. Its README, and the `msgq` / `tinygrad` / `panda`
   submodules, still come from here.
3. **mvl-boston/openpilot** — a fork of the openpilot network doing Honda car-support and device-plumbing work
   (Nidec detection, Experimental-mode gating, an in-app branch switcher, AGNOS/LFS handling, the `mici` UI).
4. **mvl-boston `sp-honda-dev-202608`** — mvl-boston's active development branch, and the branch this fork is built
   on. Despite the `202608` in the name its commits are current (Dec 2026).
5. **JosephCW/openpilot `drive-narration`** — this branch: `sp-honda-dev-202608` plus the drive-narration feature.

A few facts worth knowing about the base:

- We are based on the **dev branch `sp-honda-dev-202608`, not `master`.** The dev branch diverged from mvl-boston's
  `master` at the **openpilot 1.0 release** (`5df3948`) and is roughly **1,240 commits ahead of / 1 behind** master —
  it's its own long-lived line, not master-plus-a-few.
- The dev branch is developed rapidly and appears to be **rebased / force-pushed** upstream, which is why we sync by
  rebasing (below) rather than with GitHub's "Sync fork" button.
- GitHub shows this fork's **default branch as `master`** (a fork copies the parent's default). The actual work is on
  `drive-narration`. When opening a PR, set the base to `sp-honda-dev-202608`, not `master`.

## What this fork changes

Drive narration only — **view-and-voice; nothing here steers, brakes, or changes how the car drives.** It speaks and
captions what the model, radar, and car decide and notice: slowing/stopping, lead-car behavior, cut-ins and merges,
curves, speed limit, stop signs and lights, set-speed changes, lane-lines-faded, the lane-change nudge, a greeting,
and the time. Captions and voice always hide under openpilot's own alerts.

There's a **Settings → narration** page with an on/off toggle for each kind of line and a voice picker. Voices are
rendered on the comma with Piper.

Full detail — files, how it's wired, the on-device voice-render step, and what's intentionally *not* ported — is in
[`NARRATION.md`](NARRATION.md).

## Keeping this fork in sync with `sp-honda-dev-202608`

One-time, add the upstream remote:

```bash
git remote add upstream https://github.com/mvl-boston/openpilot.git
```

Then, whenever you want to catch up to the latest dev, replay our narration commits on top of it:

```bash
git fetch upstream
git checkout drive-narration
git rebase upstream/sp-honda-dev-202608
git push --force-with-lease
```

Notes:

- **Rebase, not merge, and not the "Sync fork" button** — the dev branch is force-pushed upstream, so rebasing our
  small set of commits onto the new dev tip is the only approach that stays clean every time.
- Conflicts are unlikely: the feature is almost all new files; only the handful of edited files
  (`ui_state.py`, `soundd.py`, `mici/onroad/augmented_road_view.py`, `common/params_keys.h`,
  `mici/layouts/settings/settings.py`) could ever clash, and the edits are small and localized.
- `--force-with-lease` is the safe push — it refuses if the branch moved underneath you.
- For *just* syncing history without the large model blobs, prefix the fetch with `GIT_LFS_SKIP_SMUDGE=1`. A full
  clone (with LFS) is only needed to actually build and flash the device.
