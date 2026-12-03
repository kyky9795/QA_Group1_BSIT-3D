from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
    InvalidSessionIdException,
    WebDriverException,
)

# ==========================================
# SCENARIO: SEND EMAIL
# ==========================================

URL = "https://sortrleaddistribution-client.onrender.com/"
EMAIL = "rio@gmail.com"
PASSWORD = "ABCabc123!"

LEAD_ROW_INDEX = 1  # 1 = first lead row
FROM_EMAIL = "rio@gmail.com"
TO_EMAIL = "lead.demo.01@example.com.au"
EMAIL_SUBJECT = "Congratulations! You're Eligible for a Free Hot Water System Upgrade"

SELECTORS = {
    "email_input": (By.CSS_SELECTOR, 'input[type="email"]'),
    "password_input": (By.CSS_SELECTOR, 'input[type="password"]'),
    "login_button": (By.XPATH, "//button[normalize-space()='Log In']"),
    "leads_menu": (
        By.XPATH,
        "//span[contains(@class, 'ps-menu-label') and normalize-space()='Leads']",
    ),
    "send_email_heading": (
        By.XPATH,
        "//*[normalize-space()='Send An Email' or contains(normalize-space(.), 'Send An Email')]",
    ),
    "from_input": (
        By.XPATH,
        "//label[normalize-space()='From']/following::input[1] | //input[@name='from']",
    ),
    "to_input": (
        By.XPATH,
        "//label[normalize-space()='To']/following::input[1] | //input[@name='to']",
    ),
    "subject_combobox": (
        By.CSS_SELECTOR,
        'div.MuiSelect-select[role="combobox"][aria-haspopup="listbox"], [role="combobox"][aria-haspopup="listbox"]',
    ),
    "send_button": (
        By.XPATH,
        "//button[@type='submit' or normalize-space()='SEND' or "
        "contains(translate(normalize-space(.), 'SEND', 'send'), 'send')]",
    ),
}


def normalize_spaces(text):
    return " ".join((text or "").split()).strip()


def is_session_alive(drv):
    if drv is None:
        return False
    try:
        _ = drv.current_url
        return True
    except (InvalidSessionIdException, WebDriverException):
        return False


def safe_screenshot(drv, filename):
    if not is_session_alive(drv):
        print(f"Skip screenshot '{filename}': browser session is closed or disconnected.")
        return
    try:
        drv.save_screenshot(filename)
        print(f"Saved screenshot: {filename}")
    except Exception as shot_err:
        print(f"Could not save screenshot '{filename}': {shot_err}")


def safe_current_url(drv):
    if not is_session_alive(drv):
        return "<unavailable - browser closed/disconnected>"
    try:
        return drv.current_url
    except Exception:
        return "<unavailable>"


def dump_visible_controls(drv):
    if not is_session_alive(drv):
        return
    try:
        items = drv.execute_script(
            """
            const els = Array.from(document.querySelectorAll('input, textarea, select, button, [role="button"], [role="combobox"]'));
            return els
                .filter(el => el.offsetParent !== null)
                .slice(0, 30)
                .map(el => ({
                    tag: el.tagName.toLowerCase(),
                    role: el.getAttribute('role') || '',
                    id: el.getAttribute('id') || '',
                    ariaControls: el.getAttribute('aria-controls') || '',
                    ariaLabelledBy: el.getAttribute('aria-labelledby') || '',
                    ariaDisabled: el.getAttribute('aria-disabled') || '',
                    disabled: el.disabled || false,
                    readOnly: el.readOnly || false,
                    text: (el.innerText || el.value || '').trim().slice(0, 60)
                }));
            """
        )
        if items:
            print("Visible controls snapshot:")
            for item in items:
                print(" ", item)
    except Exception:
        pass


def wait_for_backdrop_clear(driver, wait):
    if not is_session_alive(driver):
        return
    backdrops = driver.find_elements(By.CSS_SELECTOR, ".MuiModal-backdrop")
    for bd in backdrops:
        try:
            if bd.is_displayed():
                wait.until(EC.invisibility_of_element(bd))
        except StaleElementReferenceException:
            continue


def click_element(driver, wait, locator):
    wait_for_backdrop_clear(driver, wait)
    el = wait.until(EC.presence_of_element_located(locator))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
    el = wait.until(EC.element_to_be_clickable(locator))
    try:
        el.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", el)


