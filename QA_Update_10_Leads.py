from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)

# ==========================================
# SCENARIO: UPDATE 10 LEADS USING ITERATION
# ==========================================

URL = "https://sortrleaddistribution-client.onrender.com/"
EMAIL = "rio@gmail.com"
PASSWORD = "ABCabc123!"

NUM_LEADS_TO_UPDATE = 10
MODAL_CLOSE_TIMEOUT = 60  # Adjust higher/lower depending on backend save speed

BASE_LEAD_FIELDS = {
    "name": "Southern Cross Demo Lead",
    "phonenumber": "0412345678",
    "streetaddress": "145 Queen Street",
    "city": "Brisbane",
    "postcode": "4000",
    "emailaddress": "lead.demo@example.com.au",
    "remarks": "Confirmed contact details and call disposition during follow-up.",
}
LEAD_TYPE_VALUE = "Automotive"
CALL_DISPOSITION_VALUE = "Warm Lead"


def safe_screenshot(drv, filename):
    try:
        if drv is not None and drv.session_id:
            drv.save_screenshot(filename)
            print(f"Saved screenshot: {filename}")
    except Exception as shot_err:
        print(
            f"Could not save screenshot '{filename}' (browser closed/disconnected): {shot_err}"
        )


def safe_current_url(drv):
    try:
        if drv is not None and drv.session_id:
            return drv.current_url
    except Exception:
        pass
    return "<unavailable - browser closed/disconnected>"


def log_modal_feedback(driver):
    messages = []
    selectors = [
        (By.CSS_SELECTOR, '[role="dialog"] [role="alert"]'),
        (By.CSS_SELECTOR, '[role="dialog"] .MuiAlert-message'),
        (By.CSS_SELECTOR, '[role="dialog"] .MuiFormHelperText-root.Mui-error'),
        (By.CSS_SELECTOR, '[role="alert"]'),
        (By.CSS_SELECTOR, ".MuiAlert-message"),
    ]
    for locator in selectors:
        for el in driver.find_elements(*locator):
            try:
                if el.is_displayed():
                    txt = (el.text or "").strip()
                    if txt and txt not in messages:
                        messages.append(txt)
            except StaleElementReferenceException:
                continue

    if messages:
        print("  - Modal / Alert messages found:")
        for msg in messages:
            print(f"      * {msg}")
    else:
        dialogs = driver.find_elements(By.CSS_SELECTOR, '[role="dialog"]')
        for dlg in dialogs:
            try:
                if dlg.is_displayed():
                    raw_lines = [
                        line.strip()
                        for line in (dlg.text or "").splitlines()
                        if line.strip()
                    ]
                    if raw_lines:
                        print(f"  - Dialog visible text snapshot: {' | '.join(raw_lines[:8])}")
                    break
            except StaleElementReferenceException:
                continue


def get_field_locator(attr_name):
    if attr_name == "remarks":
        return (By.CSS_SELECTOR, 'textarea[name="remarks"]')
    return (By.NAME, attr_name)


def wait_for_backdrop_clear(driver, wait):
    backdrops = driver.find_elements(By.CSS_SELECTOR, ".MuiModal-backdrop")
    for bd in backdrops:
        try:
            if bd.is_displayed():
                wait.until(EC.invisibility_of_element(bd))
        except StaleElementReferenceException:
            continue


def get_visible_field_with_retry(driver, wait, locator, retries=5):
    last_err = None
    for _ in range(retries):
        try:
            el = wait.until(EC.visibility_of_element_located(locator))
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
            if el.is_displayed() and el.is_enabled():
                return el
        except (StaleElementReferenceException, TimeoutException) as exc:
            last_err = exc
    if last_err:
        raise last_err
    return driver.find_element(*locator)


