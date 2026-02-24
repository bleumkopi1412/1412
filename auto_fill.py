#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


SUPPORTED_ACTIONS = {"fill", "click", "check", "select", "wait", "press", "screenshot"}


class AutomationError(Exception):
    pass


def load_config(path: str) -> Dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        raise AutomationError(f"File config tidak ditemukan: {path}")

    with config_path.open("r", encoding="utf-8") as f:
        config = json.load(f)

    for key in ["url", "steps"]:
        if key not in config:
            raise AutomationError(f"Config wajib memiliki '{key}'")

    if not isinstance(config["steps"], list) or not config["steps"]:
        raise AutomationError("'steps' harus berupa list dan tidak boleh kosong")

    return config


def get_selectors(step: Dict[str, Any]) -> List[str]:
    selectors = []

    if isinstance(step.get("selector"), str) and step["selector"].strip():
        selectors.append(step["selector"].strip())

    if isinstance(step.get("selectors"), list):
        selectors.extend([s.strip() for s in step["selectors"] if isinstance(s, str) and s.strip()])

    return selectors


def find_first_visible_locator(page, selectors: List[str], timeout_ms: int):
    last_error = None
    for selector in selectors:
        try:
            locator = page.locator(selector).first
            locator.wait_for(state="visible", timeout=timeout_ms)
            return locator, selector
        except Exception as e:  # noqa: BLE001
            last_error = e
    if last_error:
        raise last_error
    raise AutomationError("Tidak ada selector yang diberikan")


def run_step(page, step: Dict[str, Any], default_timeout_ms: int):
    action = step.get("action")
    if action not in SUPPORTED_ACTIONS:
        raise AutomationError(f"Action tidak didukung: {action}")

    timeout_ms = int(step.get("timeout_ms", default_timeout_ms))

    if action == "wait":
        delay = int(step.get("value", 1000))
        page.wait_for_timeout(delay)
        return

    if action == "screenshot":
        target = step.get("value", "artifacts/screenshot.png")
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(path), full_page=True)
        return

    selectors = get_selectors(step)
    if not selectors:
        raise AutomationError(f"Step '{step.get('name', '-')}' butuh selector/selectors")

    locator, used_selector = find_first_visible_locator(page, selectors, timeout_ms)

    if action == "fill":
        value = str(step.get("value", ""))
        locator.fill(value, timeout=timeout_ms)
    elif action == "click":
        locator.click(timeout=timeout_ms)
    elif action == "check":
        locator.check(timeout=timeout_ms)
    elif action == "select":
        value = str(step.get("value", ""))
        locator.select_option(value=value, timeout=timeout_ms)
    elif action == "press":
        key = str(step.get("value", "Enter"))
        locator.press(key, timeout=timeout_ms)

    print(f"✅ [{action}] selector terpakai: {used_selector}")


def execute(config: Dict[str, Any], headed_override: Optional[bool], slow_mo: int):
    browser_name = config.get("browser", "chromium")
    headless = config.get("headless", True)
    if headed_override is not None:
        headless = not headed_override

    retries_per_step = int(config.get("retries_per_step", 1))
    default_timeout_ms = int(config.get("default_timeout_ms", 15000))

    with sync_playwright() as p:
        browser_launcher = getattr(p, browser_name, None)
        if browser_launcher is None:
            raise AutomationError(f"Browser tidak valid: {browser_name}")

        browser = browser_launcher.launch(headless=headless, slow_mo=slow_mo)
        context = browser.new_context()
        page = context.new_page()
        page.set_default_timeout(default_timeout_ms)

        print(f"➡️  Buka URL: {config['url']}")
        page.goto(config["url"], wait_until="domcontentloaded")

        for index, step in enumerate(config["steps"], start=1):
            name = step.get("name", f"step-{index}")
            optional = bool(step.get("optional", False))
            sleep_after_ms = int(step.get("sleep_after_ms", 0))

            print(f"\n[{index}/{len(config['steps'])}] {name}")
            success = False
            last_error = None

            for attempt in range(1, retries_per_step + 1):
                try:
                    run_step(page, step, default_timeout_ms)
                    success = True
                    break
                except (AutomationError, PlaywrightTimeoutError, Exception) as e:  # noqa: BLE001
                    last_error = e
                    print(f"   percobaan {attempt}/{retries_per_step} gagal: {e}")
                    if attempt < retries_per_step:
                        page.wait_for_timeout(500)

            if not success:
                if optional:
                    print(f"⚠️  Step opsional gagal dan dilewati: {name}")
                else:
                    raise AutomationError(f"Step gagal total: {name} | error: {last_error}")

            if sleep_after_ms > 0:
                page.wait_for_timeout(sleep_after_ms)

        print("\n🎉 Semua step selesai")
        context.close()
        browser.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Automasi isi website berbasis Playwright")
    parser.add_argument("--config", required=True, help="Path ke file JSON config")
    parser.add_argument("--headed", action="store_true", help="Jalankan browser terlihat (non-headless)")
    parser.add_argument("--slow-mo", type=int, default=0, help="Delay tiap aksi (ms)")
    return parser.parse_args()


def main():
    args = parse_args()
    config = load_config(args.config)
    execute(config=config, headed_override=args.headed, slow_mo=args.slow_mo)


if __name__ == "__main__":
    main()
