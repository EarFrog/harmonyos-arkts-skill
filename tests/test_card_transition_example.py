"""Run the ArkTS geometry example without a window or a media player."""
import shutil
import subprocess
import unittest
from pathlib import Path


GEOMETRY = Path(__file__).parents[1] / "assets/card-transition/CardGeometry.ets"


@unittest.skipUnless(shutil.which("node"), "requires Node with TypeScript support")
class CardPoseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        support = subprocess.check_output(
            ["node", "-p", "Boolean(process.features.typescript)"], text=True
        )
        if support.strip() != "true":
            raise unittest.SkipTest("Node cannot run TypeScript directly")
        cls.example = GEOMETRY.read_text(encoding="utf-8")

    def run_example(self, checks):
        fixtures = """
import assert from 'node:assert/strict'
const page = { x: 20, y: 40, w: 400, h: 800 }
const video = { x: 20, y: 104, w: 400, h: 300 }
const card = { x: 44, y: 80, w: 352, h: 198 }
const viewport = { x: 20, y: 120, w: 400, h: 640 }
"""
        subprocess.run(
            ["node", "--input-type=module-typescript"],
            input=self.example + fixtures + checks,
            text=True,
            check=True,
            timeout=10,
        )

    def test_partial_card_and_letterboxed_video(self):
        self.run_example("""
const p = cardPose(card, viewport, video, page)
assert.deepEqual(p.clip, { x: 24, y: 80, w: 352, h: 158 })
assert.deepEqual([p.cardX, p.cardY, p.pageX, p.pageY], [0, -40, -24, -115])
assert.equal(p.scale, 0.88)
assert.equal(video.h * 0.75 * p.scale, card.h)
""")

    def test_clipping_keeps_the_content_center_and_scale(self):
        self.run_example("""
for (const [x, y] of [[44, 200], [-30, 180], [220, 690], [75, 52]]) {
  const source = { ...card, x, y }
  const p = cardPose(source, viewport, video, page)
  const cx = p.clip.x + p.cardX + p.pageX + video.x + video.w / 2
  const cy = p.clip.y + p.cardY + p.pageY + video.y + video.h / 2
  assert.deepEqual([cx, cy], [x + card.w / 2, y + card.h / 2])
  assert.equal(p.scale * video.w, card.w)
  const shift = r => ({ ...r, x: r.x + 110, y: r.y - 60 })
  assert.deepEqual(cardPose(...[source, viewport, video, page].map(shift)), p)
}
const bottom = cardPose({ ...card, x: 220, y: 690 }, viewport, video, page)
assert.deepEqual(bottom.clip, { x: 200, y: 650, w: 200, h: 70 })
""")

    def test_rejects_missing_layout_and_offscreen_return(self):
        self.run_example("""
for (let i = 0; i < 4; i++) {
  for (const bad of [{ w: 0 }, { h: -1 }, { x: NaN }, { y: Infinity }]) {
    const rects = [card, viewport, video, page]
    rects[i] = { ...rects[i], ...bad }
    assert.equal(cardPose(...rects), undefined)
  }
}
for (const pos of [{ y: 760 }, { y: -120 }, { x: 421 }, { x: -352 }]) {
  assert.equal(cardPose({ ...card, ...pos }, viewport, video, page), undefined)
}
""")