def fill_field(driver, wait, locator, text):
    wait_for_backdrop_clear(driver, wait)
    el = wait.until(EC.visibility_of_element_located(locator))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
    try:
        el.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", el)

    el.send_keys(Keys.CONTROL, "a")
    el.send_keys(Keys.BACKSPACE)
    el.clear()
    el.send_keys(text)


def set_input_if_editable(driver, wait, locator, label_name, value):
    if not value:
        return
    els = driver.find_elements(*locator)
    visible = [el for el in els if el.is_displayed()]
    if not visible:
        print(f"  - '{label_name}' input not found; skipping.")
        return
    el = visible[0]
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
    current_val = (el.get_attribute("value") or "").strip()

    if not el.is_enabled() or el.get_attribute("readonly"):
        print(f"  - '{label_name}' is disabled/read-only (current value: '{current_val}').")
        return

    try:
        el.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", el)

    el.send_keys(Keys.CONTROL, "a")
    el.send_keys(Keys.BACKSPACE)
    el.clear()
    el.send_keys(value)
    print(f"  - Set '{label_name}' -> '{value}'")


def open_leads_section(driver, wait):
    if "/AgentLeads" in driver.current_url:
        return

    leads_label = wait.until(EC.presence_of_element_located(SELECTORS["leads_menu"]))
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


def scroll_into_view_everywhere(driver, el):
    driver.execute_script(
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


def open_lead_send_email_view(driver, wait):
    wait_for_backdrop_clear(driver, wait)

    def _find_email_trigger(drv):
        drv.execute_script(
            """
            document.querySelectorAll('.MuiDataGrid-virtualScroller, [class*="virtualScroller"], .MuiTableContainer-root').forEach(box => {
                if (box.scrollWidth > box.clientWidth) {
                    box.scrollLeft = box.scrollWidth;
                }
            });
            """
        )

        triggers = drv.execute_script(
            """
            const rows = Array.from(document.querySelectorAll('[role="row"][data-rowindex], tbody tr, [role="row"]'))
                .filter(r => !r.closest('aside, nav, header, .MuiDataGrid-columnHeaders'));
            const matches = [];
            for (const row of rows) {
                const candidates = Array.from(row.querySelectorAll('button, a, [role="button"], svg, [data-testid], [aria-label], [title]'));
                for (const el of candidates) {
                    const tid = (el.getAttribute('data-testid') || '').toLowerCase();
                    const lbl = (el.getAttribute('aria-label') || '').toLowerCase();
                    const ttl = (el.getAttribute('title') || '').toLowerCase();
                    const txt = (el.innerText || '').toLowerCase();
                    if (tid.includes('email') || tid.includes('mail') ||
                        lbl.includes('email') || lbl.includes('mail') ||
                        ttl.includes('email') || ttl.includes('mail') ||
                        txt.includes('email') || txt.includes('mail')) {
                        const btn = el.closest('button, a, [role="button"]') || el;
                        if (!matches.includes(btn)) matches.push(btn);
                    }
                }
            }
            return matches;
            """
        )
        if triggers and len(triggers) >= LEAD_ROW_INDEX:
            return triggers[LEAD_ROW_INDEX - 1]
        return False

    trigger = wait.until(_find_email_trigger)
    scroll_into_view_everywhere(driver, trigger)

    try:
        trigger.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", trigger)

    wait.until(EC.visibility_of_element_located(SELECTORS["send_email_heading"]))


def select_subject_option(driver, wait, desired_value):
    def _find_subject_combo(drv):
        visible_combos = []
        for el in drv.find_elements(*SELECTORS["subject_combobox"]):
            try:
                if el.is_displayed() and el.get_attribute("aria-disabled") != "true":
                    visible_combos.append(el)
            except StaleElementReferenceException:
                continue

        if not visible_combos:
            return False

        for combo in visible_combos:
            try:
                labelled_by = (combo.get_attribute("aria-labelledby") or "").strip()
                for ref_id in labelled_by.split():
                    ref_el = drv.find_element(By.ID, ref_id)
                    if "subject" in normalize_spaces(ref_el.text).lower():
                        return combo
            except Exception:
                continue

        return visible_combos[0]

    combo = wait.until(_find_subject_combo)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", combo)
    print(f"  - Clicking Subject combobox (id='{combo.get_attribute('id')}')")
    try:
        combo.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", combo)

    listbox = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'ul[role="listbox"], [role="listbox"]'))
    )
    options = listbox.find_elements(By.CSS_SELECTOR, 'li[role="option"], [role="option"]')

    chosen = None
    target_norm = normalize_spaces(desired_value).lower()
    if target_norm:
        for opt in options:
            try:
                data_val = normalize_spaces(opt.get_attribute("data-value")).lower()
                txt_val = normalize_spaces(opt.text).lower()
                if (
                    data_val == target_norm
                    or txt_val == target_norm
                    or target_norm in txt_val
                ):
                    chosen = opt
                    break
            except StaleElementReferenceException:
                continue

    if chosen is None and options:
        chosen = options[0]

    if chosen is None:
        raise TimeoutException("Subject dropdown opened, but no option items were found.")

    selected_label = normalize_spaces(chosen.get_attribute("data-value") or chosen.text)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", chosen)
    try:
        chosen.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", chosen)

    wait.until(EC.invisibility_of_element(listbox))
    print(f"  - Selected Subject -> '{selected_label}'")