def click_update_button(driver, wait):
    listboxes = driver.find_elements(By.CSS_SELECTOR, 'ul[role="listbox"]')
    if listboxes:
        try:
            driver.switch_to.active_element.send_keys(Keys.ESCAPE)
            wait.until(EC.invisibility_of_element(listboxes[0]))
        except Exception:
            pass

    button_xpath = (
        "//button[@type='submit' and contains(translate(normalize-space(.), 'UPDATE', 'update'), 'update')]"
    )

    def _find_ready_update_button(drv):
        candidates = drv.find_elements(By.XPATH, button_xpath)
        for el in reversed(candidates):
            try:
                if el.is_enabled():
                    drv.execute_script(
                        "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});",
                        el,
                    )
                    if el.is_displayed():
                        return el
            except StaleElementReferenceException:
                continue
        return False

    btn = wait.until(_find_ready_update_button)
    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", btn
    )

    try:
        btn.click()
    except ElementClickInterceptedException:
        try:
            driver.execute_script("arguments[0].click();", btn)
        except Exception:
            btn.submit()


def set_field_value(driver, wait, locator, value):
    for attempt in range(4):
        try:
            field = get_visible_field_with_retry(driver, wait, locator)
            try:
                field.click()
            except ElementClickInterceptedException:
                driver.execute_script("arguments[0].click();", field)
            field.send_keys(Keys.CONTROL, "a")
            field.send_keys(Keys.BACKSPACE)
            field.clear()
            field.send_keys(value)
            return
        except StaleElementReferenceException:
            if attempt == 3:
                raise


def select_mui_option_by_locator(driver, wait, combobox_locator, option_value):
    dropdown = get_visible_field_with_retry(driver, wait, combobox_locator)

    try:
        dropdown.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", dropdown)

    listbox = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'ul[role="listbox"]'))
    )
    option_locator = (
        By.CSS_SELECTOR,
        f'ul[role="listbox"] li[role="option"][data-value="{option_value}"]',
    )
    option_el = wait.until(EC.visibility_of_element_located(option_locator))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", option_el)

    try:
        wait.until(EC.element_to_be_clickable(option_locator)).click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", option_el)

    wait.until(EC.invisibility_of_element(listbox))

    def _is_selected(drv):
        els = drv.find_elements(*combobox_locator)
        if not els:
            return False
        try:
            return option_value.lower() in (els[0].text or "").lower()
        except StaleElementReferenceException:
            return False

    wait.until(_is_selected)


def open_leads_section(driver, wait):
    if "/AgentLeads" in driver.current_url:
        return

    leads_label = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "//span[contains(@class, 'ps-menu-label') and normalize-space()='Leads']",
            )
        )
    )
    clickable_targets = leads_label.find_elements(
        By.XPATH, "./ancestor::*[self::a or self::button or @role='button'][1]"
    )
    target = clickable_targets[0] if clickable_targets else leads_label

    wait.until(EC.visibility_of(target))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target)
    try:
        target.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", target)

    wait.until(EC.url_contains("AgentLeads"))


def open_lead_editor_by_index(driver, wait, lead_index):
    wait_for_backdrop_clear(driver, wait)
    edit_icon = wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, f"(//*[@data-testid='EditIcon'])[{lead_index}]")
        )
    )
    clickable_parents = edit_icon.find_elements(
        By.XPATH, "./ancestor::*[self::button or self::a or @role='button'][1]"
    )
    edit_trigger = clickable_parents[0] if clickable_parents else edit_icon

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", edit_trigger)
    try:
        wait.until(EC.element_to_be_clickable(edit_trigger)).click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", edit_trigger)

    get_visible_field_with_retry(driver, wait, (By.NAME, "name"))


driver = webdriver.Chrome()
driver.maximize_window()

wait = WebDriverWait(driver, 90)
modal_close_wait = WebDriverWait(driver, MODAL_CLOSE_TIMEOUT)

updated_leads = []
failed_leads = []
current_step = "Init"

