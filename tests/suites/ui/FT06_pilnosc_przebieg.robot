*** Settings ***
Documentation       FT-06: Klasyfikacja pilności przypomnienia według przebiegu (wartości brzegowe).
...                 Technika: analiza wartości brzegowych (2-wartościowa, granice 0, 50 i 100 km do terminu).
...                 Poziom: testowanie systemowe. Funkcje: F03, F06. Bieżący przebieg: rekord licznika 10600 km.
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/RemindersTab.resource
Suite Setup         FT-06 Suite Setup
Suite Teardown      FT-06 Suite Teardown
Test Template       Odometer Urgency Row
Test Tags           FT-06    F03    F06    ui    priorytet-wysoki


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***                                      DESCRIPTION     DUE_ODOMETER    EXPECTED_URGENCY
FT-06 Krok 1 Lista przypomnień jest pusta
    [Template]    NONE
    Open Vehicle Page    ${VEHICLE_ID}    reminder
    Reminder List Should Be Empty

FT-06 W1 Przebieg 10599 (-1 km)                         BVA-ODO-1       10599           Past Due
FT-06 W2 Przebieg 10600 (0 km)                          BVA-ODO-2       10600           Very Urgent
FT-06 W3 Przebieg 10649 (49 km)                         BVA-ODO-3       10649           Very Urgent
FT-06 W4 Przebieg 10650 (50 km)                         BVA-ODO-4       10650           Urgent
FT-06 W5 Przebieg 10699 (99 km)                         BVA-ODO-5       10699           Urgent
FT-06 W6 Przebieg 10700 (100 km)                        BVA-ODO-6       10700           Not Urgent

FT-06 Krok 5 Liczniki pilności nad tabelą
    [Template]    NONE
    Open Vehicle Page    ${VEHICLE_ID}    reminder
    FOR    ${urgency}    ${count}    IN    &{FT06_EXPECTED_COUNTERS}
        Urgency Counter Should Be    ${urgency}    ${count}
    END


*** Keywords ***
FT-06 Suite Setup
    Prepare Main Instance
    ${vehicle_id}=    Create Test Vehicle    ${FT06_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Add Odometer Record Via Api    ${vehicle_id}    ${FT06_CURRENT_ODOMETER}
    Open Application Browser

FT-06 Suite Teardown
    Delete Vehicles With Plate    ${FT06_PLATE}
    Close Application Browser

Odometer Urgency Row
    [Arguments]    ${description}    ${due_odometer}    ${expected_urgency}
    Open Vehicle Page    ${VEHICLE_ID}    reminder
    Add Odometer Reminder Via Ui    ${description}    ${due_odometer}
    Reminder Should Be Listed    ${description}
    Reminder Urgency Should Be    ${description}    ${expected_urgency}
