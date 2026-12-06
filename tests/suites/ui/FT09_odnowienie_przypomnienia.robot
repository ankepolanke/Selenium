*** Settings ***
Documentation       FT-09: Odnowienie przypomnienia cyklicznego po wykonaniu serwisu.
...                 Technika: testowanie oparte na przypadkach użycia (UC „Wykonanie zaplanowanej wymiany oleju”,
...                 scenariusz główny). Poziom: testowanie akceptacyjne (symulowany UAT). Funkcje: F03, F04, F06.
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/RemindersTab.resource
Resource            ../../resources/pages/ServiceTab.resource
Suite Setup         FT-09 Suite Setup
Suite Teardown      FT-09 Suite Teardown
Test Tags           FT-09    F03    F04    F06    ui    priorytet-wysoki    akceptacyjny


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***
FT-09 Odnowienie przypomnienia cyklicznego po wykonaniu serwisu
    Open Vehicle Page    ${VEHICLE_ID}    reminder
    Reminder Urgency Should Be    ${FT09_REMINDER}    Very Urgent
    Switch To Vehicle Tab    servicerecord
    Open Add Service Record Modal
    Service Date Field Should Contain App Date    0
    Fill Service Odometer    ${FT09_SERVICE_ODOMETER}
    Select Recurring Reminder For Service    ${FT09_REMINDER}
    Service Description Should Be    ${FT09_REMINDER}
    Fill Service Cost    ${FT09_SERVICE_COST}
    Submit Service Record Form
    Service Record Should Have Values    ${FT09_REMINDER}    ${FT09_SERVICE_ODOMETER}    ${FT09_SERVICE_COST}
    Switch To Vehicle Tab    reminder
    ${metric}=    Get Reminder Metric Text    ${FT09_REMINDER}
    Ui Number Should Be    ${metric}    ${FT09_EXPECTED_NEXT_DUE}
    Reminder Urgency Should Be    ${FT09_REMINDER}    Not Urgent


*** Keywords ***
FT-09 Suite Setup
    # Przypomnienie cykliczne tylko przez UI: REST API nie obsługuje przypomnień cyklicznych.
    Prepare Main Instance
    ${vehicle_id}=    Create Test Vehicle    ${FT09_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Add Odometer Record Via Api    ${vehicle_id}    ${FT09_CURRENT_ODOMETER}
    Open Application Browser
    Open Vehicle Page    ${vehicle_id}    reminder
    Open Add Reminder Modal
    Fill Odometer Reminder Form    ${FT09_REMINDER}    ${FT09_REMINDER_DUE}
    Configure Recurring Odometer Interval    ${FT09_INTERVAL_OPTION}    fixed_intervals=${False}
    Submit Reminder Form
    Reminder Should Be Listed    ${FT09_REMINDER}

FT-09 Suite Teardown
    Delete Vehicles With Plate    ${FT09_PLATE}
    Close Application Browser
