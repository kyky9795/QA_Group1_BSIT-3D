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
# SCENARIO: SEND EMAIL WITH ONE EMPTY FIELD PER ITERATION
# ==========================================

URL = "https://sortrleaddistribution-client.onrender.com/"
EMAIL = "sorianoivan13@gmail.com"
PASSWORD = "IDSQualityAssurance!"

LEAD_ROW_INDEX = 1  # 1 = first lead row
FROM_EMAIL = "rio@gmail.com"
TO_EMAIL = "lead.demo.01@example.com.au"
EMAIL_SUBJECT = "Congratulations! You're Eligible for a Free Hot Water System Upgrade"
EMAIL_BODY = (
    "Hello,\n\n"
    "Sharing a quick update regarding your free hot water system upgrade eligibility.\n"
    "Please let us know a convenient time to connect."
)

# 1st iteration leaves Subject blank, followed by From, To, and Text
EMPTY_FIELD_CASES = [
    ("subject", "Subject"),
    ("from", "From"),
    ("to", "To"),
    ("text", "Text"),
]

SEND_EMAIL_HEADING = (
    By.XPATH,
    "//*[normalize-space()='Send An Email' or contains(normalize-space(.), 'Send An Email')]",
)
FROM_INPUT = (
    By.XPATH,
    "//label[normalize-space()='From']/following::input[1] | //input[@name='from']",
)
TO_INPUT = (
    By.XPATH,
    "//label[normalize-space()='To']/following::input[1] | //input[@name='to']",
)
TEXT_INPUT = (
    By.CSS_SELECTOR,
    'textarea[name="text"], textarea[name="body"], textarea[name="message"], '
    'textarea[placeholder*="Text" i], textarea',
)
SUBJECT_COMBOBOX = (
    By.CSS_SELECTOR,
    'div.MuiSelect-select[role="combobox"][aria-haspopup="listbox"]',
)
SEND_BUTTON = (
    By.XPATH,
    "//button[@type='submit' or normalize-space()='SEND' or "
    "contains(translate(normalize-space(.), 'SEND', 'send'), 'send')]",
)


def normalize_spaces(text):
    return " ".join((text or "").split()).strip()


def clear_field_value(driver, field):
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", field)
    try:
        field.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", field)
    field.send_keys(Keys.CONTROL, "a")
    field.send_keys(Keys.BACKSPACE)
    field.clear()


def set_field_value(driver, field, value):
    clear_field_value(driver, field)
    if value:
        field.send_keys(value)


def fill_optional_input(driver, locator, label, value, leave_empty):
    els = [el for el in driver.find_elements(*locator) if el.is_displayed()]
    if not els:
        print(f"  - '{label}' input not shown; skipped.")
        return

    field = els[0]
    if not field.is_enabled() or field.get_attribute("readonly"):
        print(
            f"  - '{label}' is disabled/read-only (value: '{field.get_attribute('value') or ''}')"
        )
        return

    if leave_empty:
        clear_field_value(driver, field)
        print(f"  - Left '{label}' EMPTY")
    else:
        set_field_value(driver, field, value)
        print(f"  - Filled '{label}'")


def find_subject_combobox(driver):
    combos = [
        el
        for el in driver.find_elements(*SUBJECT_COMBOBOX)
        if el.is_displayed() and el.get_attribute("aria-disabled") != "true"
    ]
    for el in combos:
        try:
            labelled_by = (el.get_attribute("aria-labelledby") or "").strip()
            for ref_id in labelled_by.split():
                ref_els = driver.find_elements(By.ID, ref_id)
                if ref_els and "subject" in normalize_spaces(ref_els[0].text).lower():
                    return el
        except StaleElementReferenceException:
            continue
    return combos[0] if combos else None


def select_subject_value(driver, wait, option_value):
    dropdown = find_subject_combobox(driver)
    if dropdown is None:
        print("  - 'Subject' combobox not shown; skipped.")
        return

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", dropdown)
    try:
        dropdown.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", dropdown)

    listbox = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'ul[role="listbox"]'))
    )
    options = listbox.find_elements(By.CSS_SELECTOR, 'li[role="option"]')

    chosen = None
    target_norm = normalize_spaces(option_value).lower()
    if target_norm:
        for opt in options:
            try:
                opt_val = normalize_spaces(
                    (opt.get_attribute("data-value") or "") + " " + (opt.text or "")
                ).lower()
                if target_norm in opt_val:
                    chosen = opt
                    break
            except StaleElementReferenceException:
                continue
    else:
        for opt in options:
            try:
                raw_val = (opt.get_attribute("data-value") or "").strip()
                raw_txt = normalize_spaces(opt.text).lower()
                if raw_val == "" or raw_txt in ("", "none", "select subject", "-- select --"):
                    chosen = opt
                    break
            except StaleElementReferenceException:
                continue

    if chosen is not None:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", chosen)
        try:
            chosen.click()
        except ElementClickInterceptedException:
            driver.execute_script("arguments[0].click();", chosen)
    else:
        webdriver.ActionChains(driver).send_keys(Keys.ESCAPE).perform()

    wait.until(EC.invisibility_of_element(listbox))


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


