*** Settings ***
Documentation       FT-08: Pilność przypomnienia „Whichever comes first” (data i przebieg).
...                 Technika: testowanie w oparciu o tablicę decyzyjną (pilność wg daty × pilność wg przebiegu,
...                 6 reguł). Poziom: testowanie systemowe. Funkcje: F03, F06. Bieżący przebieg 10600 km.
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/RemindersTab.resource
Resource            ../../resources/api.resource
Suite Setup         FT-08 Suite Setup
Suite Teardown      FT-08 Suite Teardown
Test Template       Both Metric Urgency Rule
Test Tags           FT-08    F03    F06    ui    priorytet-wysoki


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***                                                      RULE    DAYS    DUE_ODOMETER    EXPECTED_URGENCY
FT-08 R1 Data Not Urgent, przebieg Very Urgent                          R1      60      10620           Very Urgent
FT-08 R2 Data Urgent, przebieg Not Urgent                               R2      15      11600           Urgent
FT-08 R3 Data Not Urgent, przebieg Past Due                             R3      60      10590           Past Due
FT-08 R4 Data Past Due, przebieg Not Urgent                             R4      -3      11600           Past Due
FT-08 R5 Data Very Urgent, przebieg Urgent                              R5      3       10670           Very Urgent
FT-08 R6 Data Not Urgent, przebieg Not Urgent                           R6      60      11600           Not Urgent


*** Keywords ***
FT-08 Suite Setup
    Prepare Main Instance
    Create Api Session
    ${vehicle_id}=    Create Test Vehicle    ${FT08_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Add Odometer Record Via Api    ${vehicle_id}    ${FT08_CURRENT_ODOMETER}
    Open Application Browser

FT-08 Suite Teardown
    Delete Vehicles With Plate    ${FT08_PLATE}
    Close Application Browser

Both Metric Urgency Rule
    [Arguments]    ${rule}    ${days_to_due}    ${due_odometer}    ${expected_urgency}
    ${description}=    Set Variable    FT08-${rule}
    ${due_date}=    Get App Date    ${days_to_due}    iso
    ${body}=    Create Dictionary    description=${description}    metric=Both    dueDate=${due_date}
    ...    dueOdometer=${due_odometer}
    ${response}=    Post Reminder Via Api    ${VEHICLE_ID}    ${body}
    Response Should Be Operation Success    ${response}    Reminder Record Added
    Open Vehicle Page    ${VEHICLE_ID}    reminder
    Reminder Should Be Listed    ${description}
    Reminder Urgency Should Be    ${description}    ${expected_urgency}
