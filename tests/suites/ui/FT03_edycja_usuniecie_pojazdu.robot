*** Settings ***
Documentation       FT-03: Edycja i usunięcie pojazdu.
...                 Technika: testowanie CRUD (Update, Delete). Poziom: testowanie systemowe. Funkcje: F01, F09.
Resource            ../../resources/pages/GaragePage.resource
Resource            ../../resources/pages/VehicleModal.resource
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/api.resource
Suite Setup         FT-03 Suite Setup
Suite Teardown      FT-03 Suite Teardown
Test Tags           FT-03    F01    F09    ui    priorytet-sredni


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***
FT-03 Edycja i usunięcie pojazdu
    Open Vehicle Page    ${VEHICLE_ID}
    Vehicle Header Should Contain    2018 Skoda Octavia    ${FT03_PLATE}
    Open Edit Vehicle Modal From Header
    Edit Vehicle Modal Should Contain    2018    Skoda    Octavia    ${FT03_PLATE}
    Type Into Field    ${VEHICLE_YEAR}    ${FT03_EDITED_YEAR}
    Type Into Field    ${VEHICLE_MODEL}    ${FT03_EDITED_MODEL}
    Submit Edit Vehicle Form
    Wait Until Modal Is Closed    ${EDIT_VEHICLE_MODAL_ID}
    Vehicle Header Should Contain    ${FT03_EDITED_YEAR} Skoda ${FT03_EDITED_MODEL}    ${FT03_PLATE}
    Reload Vehicle Page
    Vehicle Header Should Contain    ${FT03_EDITED_YEAR} Skoda ${FT03_EDITED_MODEL}    ${FT03_PLATE}
    Open Edit Vehicle Modal From Header
    Edit Vehicle Modal Should Contain    ${FT03_EDITED_YEAR}    Skoda    ${FT03_EDITED_MODEL}    ${FT03_PLATE}
    Click Delete Vehicle
    Wait Until Sweet Alert Is Open    Confirm Deletion?
    Confirm Sweet Alert
    Wait Until Location Path Is    /Home
    Wait Until Element Is Visible    ${GARAGE_ADD_TILE}
    Wait For Ajax To Finish
    Garage Should Not Show Vehicle With Plate    ${FT03_PLATE}
    Vehicle Should Not Exist Via Api    ${FT03_PLATE}


*** Keywords ***
FT-03 Suite Setup
    Prepare Main Instance
    Create Api Session
    ${vehicle_id}=    Create Test Vehicle    ${FT03_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Open Application Browser

FT-03 Suite Teardown
    Delete Vehicles With Plate    ${FT03_PLATE}
    Close Application Browser
