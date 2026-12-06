*** Settings ***
Documentation       FT-14: Tankowanie dodane przez REST API jest widoczne w UI.
...                 Technika: podział na klasy równoważności (klasa poprawnego żądania API).
...                 Poziom: testowanie integracji modułów (API → logika → baza danych → UI). Funkcje: F02, F09.
Resource            ../../resources/api.resource
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/FuelTab.resource
Suite Setup         FT-14 Suite Setup
Suite Teardown      FT-14 Suite Teardown
Test Tags           FT-14    F02    F09    api    ui    priorytet-sredni


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***
FT-14 Tankowanie dodane przez REST API jest widoczne w UI
    ${date}=    Get App Date    -1    iso
    ${body}=    Create Dictionary    date=${date}    odometer=${FT14_ODOMETER}    fuelConsumed=${FT14_FUEL}
    ...    cost=${FT14_COST}    isFillToFull=true    missedFuelUp=false    notes=${FT14_NOTES}
    ${response}=    Post Gas Record Via Api    ${VEHICLE_ID}    ${body}
    Response Should Be Operation Success    ${response}    Gas Record Added
    ${record_id}=    Set Variable    ${response.json()['additionalData']['recordId']}
    Should Be True    ${record_id} > 0
    ${records}=    Get Gas Records Via Api    ${VEHICLE_ID}
    Length Should Be    ${records}    1
    ${record}=    Get From List    ${records}    0
    Should Be Equal As Numbers    ${record['odometer']}    ${FT14_ODOMETER}
    Should Be Equal As Numbers    ${record['fuelConsumed']}    ${FT14_FUEL}
    Should Be Equal As Numbers    ${record['cost']}    ${FT14_COST}
    Should Be Equal As Strings    ${record['notes']}    ${FT14_NOTES}
    Open Vehicle Page    ${VEHICLE_ID}    gas
    Gas Record Count Should Be    1
    ${date_text}=    Get Gas Cell Text    1    daterefueled
    Ui Date Should Be App Date    ${date_text}    -1
    Gas Row Should Have Values    1    ${FT14_ODOMETER}    ${FT14_FUEL}    ${FT14_COST}


*** Keywords ***
FT-14 Suite Setup
    Prepare Main Instance
    Create Api Session
    ${vehicle_id}=    Create Test Vehicle    ${FT14_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Open Application Browser

FT-14 Suite Teardown
    Delete Vehicles With Plate    ${FT14_PLATE}
    Close Application Browser
