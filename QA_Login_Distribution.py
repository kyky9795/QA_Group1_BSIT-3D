import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# ==========================================
# SCENARIO: AUTO-FETCH & ASSIGN 10 LEADS ON TELEMARKETER LOGIN
# ==========================================

TELEMARKETER_EMAIL = os.getenv("TELEMARKETER_EMAIL", "rio@gmail.com")
TELEMARKETER_PASSWORD = os.getenv("TELEMARKETER_PASSWORD", "ABCabc123!")
EXPECTED_BATCH_SIZE = 10

URL = "https://sortrleaddistribution-client.onrender.com/"


def get_assigned_leads_daily_count(driver, wait):
    """Read the numeric count displayed above 'Assigned Leads Daily'."""
    locator = (
        By.XPATH,
        "//h5[normalize-space()='Assigned Leads Daily']/preceding-sibling::div//div[contains(@class, 'MuiTypography-h6')]",
    )
    count_el = wait.until(EC.visibility_of_element_located(locator))

    # Give auto-assignment a short window to update from '0' if async
    short_wait = WebDriverWait(driver, 5)
    try:
        short_wait.until(lambda drv: (drv.find_element(*locator).text or "").strip() != "0")
    except TimeoutException:
        pass

    raw_text = (count_el.text or "").strip()
    if not raw_text.isdigit():
        raise ValueError(
            f"Expected numeric count in Assigned Leads Daily card, got: {raw_text!r}"
        )
    return int(raw_text)


def get_assigned_lead_names(driver):
    """Return visible lead names from Material UI DataGrid rows."""
    name_cells = driver.find_elements(
        By.CSS_SELECTOR,
        '.MuiDataGrid-row [role="gridcell"][data-field="name"], '
        'div[role="row"][data-rowindex] [role="gridcell"][data-field="name"]',
    )
    names = []
    for cell in name_cells:
        try:
            if cell.is_displayed():
                label = (cell.get_attribute("title") or cell.text or "").strip()
                if label:
                    names.append(label)
        except Exception:
            continue
    return names


def count_assigned_leads(driver):
    """Count visible leads in a Material UI DataGrid."""
    grid_rows = driver.find_elements(By.CSS_SELECTOR, ".MuiDataGrid-row")
    visible_rows = [row for row in grid_rows if row.is_displayed()]
    if visible_rows:
        return len(visible_rows)

    return len(get_assigned_lead_names(driver))


def open_leads_if_needed(driver, wait):
    """Navigate to Leads view if DataGrid rows aren't already visible after login."""
    if count_assigned_leads(driver) > 0:
        return

    leads_nav = driver.find_elements(
        By.XPATH,
        "//li[contains(@class,'ps-menuitem-root')][.//*[normalize-space()='Leads']]//a | "
        "//li[contains(@class,'ps-menuitem-root')][.//*[normalize-space()='Leads']] | "
        "//a[normalize-space()='Leads'] | //button[normalize-space()='Leads']",
    )
    for item in leads_nav:
        if item.is_displayed():
            wait.until(EC.element_to_be_clickable(item)).click()
            print("Opened Leads view to inspect assigned leads.")
            break


driver = webdriver.Chrome()
driver.maximize_window()

# Render instances can take up to ~60s on cold start
wait = WebDriverWait(driver, 60)

try:
    print("SCENARIO: AUTO-FETCH & ASSIGN 10 LEADS ON TELEMARKETER LOGIN")
    print("-----------------------------------------------------------")

    # Step 1: Open application
    driver.get(URL)
    print("Website opened.")

    # Step 2: Log in as telemarketer (triggers automatic lead fetch/assignment on backend)
    email_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="email"]'))
    )
    email_field.clear()
    email_field.send_keys(TELEMARKETER_EMAIL)
    print("Telemarketer email entered.")

    password_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="password"]'))
    )
    password_field.clear()
    password_field.send_keys(TELEMARKETER_PASSWORD)
    print("Telemarketer password entered.")

    login_button = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='Log In']"))
    )
    login_button.click()
    print("Log In button clicked. Waiting for login & auto-assignment...")

    # Step 3: Confirm post-login dashboard is loaded
    wait.until(
        EC.visibility_of_element_located(
            (
                By.XPATH,
                "//*[contains(translate(normalize-space(.), 'dashboard', 'DASHBOARD'), 'DASHBOARD')]",
            )
        )
    )
    print("Telemarketer logged in.")

    # Step 4: Read 'Assigned Leads Daily' counter on the dashboard
    daily_count = get_assigned_leads_daily_count(driver, wait)
    print(f"Dashboard 'Assigned Leads Daily' count: {daily_count}")

    # Step 5: Open Leads view if needed and check DataGrid rows
    open_leads_if_needed(driver, wait)
    wait.until(lambda drv: count_assigned_leads(drv) > 0)

    actual_count = count_assigned_leads(driver)
    lead_names = get_assigned_lead_names(driver)

    print(f"Expected batch size: {EXPECTED_BATCH_SIZE}")
    print(f"Actual DataGrid leads found: {actual_count}")
    if lead_names:
        print("Assigned leads:", ", ".join(lead_names))

    assert daily_count == EXPECTED_BATCH_SIZE, (
        f"Expected 'Assigned Leads Daily' to be {EXPECTED_BATCH_SIZE}, but got {daily_count} "
    )
    assert actual_count == EXPECTED_BATCH_SIZE, (
        f"Expected {EXPECTED_BATCH_SIZE} leads in DataGrid, but found {actual_count} "
    )

    print("-----------------------------------------------------------")
    print(f"TEST PASSED: {actual_count} leads were automatically fetched and assigned.")
    print("-----------------------------------------------------------")

except AssertionError as assertion_err:
    print("-----------------------------------------------------------")
    print("TEST FAILED (ASSIGNED LEAD COUNT MISMATCH)")
    print(assertion_err)
    print("Current URL:", driver.current_url)
    print("-----------------------------------------------------------")

except TimeoutException:
    print("-----------------------------------------------------------")
    print("TEST FAILED (TIMEOUT)")
    print("Timed out waiting for login, dashboard card, or assigned leads.")
    print("Current URL:", driver.current_url)
    print("-----------------------------------------------------------")

except Exception as error:
    print("-----------------------------------------------------------")
    print("TEST ERROR")
    print(error)
    print("-----------------------------------------------------------")

finally:
    try:
        input("\nPress Enter to close the browser...")
    except EOFError:
        pass
    driver.quit()
