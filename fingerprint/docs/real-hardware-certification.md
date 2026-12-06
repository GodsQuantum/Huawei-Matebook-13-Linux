# GXFP51A0 — evidence for real hardware certification

The driver is NOT certified until the **same installed package** passes
cold BOOT, reboot, true deep S3, repeated first-placement KDE LOCK, wrong-finger
rejection, and password fallback on actual hardware under human supervision.

## QA63.3 reference LOCK — 6 December 2026

Same installed Arch driver QA63-4 and KScreenLocker 6.8.3-1.3, with
unchanged default FDT profile. Two operator-reported normal lock/unlock
trials succeeded; one required two scored captures, the second succeeded
on the first physical placement confirmed by the operator.

| Trial | Operator placements | Scored captures | Result | FAST_READY | Warm rebase |
| --- | --- | --- | --- | ---: | ---: |
| 1 | Not specified | 3/7, then 7/7 | Positive terminal | 53 ms | 821 ms |
| 2 | 1 | 7/7 | Positive terminal | 62 ms | 851 ms |

The exact driver/package sources are synchronized into the QA mainline.
These results do not certify repeatable first-placement LOCK, deep S3/S4,
cold BOOT, unknown-finger rejection or password fallback for QA63.3.
Keep the password fallback and QA63.2 rollback. No custom FDT setting
was enabled. No raw biometric data or private journal is published.

## Actual QA63.2 + KScreenLocker 6.8.3-1.3 hardware unlocks — 23 November 2026

**Two positive operator-reported hardware results, corroborated by journal.**
This is a real regression result for the installed package, not synthetic PAM
or CI evidence. The same fprintd PID 644 used driver
`libfprint-goodix51a0 1.94.100.goodix51a0.qa63-3` and KDE
`kscreenlocker 6.8.3-1.3`.

| Scenario | Operator count | Fingerprint capture and outcome | Time |
| --- | --- | --- | --- |
| Normal KDE lock | 1 physical placement | One captured image, score **8/7**, biometric success | Greeter 22:41:15, success 22:41:18 CET |
| Natural deep S3 suspend/resume | 2 physical placements | One scored capture after prewarm, effective score **7/7**, biometric success | S3 resume 22:41:30, success 22:41:40 CET |

For normal lock, fprintd reported `FAST_READY` in 83 ms and an
`ImageBase` refresh of 889 ms, then
`DETECTED_HOLD`, capture frame 593 ms, matcher 26 ms and successful
terminal without release wait. No fingerprint failure preceded this
one-placement result.

The second test is independently confirmed as **true kernel deep S3**:
`PM: suspend entry (deep)` at 22:41:26 and `PM: suspend exit` at 22:41:30.
At 22:41:32, the finger was already touching the reader
(`CALIBRATION_LIFT_REQUIRED`, touch=0x3f, mean=254), before the
background was ready. The MCU did not learn that touched frame as a clean
reference; at 22:41:38 it rejected another touched calibration sample and
reused an already-validated, age-bounded clean RAM reference. Native
`NATIVE_S3_RESUME_PREWARM_READY` took **7,318 ms**, compared with the
prior 21:34 wake's **3,558 ms** prewarm with a different finger-arrival
timing. A fresh fingerprint Claim began by 22:41:39, and the captured image
returned effective score **7/7** at 22:41:40 (including the existing
strict `PIXEL_RESCUE` path). The driver logged a positive terminal;
the operator confirmed unlock after **two physical placements**. The
software reports only one scored physical press after READY; it does not
log the user's first pre-calibration placement as a scored attempt.

**What this validates:** the previously missing KDE-to-PAM-to-fprintd
request after resume is now present and functional on one real S3 wake;
one normal lock also passed. **What it does not validate:** repeatability
over many sleep cycles, cold boot/reboot, live wrong-finger rejection or
password fallback *on this exact newly installed KDE build*. The older
password-after-S3 success remains historical evidence for the earlier
configuration. The current 7/7 result is at the matcher threshold, not
a reason to lower it. The first-touch S3 delay is now a measurable
**calibration/contact timing opportunity**, not evidence that KDE failed
to rearm. Avoid untested matcher/TLS changes while this version is
producing actual successful authentication.

Private journal evidence is retained in the project's canonical
release-artifact directory, not committed publicly. Neither raw
fingerprint images nor templates are included.

