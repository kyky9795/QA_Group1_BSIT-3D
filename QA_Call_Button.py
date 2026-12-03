from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)

# ==========================================
# SCENARIO 4: CLICK THE CALL BUTTON (MICROSIP)
# ==========================================

# TEST ACCOUNT CREDENTIALS
EMAIL = "rio@gmail.com"
PASSWORD = "ABCabc123!"

# TEST DATA
LEAD_NAME = "Southern Cross Demo Lead #01"
LEAD_PHONE = "0412345601"

# ==========================================
# STEP 1: CONFIGURE CHROME
# ==========================================

options = webdriver.ChromeOptions()

# Open Chrome maximized
options.add_argument("--start-maximized")

# Use normal display scaling
options.add_argument("--force-device-scale-factor=1")

driver = webdriver.Chrome(options=options)

# Wait up to 150s for Render cold start / login response, 30s for UI actions
startup_wait = WebDriverWait(driver, 150)
wait = WebDriverWait(driver, 30)
short_wait = WebDriverWait(driver, 10)


def wait_for_backdrop_clear(drv):
    for bd in drv.find_elements(By.CSS_SELECTOR, ".MuiBackdrop-root, .MuiModal-backdrop"):
        try:
            if bd.is_displayed():
                short_wait.until(EC.invisibility_of_element(bd))
        except StaleElementReferenceException:
            continue
        except TimeoutException:
            break


def dump_page_alerts(drv):
    try:
        msgs = drv.execute_script(
            """
            return Array.from(document.querySelectorAll('[role="alert"], .MuiAlert-message, .Mui-error, .MuiFormHelperText-root'))
                .map(el => (el.innerText || '').trim())
                .filter(Boolean);
            """
        )
        if msgs:
            print("Page alerts/messages:", msgs)
    except Exception:
        pass


def scroll_into_view_everywhere(drv, el):
    drv.execute_script(
        """
        const el = arguments[0];
        el.scrollIntoView({block: 'center', inline: 'center'});
        let parent = el.parentElement;
        while (parent) {
            if (parent.scrollWidth > parent.clientWidth) {
                const rect = el.getBoundingClientRect();
                const pRect = parent.getBoundingClientRect();
                parent.scrollLeft += (rect.left - pRect.left) - (parent.clientWidth / 2);
            }
            if (parent.scrollHeight > parent.clientHeight) {
                const rect = el.getBoundingClientRect();
                const pRect = parent.getBoundingClientRect();
                parent.scrollTop += (rect.top - pRect.top) - (parent.clientHeight / 2);
            }
            parent = parent.parentElement;
        }
        """,
        el,
    )


