#!/usr/bin/env bash
set -euo pipefail
driver="$(cd "$(dirname "$0")/../.." && pwd)/driver/goodix51a0/goodix51a0.c"
python3 - "$driver" <<'PYTEST'
from pathlib import Path
import os, shlex, sys, tempfile, subprocess
s=Path(sys.argv[1]).read_text()
start=s.index("static int\ngx_fdt_parse_anchor_floor (")
end=s.index("\n/* Only called inside a genuine libfprint",start)
helper=s[start:end]
assert "(touchflag & 0x3fu) == 0" in helper
assert "mean >= gx_fdt_anchor_floor ()" in helper
assert "anchor_mean - mean <= GX_DIAG_BASELINE_MAX_DRIFT" in helper
assert "mean - anchor_mean <= GX_DIAG_BASELINE_MAX_DRIFT" in helper
assert "now_us - *clean_since_us >= dwell_us" in helper
assert "GX_CALIB_RETOUCH_DWELL_US" in s
assert "CALIBRATION_LIFT_REQUIRED" in s
assert "gx_wait_sensor_clear_stable (self, off_anchor_mean, NULL," in s
assert "gx_fdt_clean_candidate (touchflag, mean, off_anchor_mean)" in s
assert "gx_fdt_custom_floor () && nb != 4" in s
# Test real C helper extracted from driver, not an independently reimplemented algorithm.
test=r"""
#include <assert.h>
#include <stdio.h>
#include <glib.h>
#define GOODIX_FDT_ABS 340
#define GOODIX_FDT_ABS_MARGIN 24
#define GX_DIAG_BASELINE_MAX_DRIFT 20
"""+helper+r"""
int main(void) {
  gint64 since=0;
  const char *invalid[] = {NULL, "", "0", "24", "30", "-1", "+200", " 200", "200 ", "2x", "4096", "999999999999999999999999999999"};
  for (unsigned i=0; i<sizeof invalid/sizeof invalid[0]; i++)
    assert(gx_fdt_parse_anchor_floor(invalid[i]) == GOODIX_FDT_ABS);
  assert(gx_fdt_parse_anchor_floor("200") == 200);
  assert(gx_fdt_parse_anchor_floor("4095") == 4095);
  if (gx_fdt_custom_floor()) {
    assert(gx_fdt_anchor_floor() == 190);
    assert(gx_fdt_clean_candidate(0,195,198));
    assert(!gx_fdt_clean_candidate(1,195,198));
    assert(!gx_fdt_clean_candidate(0,189,198));
    assert(!gx_fdt_clean_candidate(0,220,195));
    assert(!gx_fdt_clean_candidate(0,191,215));
    assert(!gx_fdt_clear_stable_sample(0,195,198,1000000,260000,&since));
    assert(!gx_fdt_clear_stable_sample(0,221,198,1130000,260000,&since));
    assert(since==0);
    assert(!gx_fdt_clear_stable_sample(0,198,198,1200000,260000,&since));
    assert(!gx_fdt_clear_stable_sample(1,198,198,1460001,260000,&since));
    assert(since==0);
    assert(!gx_fdt_clear_stable_sample(0,198,198,1500000,260000,&since));
    assert(gx_fdt_clear_stable_sample(0,199,198,1760001,260000,&since));
    puts("custom floor: bounded parsing, drift, contact and dwell PASS");
    return 0;
  }
  const gint64 dwell=260000;
  assert(!gx_fdt_clear_stable_sample(0x00,352,-1,1000000,dwell,&since));
  assert(!gx_fdt_clear_stable_sample(0x00,351,-1,1120000,dwell,&since));
  assert(gx_fdt_clear_stable_sample(0x00,353,-1,1260001,dwell,&since));
  assert(!gx_fdt_clear_stable_sample(0x01,352,-1,1300000,dwell,&since));
  assert(since==0);
  assert(!gx_fdt_clear_stable_sample(0x00,351,-1,1400000,dwell,&since));
  assert(!gx_fdt_clear_stable_sample(0x00,351,-1,1550000,dwell,&since));
  assert(gx_fdt_clear_stable_sample(0x00,351,-1,1660001,dwell,&since));
  assert(!gx_fdt_clear_stable_sample(0x00,223,-1,1700000,dwell,&since));
  assert(since==0);
  assert(!gx_fdt_clear_stable_sample(0x20,353,-1,1800000,dwell,&since));
  assert(!gx_fdt_clear_stable_sample(0x00,343,370,1900000,dwell,&since));
  assert(!gx_fdt_clear_stable_sample(0x00,340,352,2000000,650000,&since));
  assert(!gx_fdt_clear_stable_sample(0x00,348,352,2500000,650000,&since));
  assert(gx_fdt_clear_stable_sample(0x00,348,352,2650001,650000,&since));
  puts("calibration stable-FDT C unit: PASS (partial contact, bounce, dwell, baseline drift)");
  return 0;
}
"""
with tempfile.TemporaryDirectory(prefix="gxfp-fdt-test-") as tmp:
    src=Path(tmp)/"test.c"
    exe=Path(tmp)/"test"
    src.write_text(test)
    flags=shlex.split(subprocess.check_output(["pkg-config","--cflags","--libs","glib-2.0"],text=True))
    subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-O2",str(src),*flags,"-o",str(exe)],check=True)
    env=os.environ.copy()
    env.pop("GXFP_FDT_ANCHOR_FLOOR",None)
    subprocess.run([str(exe)],check=True,env=env)
    for value in ("190","invalid","30"):
        subprocess.run([str(exe)],check=True,env={**env,"GXFP_FDT_ANCHOR_FLOOR":value})
PYTEST
echo 'test_calibration_stable_fdt_source_safety: PASS'