def open_lead_email_modal(driver, wait):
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
        icons = drv.find_elements(
            By.XPATH,
            "//*[contains(@data-testid, 'EmailIcon') or contains(@data-testid, 'MailIcon')]"
            "[not(ancestor::aside) and not(ancestor::nav)]",
        )
        if len(icons) >= LEAD_ROW_INDEX:
            return icons[LEAD_ROW_INDEX - 1]
        return False

    icon = wait.until(_find_email_trigger)
    clickable_parents = icon.find_elements(
        By.XPATH, "./ancestor::*[self::button or self::a or @role='button'][1]"
    )
    trigger = clickable_parents[0] if clickable_parents else icon

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", trigger)
    try:
        wait.until(EC.element_to_be_clickable(trigger)).click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", trigger)

    wait.until(EC.visibility_of_element_located(SEND_EMAIL_HEADING))


def ensure_send_email_modal_open(driver, wait):
    # Never call driver.refresh() on /AgentLeads (SPA direct reload returns Not Found).
    headings = [el for el in driver.find_elements(*SEND_EMAIL_HEADING) if el.is_displayed()]
    if headings:
        return
    open_lead_email_modal(driver, wait)


driver = webdriver.Chrome()
driver.maximize_window()

wait = WebDriverWait(driver, 90)
short_wait = WebDriverWait(driver, 3)

accepted_when_empty = []
blocked_when_empty = []
current_step = "Init"

try:
    current_step = "Open URL"
    print("SEND EMAIL: ONE EMPTY FIELD PER ITERATION")
    print("-----------------------------------")

    driver.get(URL)
    print("Website opened.")

    current_step = "Login"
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

    for idx, (empty_attr, empty_label) in enumerate(EMPTY_FIELD_CASES, start=1):
        current_step = f"Iter {idx} ({empty_label}): ensure Send An Email modal open"
        print(
            f"\n=== Iteration {idx}/{len(EMPTY_FIELD_CASES)}: Empty = '{empty_label}' ({empty_attr}) ==="
        )
        ensure_send_email_modal_open(driver, wait)

        current_step = f"Iter {idx} ({empty_label}): From field"
        fill_optional_input(
            driver, FROM_INPUT, "From", FROM_EMAIL, empty_attr == "from"
        )

        current_step = f"Iter {idx} ({empty_label}): To field"
        fill_optional_input(
            driver, TO_INPUT, "To", TO_EMAIL, empty_attr == "to"
        )

        current_step = f"Iter {idx} ({empty_label}): Subject dropdown"
        if empty_attr == "subject":
            select_subject_value(driver, wait, "")
            print("  - Left 'Subject' EMPTY")
        else:
            select_subject_value(driver, wait, EMAIL_SUBJECT)
            print(f"  - Set Subject -> '{EMAIL_SUBJECT}'")

        current_step = f"Iter {idx} ({empty_label}): Text field"
        fill_optional_input(
            driver, TEXT_INPUT, "Text", EMAIL_BODY, empty_attr == "text"
        )

        current_step = f"Iter {idx} ({empty_label}): click SEND"
        send_button = wait.until(EC.element_to_be_clickable(SEND_BUTTON))
        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", send_button
        )
        try:
            send_button.click()
        except ElementClickInterceptedException:
            driver.execute_script("arguments[0].click();", send_button)
        print("  - Clicked SEND.")

        current_step = f"Iter {idx} ({empty_label}): check modal state after SEND"
        try:
            short_wait.until(EC.invisibility_of_element_located(SEND_EMAIL_HEADING))
            print(f"  - [ACCEPTED] Email went through when '{empty_label}' was empty.")
            accepted_when_empty.append(empty_label)
        except TimeoutException:
            print(
                f"  - [BLOCKED] Email did not close modal when '{empty_label}' was empty."
            )
            blocked_when_empty.append(empty_label)

    print("\n-----------------------------------")
    print(f"Total iterations: {len(EMPTY_FIELD_CASES)}")
    print(
        f"Accepted when empty ({len(accepted_when_empty)}): {', '.join(accepted_when_empty) or 'None'}"
    )
    print(
        f"Blocked when empty ({len(blocked_when_empty)}): {', '.join(blocked_when_empty) or 'None'}"
    )
    print("-----------------------------------")

except TimeoutException as err:
    driver.save_screenshot("send_email_empty_field_timeout.png")
    print("-----------------------------------")
    print("TEST ERROR: TIMEOUT")
    print("Failed at:", current_step)
    print("Current URL:", driver.current_url)
    print("Details:", err)
    print("-----------------------------------")
    raise

except Exception as error:
    driver.save_screenshot("send_email_empty_field_error.png")
    print("-----------------------------------")
    print("TEST ERROR")
    print("Failed at:", current_step)
    print(error)
    print("-----------------------------------")
    raise

finally:
    try:
        input("\nPress Enter to close the browser...")
    except EOFError:
        pass
    driver.quit()
