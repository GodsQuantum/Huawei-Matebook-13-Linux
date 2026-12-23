# Plasma 6.8.4 native readiness

Validated on MateBook 13 Pegasus, 2026-12-23, with libfprint QA63-4 and kscreenlocker 6.8.4-1.4.
Source signature and checksums verified; pamReadinessTest, pamTest and logindTest passed.
Two user-confirmed lock/unlock cycles: FAST_READY 52/60 ms; capture and identify 607/602 ms; scores 7/8 at threshold 7.
Approved for production on this machine. Deep S3 and other hardware revisions are not newly qualified by these tests.
Rollback: original distribution kscreenlocker package. Build using makepkg with the KDE release signing key.
