*** Settings ***
Documentation       FT-04: Dodanie tankowania i walidacja danych tankowania (5 wierszy, Test Template).
...                 Technika: analiza wartości brzegowych (2-wartościowa: ilość 0 / 0.01, przebieg −1),
...                 podział na klasy równoważności (brak kosztu). Poziom: testowanie systemowe. Funkcja: F02.
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/FuelTab.resource
Suite Setup         FT-04 Suite Setup
Suite Teardown      FT-04 Suite Teardown
Test Template       Gas Record Validation Row
Test Tags           FT-04    F02    ui    priorytet-wysoki


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***                                      FIELD           VALUE       EXPECTED
FT-04 W1 Fuel Consumption 0                             fuel            0           rejected
FT-04 W2 Fuel Consumption 0.01                          fuel            0.01        accepted
FT-04 W3 Odometer -1                                    odometer        -1          rejected
FT-04 W4 Cost puste                                     cost            ${EMPTY}    rejected
FT-04 W5 Dane bazowe                                    none            ${EMPTY}    accepted


*** Keywords ***
FT-04 Suite Setup
    Prepare Main Instance
    ${vehicle_id}=    Create Test Vehicle    ${FT04_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Open Application Browser

FT-04 Suite Teardown
    Delete Vehicles With Plate    ${FT04_PLATE}
    Close Application Browser

Gas Record Validation Row
    [Arguments]    ${field}    ${value}    ${expected}
    Open Vehicle Page    ${VEHICLE_ID}    gas
    Fuel Tab Should Be Displayed
    ${count_before}=    Get Gas Record Count
    Open Add Gas Record Modal
    Gas Date Field Should Contain App Date    0
    &{data}=    Copy Dictionary    ${FT04_BASE}
    IF    $field != 'none'    Set To Dictionary    ${data}    ${field}=${value}
    Fill Gas Record Form    ${data}[odometer]    ${data}[fuel]    ${data}[cost]    fill_to_full=${True}
    Submit Gas Record Form
    IF    $expected == 'rejected'
        Modal Should Stay Open    ${GAS_MODAL_ID}
        ${locator}=    Get Gas Field Locator    ${field}
        Field Should Be Marked Invalid    ${locator}
        Close Gas Record Modal
        Gas Record Count Should Be    ${count_before}
    ELSE
        Wait Until Modal Is Closed    ${GAS_MODAL_ID}
        Wait For Ajax To Finish
        Wait Until Keyword Succeeds    5s    250ms    Gas Record Count Should Be    ${count_before + 1}
        Gas Table Should Contain Row With Values    ${data}[odometer]    ${data}[fuel]    ${data}[cost]
    END

Get Gas Field Locator
    [Arguments]    ${field}
    &{locators}=    Create Dictionary    fuel=${GAS_FUEL}    odometer=${GAS_ODOMETER}    cost=${GAS_COST}
    RETURN    ${locators}[${field}]

Gas Table Should Contain Row With Values
    [Arguments]    ${odometer}    ${fuel}    ${cost}
    ${rows}=    Get Element Count    ${GAS_TABLE_ROWS}
    ${found}=    Set Variable    ${False}
    FOR    ${index}    IN RANGE    1    ${rows + 1}
        ${matches}=    Run Keyword And Return Status    Gas Row Should Have Values    ${index}    ${odometer}    ${fuel}    ${cost}
        IF    ${matches}
            ${found}=    Set Variable    ${True}
            BREAK
        END
    END
    Should Be True    ${found}    msg=Brak wiersza tankowania: przebieg ${odometer}, ilość ${fuel}, koszt ${cost}.
