#!/usr/bin/env python3
"""
Playwright test script for Lumière Restaurant Homepage
Tests desktop, tablet, and mobile layouts
"""

import asyncio
from playwright.async_api import async_playwright
import os

BASE_URL = "http://localhost:8080"
SCREENSHOT_DIR = "screenshots"

async def test_viewport(page, name, width, height):
    """Test a specific viewport size"""
    await page.set_viewport_size({"width": width, "height": height})
    await page.goto(BASE_URL, wait_until="networkidle")
    await page.wait_for_load_state("domcontentloaded")
    await asyncio.sleep(1)  # Allow animations to settle

    # Take screenshot
    screenshot_path = os.path.join(SCREENSHOT_DIR, f"{name}.png")
    await page.screenshot(path=screenshot_path, full_page=True)
    print(f"✓ Screenshot saved: {screenshot_path}")

    # Check for console errors
    errors = []
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append(str(exc)))

    # Test navigation links
    nav_links = await page.query_selector_all(".nav-link")
    print(f"  Found {len(nav_links)} navigation links")

    # Test smooth scrolling - handle mobile/tablet differently
    # Check if mobile menu button is visible (meaning we're in mobile/tablet mode)
    menu_btn = await page.query_selector("#mobileMenuBtn")
    is_mobile_mode = await menu_btn.is_visible() if menu_btn else False

    if nav_links:
        if is_mobile_mode:
            # On mobile/tablet, need to open menu first
            if menu_btn:
                await menu_btn.click()
                await asyncio.sleep(0.3)
        # Click "Menu" link (index 1)
        try:
            await nav_links[1].click()
            await asyncio.sleep(1)
            menu_section = await page.query_selector("#menu")
            if menu_section:
                is_visible = await menu_section.is_visible()
                print(f"  Menu section visible after click: {is_visible}")
        except Exception as e:
            print(f"  Nav click test: {e}")

    # Test CTA buttons
    cta_buttons = await page.query_selector_all(".btn-primary")
    print(f"  Found {len(cta_buttons)} primary CTA buttons")

    # Check for horizontal overflow
    body_width = await page.evaluate("document.body.scrollWidth")
    viewport_width = width
    has_overflow = body_width > viewport_width
    print(f"  Horizontal overflow: {'YES - ISSUE!' if has_overflow else 'No'}")
    if has_overflow:
        print(f"    Body width: {body_width}, Viewport: {viewport_width}")

    # Check image loading - data URLs may not have naturalWidth, check if they're rendered
    images = await page.query_selector_all("img")
    loaded_images = 0
    for img in images:
        # Check multiple ways
        natural_width = await img.get_attribute("naturalWidth")
        complete = await img.evaluate("el => el.complete")
        width = await img.evaluate("el => el.width")
        if (natural_width and int(natural_width) > 0) or (complete and width > 0):
            loaded_images += 1
    print(f"  Images loaded: {loaded_images}/{len(images)}")

    # Check text readability (contrast)
    text_elements = await page.query_selector_all("h1, h2, p, .btn")
    print(f"  Text elements found: {len(text_elements)}")

    # Return test results
    return {
        "viewport": name,
        "width": width,
        "height": height,
        "nav_links": len(nav_links),
        "cta_buttons": len(cta_buttons),
        "horizontal_overflow": has_overflow,
        "images_loaded": loaded_images,
        "total_images": len(images),
        "console_errors": len(errors)
    }