def click_send_button(driver, wait):
    def _find_ready_send(drv):
        for el in drv.find_elements(*SELECTORS["send_button"]):
            try:
                if el.is_displayed() and el.is_enabled():
                    drv.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
                    return el
            except StaleElementReferenceException:
                continue
        return False

    btn = wait.until(_find_ready_send)
    try:
        btn.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", btn)


driver = webdriver.Chrome()
driver.maximize_window()

startup_wait = WebDriverWait(driver, 90)
action_wait = WebDriverWait(driver, 20)
current_step = "Init"

try:
    current_step = "1. Open login page"
    print("SEND AN EMAIL TEST")
    print("-----------------------------------")
    driver.get(URL)
    print("Website opened.")

    current_step = "2. Log in"
    fill_field(driver, startup_wait, SELECTORS["email_input"], EMAIL)
    fill_field(driver, startup_wait, SELECTORS["password_input"], PASSWORD)
    click_element(driver, startup_wait, SELECTORS["login_button"])
    startup_wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[normalize-space()='DASHBOARD']")
        )
    )
    print("Login successful.")

    current_step = "3. Go to Leads (/AgentLeads)"
    open_leads_section(driver, startup_wait)
    print("Navigated to Leads.")

    current_step = f"4. Click email icon on lead #{LEAD_ROW_INDEX}"
    open_lead_send_email_view(driver, startup_wait)
    print("Opened Send An Email dashboard.")

    current_step = "5. Enter From and To emails"
    set_input_if_editable(driver, action_wait, SELECTORS["from_input"], "From", FROM_EMAIL)
    set_input_if_editable(driver, action_wait, SELECTORS["to_input"], "To", TO_EMAIL)

    current_step = "6. Select Subject dropdown option"
    select_subject_option(driver, action_wait, EMAIL_SUBJECT)

    current_step = "7. Click SEND"
    click_send_button(driver, action_wait)
    print("Clicked SEND.")

except InvalidSessionIdException as sess_err:
    print("-----------------------------------")
    print("TEST ERROR: BROWSER SESSION CLOSED / DISCONNECTED")
    print("Failed at:", current_step)
    print("Details:", sess_err)
    print("-----------------------------------")

except TimeoutException as err:
    safe_screenshot(driver, "send_email_timeout.png")
    print("-----------------------------------")
    print("TEST ERROR: TIMEOUT")
    print("Failed at:", current_step)
    print("Current URL:", safe_current_url(driver))
    dump_visible_controls(driver)
    print("Details:", err)
    print("-----------------------------------")

except Exception as error:
    safe_screenshot(driver, "send_email_error.png")
    print("-----------------------------------")
    print("TEST ERROR")
    print("Failed at:", current_step)
    print("Current URL:", safe_current_url(driver))
    dump_visible_controls(driver)
    print(error)
    print("-----------------------------------")

finally:
    if is_session_alive(driver):
        try:
            input("\nPress Enter to close the browser...")
        except EOFError:
            pass
    try:
        driver.quit()
    except Exception:
        pass
