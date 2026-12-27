import time
import unittest

from playwright.sync_api import sync_playwright

from main import IQAHelper


class WaitUntilReadyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.context = self.browser.new_context()
        self.page = self.context.new_page()
        self.helper = object.__new__(IQAHelper)
        self.helper.page = self.page

    def tearDown(self):
        self.context.close()

    def test_returns_immediately_when_no_overlay_is_visible(self):
        self.page.set_content("<main>课程列表</main>")

        self.assertTrue(self.helper._wait_until_ready(timeout_ms=1000, poll_ms=20))

    def test_waits_for_mask_and_dialog_to_clear_before_click(self):
        self.page.set_content(
            """
            <style>
              #pjcz { position: fixed; inset: 0; z-index: 10; }
              .el-loading-mask { position: absolute; inset: 0; }
            </style>
            <div id="pjcz"><div class="el-loading-mask">加载中</div></div>
            <button onclick="this.textContent = 'clicked'">评价</button>
            <script>
              setTimeout(() => document.querySelector('.el-loading-mask').remove(), 120);
              setTimeout(() => {
                document.querySelector('#pjcz').style.display = 'none';
              }, 260);
            </script>
            """
        )

        started = time.monotonic()
        ready = self.helper._wait_until_ready(timeout_ms=3000, poll_ms=20)
        elapsed = time.monotonic() - started

        self.assertTrue(ready)
        self.assertGreaterEqual(elapsed, 0.18)
        self.page.locator("button").click(timeout=1000)
        self.assertEqual(self.page.locator("button").inner_text(), "clicked")

    def test_returns_false_when_overlay_never_clears(self):
        self.page.set_content(
            """
            <style>
              #pjcz { position: fixed; inset: 0; }
              .el-loading-mask { position: absolute; inset: 0; }
            </style>
            <div id="pjcz"><div class="el-loading-mask">加载中</div></div>
            """
        )

        started = time.monotonic()
        ready = self.helper._wait_until_ready(timeout_ms=120, poll_ms=20)
        elapsed = time.monotonic() - started

        self.assertFalse(ready)
        self.assertGreaterEqual(elapsed, 0.09)

    def test_waits_for_standalone_loading_mask(self):
        self.page.set_content(
            """
            <div class="el-loading-mask">加载中</div>
            <script>
              setTimeout(() => document.querySelector('.el-loading-mask').remove(), 80);
            </script>
            """
        )

        started = time.monotonic()
        ready = self.helper._wait_until_ready(timeout_ms=2000, poll_ms=20)
        elapsed = time.monotonic() - started

        self.assertTrue(ready)
        self.assertGreaterEqual(elapsed, 0.05)


if __name__ == "__main__":
    unittest.main()