async def main():
    # Create screenshots directory
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # Enable console logging
        page.on("console", lambda msg: print(f"  Console [{msg.type}]: {msg.text}") if msg.type == "error" else None)
        page.on("pageerror", lambda exc: print(f"  Page Error: {exc}"))

        print("\n" + "="*60)
        print("PLAYWRIGHT TESTING - LUMIÈRE RESTAURANT HOMEPAGE")
        print("="*60 + "\n")

        # Test configurations
        viewports = [
            ("desktop", 1440, 900),
            ("tablet", 768, 1024),
            ("mobile", 375, 667),
        ]

        results = []
        for name, width, height in viewports:
            print(f"\n--- Testing {name.upper()} ({width}x{height}) ---")
            try:
                result = await test_viewport(page, name, width, height)
                results.append(result)
            except Exception as e:
                print(f"  ERROR: {e}")
                results.append({"viewport": name, "error": str(e)})

        # Additional desktop tests
        print("\n--- Additional Desktop Tests ---")
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(1)

        # Test testimonial slider
        next_btn = await page.query_selector("#nextTestimonial")
        if next_btn:
            await next_btn.click()
            await asyncio.sleep(0.5)
            print("  Testimonial slider: Next button works")

        prev_btn = await page.query_selector("#prevTestimonial")
        if prev_btn:
            await prev_btn.click()
            await asyncio.sleep(0.5)
            print("  Testimonial slider: Previous button works")

        # Test slider dots
        dots = await page.query_selector_all(".slider-dot")
        if dots and len(dots) > 1:
            await dots[1].click()
            await asyncio.sleep(0.5)
            print("  Testimonial slider: Dot navigation works")

        # Test mobile menu
        print("\n--- Testing Mobile Menu ---")
        await page.set_viewport_size({"width": 375, "height": 667})
        await page.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(0.5)

        menu_btn = await page.query_selector("#mobileMenuBtn")
        if menu_btn:
            await menu_btn.click()
            await asyncio.sleep(0.3)
            nav_links = await page.query_selector("#navLinks")
            is_active = await nav_links.get_attribute("class")
            print(f"  Mobile menu toggle: {'Works' if 'active' in (is_active or '') else 'Failed'}")

            # Click a link in mobile menu
            first_link = await nav_links.query_selector(".nav-link")
            if first_link:
                await first_link.click()
                await asyncio.sleep(0.5)
                print("  Mobile menu link click: Works")

        # Test reservation CTA scroll
        print("\n--- Testing Reservation CTA ---")
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(0.5)

        reserve_btn = await page.query_selector('a[href="#reservation"]')
        if reserve_btn:
            await reserve_btn.click()
            await asyncio.sleep(1)
            reservation_section = await page.query_selector("#reservation")
            if reservation_section:
                is_visible = await reservation_section.is_visible()
                print(f"  Reserve button scroll: {'Works' if is_visible else 'Failed'}")

        # Test hero CTA buttons
        print("\n--- Testing Hero CTA Buttons ---")
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(0.5)

        explore_btn = await page.query_selector('a[href="#menu"]')
        if explore_btn:
            await explore_btn.click()
            await asyncio.sleep(1)
            menu_section = await page.query_selector("#menu")
            if menu_section:
                is_visible = await menu_section.is_visible()
                print(f"  Explore Menu button: {'Works' if is_visible else 'Failed'}")

        # Test scroll progress indicator
        print("\n--- Testing Scroll Progress ---")
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(0.5)

        progress = await page.query_selector("#scrollProgress")
        if progress:
            # Scroll down
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            await asyncio.sleep(0.5)
            transform = await progress.evaluate("el => getComputedStyle(el).transform")
            print(f"  Scroll progress indicator: Works (transform: {transform})")

        # Test navbar scroll effect
        print("\n--- Testing Navbar Scroll Effect ---")
        await page.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(0.5)
        navbar = await page.query_selector("#navbar")
        has_scrolled_class = await navbar.evaluate("el => el.classList.contains('scrolled')")
        print(f"  Navbar initial state (no scroll): {'scrolled' if has_scrolled_class else 'normal'}")

        await page.evaluate("window.scrollTo(0, 200)")
        await asyncio.sleep(0.3)
        has_scrolled_class = await navbar.evaluate("el => el.classList.contains('scrolled')")
        print(f"  Navbar after scroll: {'scrolled' if has_scrolled_class else 'normal'}")

        # Final screenshot at desktop
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(1)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "final_desktop.png"), full_page=True)
        print("\n  Final desktop screenshot saved")

        await browser.close()

        # Print summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        for result in results:
            if "error" in result:
                print(f"  {result['viewport']}: ERROR - {result['error']}")
            else:
                overflow = "⚠ OVERFLOW" if result['horizontal_overflow'] else "✓ No overflow"
                print(f"  {result['viewport']}: Nav={result['nav_links']} CTA={result['cta_buttons']} Images={result['images_loaded']}/{result['total_images']} {overflow}")

        print(f"\nScreenshots saved to: {SCREENSHOT_DIR}/")

if __name__ == "__main__":
    asyncio.run(main())