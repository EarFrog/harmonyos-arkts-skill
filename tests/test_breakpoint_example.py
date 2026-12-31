"""Run the window layout example with and without the system breakpoint API."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path


GUIDE = Path(__file__).parents[1] / "references/device-capabilities.md"


@unittest.skipUnless(shutil.which("node"), "requires Node with TypeScript support")
class BreakpointExampleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        support = subprocess.check_output(
            ["node", "-p", "Boolean(process.features.typescript)"], text=True
        )
        if support.strip() != "true":
            raise unittest.SkipTest("Node cannot run TypeScript directly")
        blocks = re.findall(
            r"^```typescript\n(.*?)^```", GUIDE.read_text(encoding="utf-8"), re.M | re.S
        )
        example, = (block for block in blocks if "function readPageLayout(" in block)
        cls.example = re.sub(r"^import .* from '@kit\..*'$", "", example, flags=re.M)

    def run_example(self, checks):
        subprocess.run(
            ["node", "--input-type=module-typescript"],
            input="import assert from 'node:assert/strict'\n" + self.example + checks,
            text=True, check=True, timeout=10,
        )

    def test_system_values_win_and_refresh_independently(self):
        self.run_example("""
const deviceInfo = { sdkApiVersion: 13 }
const WidthBreakpoint = { WIDTH_XS: 0, WIDTH_SM: 1, WIDTH_MD: 2, WIDTH_LG: 3, WIDTH_XL: 4 }
const HeightBreakpoint = { HEIGHT_SM: 0, HEIGHT_MD: 1, HEIGHT_LG: 2 }
let w = WidthBreakpoint.WIDTH_MD
let h = HeightBreakpoint.HEIGHT_SM
let measured = false
const win = {
  getUIContext: () => ({
    getWindowWidthBreakpoint: () => w,
    getWindowHeightBreakpoint: () => h
  }),
  getWindowProperties() {
    measured = true
    return { windowRect: { width: 300, height: 700 } }
  }
}
assert.deepEqual(readPageLayout(win), { canSplit: true, compactHeader: true })
h = HeightBreakpoint.HEIGHT_MD
assert.deepEqual(readPageLayout(win), { canSplit: true, compactHeader: false })
for (const [width, expected] of [[0, false], [1, false], [3, true], [4, true], [1, false]]) {
  w = width
  assert.equal(readPageLayout(win).canSplit, expected)
}
assert.equal(measured, false)
""")

    def test_api_12_uses_window_pixels_without_new_enums(self):
        self.run_example("""
const deviceInfo = { sdkApiVersion: 12 }
function read(width, height) {
  return readPageLayout({
    getUIContext: () => ({ px2vp: px => px / 2 }),
    getWindowProperties: () => ({ windowRect: { width, height } })
  })
}
assert.deepEqual(read(1199, 1200), { canSplit: false, compactHeader: false })
assert.deepEqual(read(1200, 959), { canSplit: true, compactHeader: true })
assert.deepEqual(read(1200, 960), { canSplit: true, compactHeader: false })
assert.equal(read(0, 960), undefined)
assert.equal(read(1200, 0), undefined)
""")