## Critical lockout incident and rollback — 19 November 2026

The operator reported both fingerprint and password unusable after a
kernel-confirmed deep-S3 wake at 01:00:59 CET while the optional KDE Plasma
6.8.3 QML v12 was active. The operator forced a power-button reboot. The
surviving journal records low similarity scores, incomplete FDT down proof,
SPI/TLS recovery and kscreenlocker `Worker not ready` messages. The cause of
the lockout and the reason the password failed remain unproven.

Pegasus returned to stock Plasma 6.8.3 QML at 01:44 CET. Its verified SHA256
is `7a52a32c7dafe52c95f9e03042c4e34fdb539ebb6e997dfe2f7f773462b4416d`.
The rollback set `Fingerprint=false` and `LockGrace=0` and disabled the
pacman hook that reapplied v12. The integration helper keeps ordinary
`--apply` as a no-op. `--apply-experimental` is for supervised QA only.
`--remove` is reversible. The installed binary packages, native driver,
fprintd service, both templates, threshold 7, authenticated TLS and password
PAM configuration were preserved.

### Confirmed KDE behavior

The last-used authenticator still read `Authenticator=Fingerprint` after
the selectable fingerprint method had been hidden. The operator's
remembered state was backed up and changed to `Authenticator=Regular`
while Pegasus was unlocked. Keep `Regular` to avoid the known crash when
KDE tries to restore a remembered method that is now absent from the
selector. KDE marked the crash fixed for 6.8.4 in stable commit
[`8e02b5832aa9bb7da09f18cac40fecc7cf8c3c72`](https://invent.kde.org/plasma/kscreenlocker/-/commit/8e02b5832aa9bb7da09f18cac40fecc7cf8c3c72)
on 18 November. The installed 6.8.3 predates that fix.
[KDE bug #528042 and duplicate #528285](https://bugs.kde.org/show_bug.cgi?id=528042).

In 6.8.3, `Fingerprint=false` filters the explicit fingerprint descriptor
from the greeter's method selector. The `Regular` authenticator still
constructs an implicit fingerprint worker and starts it alongside the
password worker.
[Selector filter](https://invent.kde.org/plasma/kscreenlocker/-/blob/v6.8.3/greeter/pamauthenticatormodel.cpp#L62-68) ·
[Implicit worker](https://invent.kde.org/plasma/kscreenlocker/-/blob/v6.8.3/greeter/pamauthenticators.cpp#L133-142) ·
[Parallel start](https://invent.kde.org/plasma/kscreenlocker/-/blob/v6.8.3/greeter/pamauthenticators.cpp#L84-98).

The separate early password submission bug remains open. The 6.8.4
remembered-method fix addresses the crash described above.
[KDE bug #528356](https://bugs.kde.org/show_bug.cgi?id=528356) ·
[Plasma desktop merge request !4182](https://invent.kde.org/plasma/plasma-desktop/-/merge_requests/4182).
The grace-period greeter issue was also reviewed. Its role in the incident
remains unproven. [KDE bug #528681](https://bugs.kde.org/show_bug.cgi?id=528681).

### Observed password fallback after rollback

At 10:45:55 CET on 19 November, the kernel confirmed a deep-S3 resume.
The operator confirmed one successful password unlock on stock QML with
`Regular` selected. The exact password acceptance time was not recorded.

- At 10:45:56, the greeter emitted two `Worker not ready` messages. The
  password still worked in this cycle, so those messages alone cannot
  establish the cause of the earlier lockout.
- fprintd became ready at 10:45:59.401 after a reported total of 3,612 ms.
  At 10:46:28, one valid press was captured and rejected at score 6 with
  threshold 7. The journal recorded `cleanup_ms=547 ok=1`. The requester was
  not identified. The sample establishes one below-threshold rejection.

Repeatable password fallback and first-touch fingerprint unlock after
deep S3 remain unverified.

## Update follow-up and native reliability work — 19 November 2026

**CONFIRMED from the local journal and package database.** The 11:08–11:09
update changed libffi and other user-space packages, but not KDE, Qt, the
kernel, fprintd or the installed QA63 driver. The running fprintd still mapped
the replaced libffi file. A controlled fprintd-only restart at 14:39:57–14:40:02
loaded the current library; both enrolled fingers remained available. No
reboot was performed. A deleted library mapping alone does not establish
the cause of an authentication failure.

At 14:31:23 the greeter logged two early-worker warnings. The first reader
preparation began at 14:31:39.826 and reached READY at 14:31:40.771 after
refreshing the stale background. It closed at 14:31:46.280 without a logged
detected contact, image capture or score. No S3 transition occurred in this
interval. **HYPOTHESIS:** an early authentication request was lost until
the lockscreen UI became active. The surviving journal does not identify
the D-Bus requester or the exact input event.

**Software changes, separate from hardware certification.** QA63.2 requires
a clear touch mask before replacing a warm calibration reference and keeps
a release wait distinct from a new physical placement. A late lift preserves
the active scored-attempt counter and partially completed enrollment.
The matcher threshold, TLS-GCM, templates and gallery search are unchanged.
The separate [KDE 6.8.3 native candidate](../integration/kscreenlocker-upstream-s3/README.md#plasma-683-native-readiness-candidate)
addresses worker readiness, outstanding PAM calls and implicit-fingerprint
timeouts without restoring the quarantined QML.

Offline tests and native builds validate software paths, not a successful
physical unlock. The earlier QA63 first-touch timings are comparison data;
they do not certify this changed package. Fresh LOCK/S3 observations and
negative controls remain necessary. The earlier password-after-resume
success is retained as evidence for the stock configuration used then.

### Installed candidate and software gates

The reference machine was updated on 19 November, 15:33:42–15:33:59 CET:

- Driver: `libfprint-goodix51a0 1.94.100.goodix51a0.qa63-3` (source QA63.2),
  package SHA256 `2526cf53c353956e825de6aa9c9d73805c26976faa4059862ae26f5f1588879e`.
- Native greeter: `kscreenlocker 6.8.3-1.2`,
  package SHA256 `e840eb307901676fb6a96cab082216dd05541fd237187565118a6b392558e395`.

Post-install verification found the new driver library loaded in the running
fprintd process. Native Claim/Release passed without starting verification or
enrollment. Both enrolled fingers remained listed. Package integrity checks
reported 0 altered files; stock QML, the three vendor PAM files, the dedicated
fingerprint/password configuration and remembered `Regular` state were unchanged.
No reboot, forced lock or suspend occurred.

`make -C fingerprint verify` passed, including the full offline suite, source
manifest and reproducible libfprint build. The focused driver fixture has 24
passing cases. Native KDE CTest passed 4/4 entries, including 14 Qt/PAM lifecycle
scenarios and real offscreen Qt Quick views. Production and test PAM services
are built separately. The added Arch CI job runs the same signed-source
package build and private PAM tests.

The previous driver archive was absent from the verified caches. A private
native rollback package was reconstructed from the unchanged installed files
and pacman metadata; every payload, mode, owner and link was checked against
the original mtree. Its SHA256 is
`04637d0db12a6ffaec4072883b8cefb9f4c4c492c090dcee63c65b379dbd16b6`.
This is not the historical archive: its package metadata was regenerated and
the original build manifest was unavailable. The official KDE rollback is
also retained.

**Not yet validated:** a physical fingerprint unlock or deep-S3 cycle with
these newly installed packages. The successful earlier password-after-S3 test
used the preceding stock greeter. Slow hardware failures can share the same
PAM result as a normal fingerprint timeout, so sequential retries may continue
while the lock requests authentication. The optional KDE recipe targets
6.8.3 specifically; a later distro KDE upgrade may replace it and requires a
fresh compatibility review.

### 23 November 2026: deep S3 resume without fingerprint PAM activity

Greeter PID 130337 started at 20:29:43 CET before deep S3 and remained until 21:35:48. Kernel resumed at 21:34:10, and fprintd PID 644 completed secure device prewarm by 21:34:14 in 3558 ms; a finger-contaminated calibration was correctly discarded. No post-resume Claim, Identify capture or score appears despite repeated finger placements reported by the operator. This supports a missing or stale KDE/PAM conversation, not a failed hardware initialization. At 19:26 the same driver scored 10/7 following FDT transport recovery and an earlier 3/7 sample.

A 6.8.3-1.3 native KDE candidate adds login1 wake rearm and two PAM/Qt regression tests, preserving the password path. Hardware authentication after this change is not yet certified; threshold 7 and enrollments remain unchanged. Surveyed alternative OpenGoodixSPI remains without end-to-end libfprint capture support for GXFP51A0, and other Goodix GXFP5130/USB models use distinct transports. Sources: https://github.com/PeshalaDilshan/OpenGoodixSPI ; https://github.com/szlukabence/goodix-fingerprint-spi-linux ; https://github.com/matifema/gxfp51a0-linux .

## Historical v12 trials — Pegasus, 18 November 2026

The following checks used the opt-in KDE Plasma 6.8.3 v12 lockscreen
workaround before its quarantine. The fixed biometric acceptance threshold
was 7.

| Kernel-confirmed deep S3 entry → exit (Europe/Paris) | fprintd recovery | First scored placement | Eventual verified match |
|---|---|---|---|
| 12:05:55 → 12:27:01 | Native S3 prewarm ready 12:27:05; FAST_READY 86 ms | 4/7, rejected | 11/7 at 12:27:17, after repositioning |
| 13:02:25 → 13:22:42 | Native S3 prewarm ready 13:22:46; FAST_READY 84 ms | 6/7, rejected | 13/7 at 13:22:52, after repositioning |

Both suspends have kernel **PM: suspend entry (deep)** and **PM: suspend
exit** events and a post-resume libfprint positive result. Both show that
the sensor and KDE authentication can recover after a genuine deep-S3
cycle; **neither was a first-placement success**. These two cycles
preceded the right-index guided re-enrollment later that afternoon.

Separately, after that guided re-enrollment, five of six logged,
independent right-index test placements scored at least 7 (one scored
3 and needed repositioning). They are not a false-acceptance study.

**Still open:** the required third deep-S3 cycle with in-progress
verification, five consecutive first-touch LOCK successes, real cold
boot/reboot gates, repeated S4 hibernation, unknown-finger controls,
and measured suspend power/battery impact. These historical v12 trials
do not certify the current stock-QML configuration.

## Passive evidence collection

Run `python3 fingerprint/scripts/gxfp51a0-hardware-evidence.py --json`
as a user authorized to read the system journal.

When different builds were installed during the same boot, filter at the
exact installation instant to avoid mixing evidence from older versions:

    python3 fingerprint/scripts/gxfp51a0-hardware-evidence.py --since 2026-10-23T11:44:05+02:00 --json

Use the installation timestamp from the package manager. A sleep starting
before that instant is excluded even if its resume is later. The JSON
analysis_since field records the selected filter, or null without it.
This prevents false attribution, but does not prove the installed binary
was built from the QA commit.

The utility reads only the current boot's fprintd and kernel journal; it
does not modify GPIO, SPI, kernel, services, PAM, PMK, firmware, or sessions.
It never initiates sleep or reboot, and contains no persistent task. It emits
only event counts, S3 timestamps, score/threshold and readiness timing. It
never exports biometric frames, templates, hostnames or raw journal lines.

For offline synthetic/log input use:
`python3 fingerprint/scripts/gxfp51a0-hardware-evidence.py --fprintd-log FPRINTD --kernel-log KERNEL --json`.
Journal input format: `journalctl -b -o short-iso`. Do not commit real logs.

## Interpretation

- `clean_reference_saved`: native idle park acknowledged with a clean
  finger-off FDT and bounded previous ImageBase.
- `native_resume_called`: a native libfprint resume callback actually ran.
- `prewarm_ready_seconds_after_wake`: time from resumed kernel to a
  prepared SPI/TLS/background context.
- `cached_reference_used`: RAM-only strict FDT-gated reference reused;
  this is **not** an authenticated fingerprint by itself.
- `calibration_lift_required_count`: sensor was touched during calibration.
  It is NOT the number of physical fingerprint placements.
- `matched_score` and `successful_match_seconds_after_wake`: first
  verified score and timing. These do not establish first-touch success.
- `hardware_certification` always remains `PENDING` until human validation.

## Hardware release gates

1. Five consecutive LOCK first-touch unlocks with password fallback.
2. Three real deep S3 cycles, including an in-progress verification;
   capture first-touch outcomes, no fprintd claim leak and recovery timing.
3. Three actual cold power-offs and power-ons, biometrics at login manager.
4. Three warm reboots, biometrics at login manager.
5. Wrong/unregistered finger reliably rejected, password works.
6. No sensor wedging, measured wake power/timing, known-good packages and
   rollback verified.

A positive score alone—even 7/7—is not a hardware certification.
