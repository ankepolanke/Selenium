*** Settings ***
Documentation       Wspólne słowa kluczowe: przeglądarka, synchronizacja z AJAX, okna SweetAlert2, asercje pól formularzy.
Library             SeleniumLibrary    timeout=10s    implicit_wait=0s    run_on_failure=Capture Page Screenshot
Library             Collections
Library             String
Library             ../libraries/LubeLoggerLibrary.py
Variables           ../variables/config.py
Variables           ../variables/testdata.py


*** Variables ***
${SWAL_POPUP}               css:.swal2-popup:not(.swal2-toast)
${SWAL_CONFIRM}             css:.swal2-popup:not(.swal2-toast) button.swal2-confirm
${SWAL_CANCEL}              css:.swal2-popup:not(.swal2-toast) button.swal2-cancel
${SWAL_TITLE}               css:.swal2-popup:not(.swal2-toast) .swal2-title
${SWAL_VALIDATION}          css:.swal2-popup:not(.swal2-toast) .swal2-validation-message
${SWAL_TOAST_TITLE}         css:.swal2-toast .swal2-title


*** Keywords ***
Open Application Browser
    [Arguments]    ${url}=${BASE_URL}
    Open Browser    ${url}    ${BROWSER}    remote_url=${REMOTE_URL}    options=${BROWSER_OPTIONS}
    Set Window Size    ${WINDOW_WIDTH}    ${WINDOW_HEIGHT}
    Set Selenium Timeout    ${SELENIUM_TIMEOUT}
    Set Selenium Implicit Wait    ${SELENIUM_IMPLICIT_WAIT}

Close Application Browser
    Close All Browsers

Prepare Main Instance
    Main Instance Should Be Healthy
    Apply Baseline User Settings

Wait For Ajax To Finish
    [Documentation]    LubeLogger doładowuje widoki przez $.get/$.post, więc stan strony ustala się dopiero po jQuery.active == 0.
    Wait For Condition    return (window.jQuery === undefined) || (window.jQuery.active === 0);    timeout=${SELENIUM_TIMEOUT}

Wait Until Modal Is Open
    [Documentation]    Klasa „show” pojawia się na początku animacji, a Bootstrap 5 przenosi fokus na modal dopiero po jej
    ...    zakończeniu. Tekst wpisany wcześniej potrafi trafić poza pole, stąd czekanie na _isTransitioning == false.
    [Arguments]    ${modal_id}
    Wait Until Element Is Visible    css:#${modal_id}.modal.show    timeout=${MODAL_TIMEOUT}
    Wait For Condition
    ...    var el = document.getElementById('${modal_id}'); if (!el || !el.classList.contains('show')) { return false; } if (!window.bootstrap || !window.bootstrap.Modal) { return true; } var modal = window.bootstrap.Modal.getInstance(el); return !!modal && modal._isTransitioning === false;
    ...    timeout=${MODAL_TIMEOUT}
    Wait For Ajax To Finish

Wait Until Modal Is Closed
    [Arguments]    ${modal_id}
    Wait Until Page Does Not Contain Element    css:#${modal_id}.modal.show    timeout=${MODAL_TIMEOUT}
    Wait Until Element Is Not Visible    css:#${modal_id}    timeout=${MODAL_TIMEOUT}
    Wait For Ajax To Finish

Modal Should Stay Open
    [Arguments]    ${modal_id}
    Sleep    0.5s    reason=Czas na ewentualne (niepożądane) zamknięcie modala po kliknięciu zapisu
    Wait For Ajax To Finish
    ${is_open}=    Run Keyword And Return Status    Element Should Be Visible    css:#${modal_id}.modal.show
    Should Be True    ${is_open}
    ...    msg=Modal '${modal_id}' został zamknięty: formularz zaakceptował dane, które powinny zostać odrzucone.

Field Should Be Marked Invalid
    [Arguments]    ${locator}
    Wait Until Keyword Succeeds    5s    250ms    Attribute Should Contain    ${locator}    class    is-invalid

Field Should Not Be Marked Invalid
    [Arguments]    ${locator}
    ${classes}=    Get Element Attribute    ${locator}    class
    Should Not Contain    ${classes}    is-invalid

Attribute Should Contain
    [Arguments]    ${locator}    ${attribute}    ${expected}
    ${value}=    Get Element Attribute    ${locator}    ${attribute}
    Should Contain    ${value}    ${expected}

Type Into Field
    [Documentation]    Ponawia wpisanie (najwyżej 3 razy), gdy pole po utracie fokusu nie zawiera dokładnie tej wartości;
    ...    inaczej test oceniałby walidację formularza dla innych danych niż zaplanowane.
    [Arguments]    ${locator}    ${value}
    Wait Until Element Is Visible    ${locator}
    Wait Until Keyword Succeeds    3x    200ms    Type Into Field And Verify    ${locator}    ${value}

Type Into Field And Verify
    [Arguments]    ${locator}    ${value}
    Clear Element Text    ${locator}
    IF    $value != ''    Input Text    ${locator}    ${value}    clear=False
    ${actual}=    Get Value    ${locator}
    Should Be Equal    ${actual}    ${value}
    ...    msg=Pole '${locator}' zawiera '${actual}' zamiast wpisanej wartości '${value}'.    values=False

Set Checkbox State
    [Arguments]    ${locator}    ${checked}
    ${checked}=    Convert To Boolean    ${checked}
    IF    ${checked}
        Select Checkbox    ${locator}
    ELSE
        Unselect Checkbox    ${locator}
    END

Wait Until Sweet Alert Is Open
    [Arguments]    ${title}
    Wait Until Element Is Visible    ${SWAL_POPUP}    timeout=${MODAL_TIMEOUT}
    Wait Until Element Contains    ${SWAL_TITLE}    ${title}

Confirm Sweet Alert
    Click Button    ${SWAL_CONFIRM}

Sweet Alert Validation Message Should Be
    [Arguments]    ${expected}
    Wait Until Element Is Visible    ${SWAL_VALIDATION}
    Element Text Should Be    ${SWAL_VALIDATION}    ${expected}

Sweet Alert Should Be Closed
    Wait Until Page Does Not Contain Element    ${SWAL_POPUP}    timeout=${MODAL_TIMEOUT}

Toast Message Should Be
    [Arguments]    ${expected}
    Wait Until Element Is Visible    ${SWAL_TOAST_TITLE}
    Element Text Should Be    ${SWAL_TOAST_TITLE}    ${expected}

Location Path Should Be
    [Arguments]    ${expected_path}
    ${path}=    Execute Javascript    return window.location.pathname;
    Should Be Equal As Strings    ${path}    ${expected_path}    ignore_case=True

Wait Until Location Path Is
    [Arguments]    ${expected_path}    ${timeout}=10s
    Wait Until Keyword Succeeds    ${timeout}    250ms    Location Path Should Be    ${expected_path}
