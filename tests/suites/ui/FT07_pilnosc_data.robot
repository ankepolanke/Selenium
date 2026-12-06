*** Settings ***
Documentation       FT-07: Klasyfikacja pilności przypomnienia według daty (wartości brzegowe).
...                 Technika: analiza wartości brzegowych (2-wartościowa, granice 0, 7 i 30 dni do terminu).
...                 Poziom: testowanie systemowe. Funkcja: F03. Przypomnienia tworzone przez REST API (RequestsLibrary).
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/RemindersTab.resource
Resource            ../../resources/api.resource
Suite Setup         FT-07 Suite Setup
Suite Teardown      FT-07 Suite Teardown
Test Template       Date Urgency Row
Test Tags           FT-07    F03    ui    priorytet-wysoki


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***                                      DESCRIPTION     DAYS_TO_DUE     EXPECTED_URGENCY
FT-07 W1 Termin D-1                                     BVA-DATE-1      -1              Past Due
FT-07 W2 Termin D                                       BVA-DATE-2      0               Very Urgent
FT-07 W3 Termin D+6                                     BVA-DATE-3      6               Very Urgent
FT-07 W4 Termin D+7                                     BVA-DATE-4      7               Urgent
FT-07 W5 Termin D+29                                    BVA-DATE-5      29              Urgent
FT-07 W6 Termin D+30                                    BVA-DATE-6      30              Not Urgent


*** Keywords ***
FT-07 Suite Setup
    Prepare Main Instance
    Create Api Session
    ${vehicle_id}=    Create Test Vehicle    ${FT07_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Open Application Browser

FT-07 Suite Teardown
    Delete Vehicles With Plate    ${FT07_PLATE}
    Close Application Browser

Date Urgency Row
    [Arguments]    ${description}    ${days_to_due}    ${expected_urgency}
    ${due_date}=    Get App Date    ${days_to_due}    iso
    ${body}=    Create Dictionary    description=${description}    metric=Date    dueDate=${due_date}
    ${response}=    Post Reminder Via Api    ${VEHICLE_ID}    ${body}
    Response Should Be Operation Success    ${response}    Reminder Record Added
    Open Vehicle Page    ${VEHICLE_ID}    reminder
    Reminder Should Be Listed    ${description}
    Reminder Urgency Should Be    ${description}    ${expected_urgency}