try:

    print()
    print("==========================================")
    print("SCENARIO 4: CLICK THE CALL BUTTON (MICROSIP)")
    print("==========================================")

    # ==========================================
    # STEP 2: OPEN APPLICATION
    # ==========================================

    print("\nStep 1: Opening application...")

    driver.get("https://sortrleaddistribution-client.onrender.com/")

    print("Application opened successfully.")

    # ==========================================
    # STEP 3: ENTER LOGIN CREDENTIALS
    # ==========================================

    print("\nStep 2: Logging in...")

    email_field = startup_wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="email"]'))
    )

    email_field.clear()
    email_field.send_keys(EMAIL)
    print("Email entered.")

    password_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="password"]'))
    )

    password_field.clear()
    password_field.send_keys(PASSWORD)
    print("Password entered.")

    wait_for_backdrop_clear(driver)
    login_button = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='Log In']"))
    )

    try:
        login_button.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", login_button)
    print("Login button clicked.")

    # ==========================================
    # STEP 4: VERIFY SUCCESSFUL LOGIN
    # ==========================================

    print("\nStep 3: Waiting for Dashboard...")

    def _logged_in_to_app(drv):
        if "loginLG" in drv.current_url.lower():
            return False
        has_dashboard = any(
            el.is_displayed()
            for el in drv.find_elements(By.XPATH, "//*[normalize-space()='DASHBOARD']")
        )
        has_leads_menu = any(
            el.is_displayed()
            for el in drv.find_elements(
                By.XPATH,
                "//span[contains(@class, 'ps-menu-label') and normalize-space()='Leads']",
            )
        )
        return has_dashboard or has_leads_menu

    startup_wait.until(_logged_in_to_app)

    print("------------------------------------------")
    print("TEST PASSED: Login successful.")
    print("Dashboard / authenticated view is displayed.")
    print("Current URL:", driver.current_url)
    print("------------------------------------------")

    # ==========================================
    # STEP 5: OPEN LEADS PAGE
    # ==========================================

    print("\nStep 4: Opening Leads page...")

    if "AgentLeads" not in driver.current_url:
        wait_for_backdrop_clear(driver)
        leads_link = wait.until(
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    "//span[contains(@class, 'ps-menu-label') and normalize-space()='Leads'] "
                    "| //*[normalize-space()='Leads']",
                )
            )
        )

        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", leads_link)
        try:
            leads_link.click()
        except ElementClickInterceptedException:
            driver.execute_script("arguments[0].click();", leads_link)

    wait.until(
        lambda d: "AgentLeads" in d.current_url
        or len(d.find_elements(By.CSS_SELECTOR, 'input[placeholder="Search"]')) > 0
    )

    print("Leads page opened successfully.")

    # ==========================================
    # STEP 6: SEARCH FOR THE TARGET LEAD
    # ==========================================

    print("\nStep 5: Searching for target lead...")
    print(f"Target lead: {LEAD_NAME}")

    wait_for_backdrop_clear(driver)
    search_box = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, 'input[placeholder="Search"]')
        )
    )

    search_box.clear()
    search_box.send_keys(LEAD_NAME)

    print("Search term entered.")

    # ==========================================
    # STEP 7: VERIFY THE TARGET LEAD
    # ==========================================

    print("\nStep 6: Verifying target lead...")

    target_row = wait.until(
        EC.visibility_of_element_located(
            (
                By.XPATH,
                f"//*[@role='row']"
                f"[.//*[@title='{LEAD_NAME}' "
                f"or normalize-space()='{LEAD_NAME}']]",
            )
        )
    )

    if target_row.is_displayed():
        print("------------------------------------------")
        print("TEST PASSED: Target lead found.")
        print(f"Lead name: {LEAD_NAME}")
        print("------------------------------------------")

    # ==========================================
    # STEP 8: LOCATE MICROSIP CALL LINK
    # ==========================================

    print("\nStep 7: Locating MicroSIP call link...")

    def _find_call_link(drv):
        drv.execute_script(
            """
            document.querySelectorAll('.MuiDataGrid-virtualScroller, [class*="virtualScroller"], .MuiTableContainer-root').forEach(box => {
                if (box.scrollWidth > box.clientWidth) {
                    box.scrollLeft = box.scrollWidth;
                }
            });
            """
        )
        row_links = target_row.find_elements(
            By.CSS_SELECTOR, 'a[aria-label="Call lead with MicroSIP"], a[href^="callto:"]'
        )
        if row_links:
            return row_links[0]

        row_icons = target_row.find_elements(
            By.XPATH, ".//*[@data-testid='CallIcon']/ancestor::a[1]"
        )
        if row_icons:
            return row_icons[0]

        all_links = drv.find_elements(
            By.CSS_SELECTOR, 'a[aria-label="Call lead with MicroSIP"], a[href^="callto:"]'
        )
        return all_links[0] if all_links else False

    call_link = wait.until(_find_call_link)

    call_href = call_link.get_attribute("href")

    print("Call link located.")
    print("Call link:", call_href)

    # ==========================================
    # STEP 9: VERIFY THE PHONE NUMBER
    # ==========================================

    print("\nStep 8: Verifying target phone number...")

    normalized_phone = LEAD_PHONE.replace(" ", "").replace("-", "")

    normalized_href = call_href.replace(" ", "").replace("-", "") if call_href else ""

    # Confirm the link uses the callto protocol
    if not normalized_href.startswith("callto:"):
        raise Exception("The call link does not use the callto protocol.")

    # Confirm the link matches the expected phone number
    if normalized_phone not in normalized_href:
        raise Exception(
            "The call link does not match the target phone number. "
            "The call was not initiated."
        )

    print("TEST PASSED: Phone number verified.")
    print(f"Target phone number: {LEAD_PHONE}")

    # ==========================================
    # STEP 10: SCROLL CALL LINK INTO VIEW
    # ==========================================

    print("\nStep 9: Scrolling call link into view...")

    scroll_into_view_everywhere(driver, call_link)

    print("Call link is ready to be clicked.")

    # ==========================================
    # STEP 11: CLICK MICROSIP CALL LINK
    # ==========================================

    print("\nStep 10: Clicking MicroSIP call link...")

    wait_for_backdrop_clear(driver)
    try:
        call_link.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", call_link)

    # ==========================================
    # STEP 12: DISPLAY FINAL TEST RESULT
    # ==========================================

    print()
    print("==========================================")
    print("SCENARIO 4: TEST PASSED")
    print("------------------------------------------")
    print("Login successful.")
    print("Target lead found.")
    print("Phone number verified.")
    print("MicroSIP call link clicked.")
    print("Verify that MicroSIP opens with the intended number.")
    print("==========================================")


except TimeoutException:

    print()
    print("==========================================")
    print("SCENARIO 4: TEST FAILED")
    print("------------------------------------------")
    print("A required element did not appear in time.")
    print("Current URL:", driver.current_url)
    dump_page_alerts(driver)
    print("Check the last printed step for the failure.")
    print("==========================================")


except Exception as error:

    print()
    print("==========================================")
    print("SCENARIO 4: TEST FAILED")
    print("------------------------------------------")
    print("Error type:", type(error).__name__)
    print("Error details:", error)
    print("==========================================")


finally:

    input("\nPress Enter to close the browser...")

    driver.quit()
