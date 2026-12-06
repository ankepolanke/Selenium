*** Settings ***
Documentation       FT-02: Odrzucenie niepoprawnych danych w formularzu pojazdu (7 wierszy, Test Template).
...                 Technika: analiza wartości brzegowych (3-wartościowa dla Year wokół 1900/1901),
...                 podział na klasy równoważności (klasy niepoprawne). Poziom: testowanie systemowe. Funkcja: F01.
Resource            ../../resources/pages/GaragePage.resource
Resource            ../../resources/pages/VehicleModal.resource
Resource            ../../resources/api.resource
Suite Setup         FT-02 Suite Setup
Suite Teardown      FT-02 Suite Teardown
Test Setup          Delete Vehicles With Plate    ${FT02_BASE}[plate]
Test Teardown       Delete Vehicles With Plate    ${FT02_BASE}[plate]
Test Template       Vehicle Form Validation Row
Test Tags           FT-02    F01    ui    priorytet-sredni


*** Test Cases ***                                      FIELD           VALUE       EXPECTED
FT-02 W1 Year 1899 (poniżej granicy)                    year            1899        rejected
FT-02 W2 Year 1900 (granica wg podpowiedzi)             year            1900        rejected
FT-02 W3 Year 1901 (najmniejsza poprawna)               year            1901        accepted
FT-02 W4 Make puste                                     make            ${EMPTY}    rejected
FT-02 W5 Model puste                                    model           ${EMPTY}    rejected
FT-02 W6 License Plate puste                            plate           ${EMPTY}    rejected
FT-02 W7 Sold Date przed Purchased Date                 dates           ${EMPTY}    rejected


*** Keywords ***
FT-02 Suite Setup
    Prepare Main Instance
    Create Api Session
    Open Application Browser

FT-02 Suite Teardown
    Delete Vehicles With Plate    ${FT02_BASE}[plate]
    Close Application Browser

Vehicle Form Validation Row
    [Arguments]    ${field}    ${value}    ${expected}
    ${initial_count}=    Get Vehicle Count Via Api
    Open Garage
    Click Add Vehicle Tile
    Add Vehicle Modal Should Be Open With Empty Fields
    &{data}=    Copy Dictionary    ${FT02_BASE}
    IF    $field != 'dates'    Set To Dictionary    ${data}    ${field}=${value}
    Fill Vehicle Form    ${data}[year]    ${data}[make]    ${data}[model]    ${data}[plate]
    IF    $field == 'dates'
        Expand Purchase Information Section
        Fill Purchase And Sold Dates    ${FT02_PURCHASE_DATE}    ${FT02_SOLD_DATE}
    END
    Submit Add Vehicle Form
    IF    $expected == 'rejected'
        Modal Should Stay Open    ${ADD_VEHICLE_MODAL_ID}
        IF    $field == 'dates'
            Field Should Be Marked Invalid    ${VEHICLE_PURCHASE_DATE}
            Field Should Be Marked Invalid    ${VEHICLE_SOLD_DATE}
        ELSE
            ${locator}=    Get Vehicle Field Locator    ${field}
            Field Should Be Marked Invalid    ${locator}
        END
        ${final_count}=    Get Vehicle Count Via Api
        Should Be Equal As Integers    ${final_count}    ${initial_count}
    ELSE
        Wait Until Modal Is Closed    ${ADD_VEHICLE_MODAL_ID}
        Garage Should Show Vehicle Tile    ${data}[year]    ${data}[make]    ${data}[model]    ${data}[plate]
        ${final_count}=    Get Vehicle Count Via Api
        Should Be Equal As Integers    ${final_count}    ${initial_count + 1}
    END

Get Vehicle Field Locator
    [Arguments]    ${field}
    &{locators}=    Create Dictionary    year=${VEHICLE_YEAR}    make=${VEHICLE_MAKE}    model=${VEHICLE_MODEL}
    ...    plate=${VEHICLE_PLATE}
    RETURN    ${locators}[${field}]
