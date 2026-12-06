*** Settings ***
Documentation       FT-15: Walidacja danych wejściowych endpointu przypomnień w REST API (6 wierszy, Test Template).
...                 Technika: podział na klasy równoważności (klasy niepoprawne danych wejściowych).
...                 Poziom: testowanie integracji modułów (interfejs REST API). Funkcje: F09, F03.
Resource            ../../resources/api.resource
Resource            ../../resources/common.resource
Suite Setup         FT-15 Suite Setup
Suite Teardown      Delete Vehicles With Plate    ${FT15_PLATE}
Test Template       Invalid Reminder Request Row
Test Tags           FT-15    F09    F03    api    priorytet-sredni


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***                                      USE_VEHICLE     BODY                                    EXPECTED_MESSAGE
FT-15 W1 vehicleId=0                                    ${False}        ${FT15_VALID_BODY}                      Must provide a valid vehicle id
FT-15 W2 Brak opisu                                     ${True}         ${FT15_BODY_NO_DESCRIPTION}             Input object invalid, Description and Metric cannot be empty.
FT-15 W3 Nieznana metryka                               ${True}         ${FT15_BODY_UNKNOWN_METRIC}             Input object invalid, values for Metric(Date, Odometer, Both) is invalid.
FT-15 W4 Metryka Date bez daty                          ${True}         ${FT15_BODY_DATE_WITHOUT_DATE}          Input object invalid, DueDate must be valid if Metric is Date
FT-15 W5 Nienumeryczny przebieg                         ${True}         ${FT15_BODY_TEXT_ODOMETER}              Input object invalid, DueOdometer must be valid if Metric is Odometer
FT-15 W6 Metryka Both bez przebiegu                     ${True}         ${FT15_BODY_BOTH_WITHOUT_ODOMETER}      Input object invalid, DueDate and DueOdometer must be valid if Metric is Both

FT-15 Krok 2 Lista przypomnień pojazdu jest pusta
    [Template]    NONE
    ${reminders}=    Get Reminders Via Api    ${VEHICLE_ID}
    Length Should Be    ${reminders}    0


*** Keywords ***
FT-15 Suite Setup
    Main Instance Should Be Healthy
    Create Api Session
    ${vehicle_id}=    Create Test Vehicle    ${FT15_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}

Invalid Reminder Request Row
    [Arguments]    ${use_vehicle}    ${body}    ${expected_message}
    ${vehicle_id}=    Set Variable If    ${use_vehicle}    ${VEHICLE_ID}    0
    ${response}=    Post Reminder Via Api    ${vehicle_id}    ${body}
    Response Should Be Operation Failure    ${response}    ${expected_message}
