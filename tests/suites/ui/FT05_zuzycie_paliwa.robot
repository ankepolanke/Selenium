*** Settings ***
Documentation       FT-05: Obliczanie zużycia paliwa dla sekwencji tankowań pełnych, częściowych i pominiętych.
...                 Technika: testowanie w oparciu o tablicę decyzyjną (reguły 1–4, rekordy R1–R5).
...                 Poziom: testowanie systemowe. Funkcje: F02, F08, F10. Dane przygotowane przez REST API.
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/FuelTab.resource
Suite Setup         FT-05 Suite Setup
Suite Teardown      FT-05 Suite Teardown
Test Tags           FT-05    F02    F08    F10    ui    priorytet-wysoki


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***
FT-05 Zużycie paliwa dla tankowań pełnych, częściowych i pominiętych
    Open Vehicle Page    ${VEHICLE_ID}    gas
    Gas Record Count Should Be    5
    Element Should Contain    xpath://div[@id='gas-tab-pane']//th[@data-column='fueleconomy']    l/100km
    ${values}=    Get Fuel Economy Column Values
    Length Should Be    ${values}    5
    FOR    ${index}    ${record}    IN ENUMERATE    @{FT05_RECORDS}
        Fuel Economy Value Should Be    ${values}[${index}]    ${record}[6]
    END
    ${average}=    Get Fuel Label Text    ${GAS_AVERAGE_LABEL}
    Should Start With    ${average}    Average Fuel Economy:
    Ui Number Should Be    ${average}    ${FT05_EXPECTED_AVERAGE}
    ${distance}=    Get Fuel Label Text    ${GAS_TOTAL_DISTANCE_LABEL}
    Should Be Equal As Strings    ${distance}    Total Distance: ${FT05_EXPECTED_TOTAL_DISTANCE} km
    ${fuel}=    Get Fuel Label Text    ${GAS_TOTAL_FUEL_LABEL}
    Should Be Equal As Strings    ${fuel}    Total Fuel Consumed: ${FT05_EXPECTED_TOTAL_FUEL}
    Switch To Vehicle Tab    report
    ${dashboard_average}=    Get Dashboard Average Fuel Economy
    Ui Number Should Be    ${dashboard_average}    ${FT05_EXPECTED_AVERAGE}
    Should Contain    ${dashboard_average}    l/100km
    ${last_odometer}=    Get Dashboard Last Reported Odometer
    Should Be Equal As Strings    ${last_odometer}    ${FT05_EXPECTED_LAST_ODOMETER}


*** Keywords ***
FT-05 Suite Setup
    Prepare Main Instance
    ${vehicle_id}=    Create Test Vehicle    ${FT05_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    FOR    ${record}    IN    @{FT05_RECORDS}
        Add Gas Record Via Api    ${vehicle_id}    ${record}[0]    ${record}[1]    ${record}[2]    ${record}[3]
        ...    is_fill_to_full=${record}[4]    missed_fuel_up=${record}[5]
    END
    Open Application Browser

FT-05 Suite Teardown
    Delete Vehicles With Plate    ${FT05_PLATE}
    Close Application Browser

Fuel Economy Value Should Be
    [Documentation]    „---” porównywane dosłownie, liczby porównywane jako wartości liczbowe.
    [Arguments]    ${actual}    ${expected}
    IF    $expected == '---'
        Should Be Equal As Strings    ${actual}    ---
    ELSE
        Ui Number Should Be    ${actual}    ${expected}
    END
