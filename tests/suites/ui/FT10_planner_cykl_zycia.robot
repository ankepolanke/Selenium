*** Settings ***
Documentation       FT-10: Cykl życia zadania w plannerze z konwersją na rekord serwisowy.
...                 Technika: testowanie przejść pomiędzy stanami (Planned → Doing → Testing → Done; wszystkie poprawne
...                 przejścia i jedno przejście z niespełnionym warunkiem). Poziom: testowanie systemowe. Funkcje: F07, F04.
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/PlannerTab.resource
Resource            ../../resources/pages/ServiceTab.resource
Suite Setup         FT-10 Suite Setup
Suite Teardown      FT-10 Suite Teardown
Test Tags           FT-10    F07    F04    ui    priorytet-sredni


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***
FT-10 Cykl życia zadania w plannerze z konwersją na rekord serwisowy
    Open Vehicle Page    ${VEHICLE_ID}    plan
    Open Add Plan Record Modal
    Fill Plan Record Form    ${FT10_TASK}    ${FT10_COST}    type=ServiceRecord    priority=Normal    stage=Backlog
    Submit Plan Record Form
    Task Card Should Be In Column    Planned    ${FT10_TASK}
    Move Task Card Using Context Menu    Planned    ${FT10_TASK}    Doing
    Task Card Should Be In Column    Doing    ${FT10_TASK}
    Move Task Card Using Context Menu    Doing    ${FT10_TASK}    Testing
    Task Card Should Be In Column    Testing    ${FT10_TASK}
    Move Task Card Using Context Menu    Testing    ${FT10_TASK}    Done
    Mark Task As Done Dialog Should Be Open
    Confirm Sweet Alert
    Sweet Alert Validation Message Should Be    Please enter an odometer reading
    Element Should Be Visible    ${PLAN_DONE_ODOMETER}
    ${card_in_testing}=    Get Task Card Locator    Testing    ${FT10_TASK}
    Page Should Contain Element    ${card_in_testing}
    Confirm Mark Task As Done    ${FT10_DONE_ODOMETER}
    Sweet Alert Should Be Closed
    Wait For Ajax To Finish
    Task Card Should Be In Column    Done    ${FT10_TASK}
    Task Card Should Not Be Draggable    Done    ${FT10_TASK}
    Switch To Vehicle Tab    servicerecord
    Service Record Should Have Values    ${FT10_TASK}    ${FT10_DONE_ODOMETER}    ${FT10_COST}


*** Keywords ***
FT-10 Suite Setup
    Prepare Main Instance
    ${vehicle_id}=    Create Test Vehicle    ${FT10_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Open Application Browser

FT-10 Suite Teardown
    Delete Vehicles With Plate    ${FT10_PLATE}
    Close Application Browser