try:
    current_step = "Open login page"
    print(f"UPDATE {NUM_LEADS_TO_UPDATE} LEADS TEST")
    print("-----------------------------------")
    driver.get(URL)
    print("Website opened.")

    current_step = "Log in"
    email_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="email"]'))
    )
    email_field.send_keys(EMAIL)

    password_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="password"]'))
    )
    password_field.send_keys(PASSWORD)

    login_button = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='Log In']"))
    )
    login_button.click()

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[normalize-space()='DASHBOARD']")
        )
    )
    print("Login successful.")

    current_step = "Navigate to Leads (/AgentLeads)"
    open_leads_section(driver, wait)
    print("Navigated to Leads.")

    for lead_num in range(1, NUM_LEADS_TO_UPDATE + 1):
        current_step = f"Lead {lead_num}/{NUM_LEADS_TO_UPDATE}: open editor"
        print(f"\n=== Updating Lead {lead_num}/{NUM_LEADS_TO_UPDATE} ===")

        lead_name_value = f"{BASE_LEAD_FIELDS['name']} #{lead_num:02d}"
        lead_phone_value = f"04123456{lead_num:02d}"
        lead_email_value = f"lead.demo.{lead_num:02d}@example.com.au"

        open_lead_editor_by_index(driver, wait, lead_num)
        print(f"  - Opened editor for lead #{lead_num}")

        for attr_name, base_value in BASE_LEAD_FIELDS.items():
            current_step = f"Lead {lead_num}/{NUM_LEADS_TO_UPDATE}: fill '{attr_name}'"
            if attr_name == "name":
                value_to_set = lead_name_value
            elif attr_name == "phonenumber":
                value_to_set = lead_phone_value
            elif attr_name == "emailaddress":
                value_to_set = lead_email_value
            else:
                value_to_set = base_value

            set_field_value(driver, wait, get_field_locator(attr_name), value_to_set)
            print(f"  - Set '{attr_name}' -> '{value_to_set}'")

        current_step = f"Lead {lead_num}/{NUM_LEADS_TO_UPDATE}: set Type"
        if LEAD_TYPE_VALUE:
            select_mui_option_by_locator(
                driver,
                wait,
                (By.ID, "mui-component-select-type"),
                LEAD_TYPE_VALUE,
            )
            print(f"  - Set Type -> '{LEAD_TYPE_VALUE}'")

        current_step = f"Lead {lead_num}/{NUM_LEADS_TO_UPDATE}: set Call Disposition"
        if CALL_DISPOSITION_VALUE:
            select_mui_option_by_locator(
                driver,
                wait,
                (By.ID, "mui-component-select-callDisposition"),
                CALL_DISPOSITION_VALUE,
            )
            print(f"  - Set Call Disposition -> '{CALL_DISPOSITION_VALUE}'")

        current_step = f"Lead {lead_num}/{NUM_LEADS_TO_UPDATE}: click UPDATE"
        click_update_button(driver, wait)
        print("  - Clicked UPDATE.")

        current_step = f"Lead {lead_num}/{NUM_LEADS_TO_UPDATE}: verify save"
        try:
            modal_close_wait.until(EC.invisibility_of_element_located((By.NAME, "name")))
            wait_for_backdrop_clear(driver, wait)
            print(f"  - [PASS] Lead #{lead_num} updated ('{lead_name_value}').")
            updated_leads.append(lead_name_value)
        except TimeoutException:
            print(
                f"  - [FAIL] Modal did not close within {MODAL_CLOSE_TIMEOUT}s after updating Lead #{lead_num}."
            )
            log_modal_feedback(driver)
            failed_leads.append(lead_name_value)
            try:
                driver.switch_to.active_element.send_keys(Keys.ESCAPE)
                wait_for_backdrop_clear(driver, WebDriverWait(driver, 5))
            except Exception:
                pass

    print("\n-----------------------------------")
    print(f"Total target leads: {NUM_LEADS_TO_UPDATE}")
    print(f"Updated ({len(updated_leads)}): {', '.join(updated_leads) or 'None'}")
    print(f"Failed ({len(failed_leads)}): {', '.join(failed_leads) or 'None'}")
    print("-----------------------------------")

except TimeoutException as err:
    safe_screenshot(driver, "update_10_leads_timeout.png")
    print("-----------------------------------")
    print("TEST ERROR: TIMEOUT")
    print("Failed at:", current_step)
    print("Current URL:", safe_current_url(driver))
    print("Details:", err)
    print("-----------------------------------")
    raise

except Exception as error:
    safe_screenshot(driver, "update_10_leads_error.png")
    print("-----------------------------------")
    print("TEST ERROR")
    print("Failed at:", current_step)
    print("Current URL:", safe_current_url(driver))
    print(error)
    print("-----------------------------------")
    raise

finally:
    try:
        input("\nPress Enter to close the browser...")
    except EOFError:
        pass
    try:
        driver.quit()
    except Exception:
        pass
