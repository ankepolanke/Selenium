*** Settings ***
Documentation       FT-11: Wyszukiwanie globalne rekordów ze znakami narodowymi i specjalnymi.
...                 Technika: zgadywanie błędów (atak usterek): kodowanie znaków diakrytycznych, wielkość liter,
...                 znaki specjalne HTML/JSON, dopasowanie do nazw pól. Poziom: testowanie systemowe. Funkcje: F12, F15.
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/pages/NotesTab.resource
Resource            ../../resources/pages/SearchDialog.resource
Suite Setup         FT-11 Suite Setup
Suite Teardown      FT-11 Suite Teardown
Test Template       Global Search Row
Test Tags           FT-11    F12    F15    ui    priorytet-niski


*** Variables ***
${VEHICLE_ID}       ${None}


*** Test Cases ***                                      QUERY           EXPECTED_DESCRIPTIONS
FT-11 Krok 1 Dodanie notatek N1 i N2
    [Template]    NONE
    Open Vehicle Page    ${VEHICLE_ID}    notes
    Add Note Via Ui    ${FT11_NOTE1}[description]    ${FT11_NOTE1}[text]
    Add Note Via Ui    ${FT11_NOTE2}[description]    ${FT11_NOTE2}[text]
    Note Should Be Displayed Literally    ${FT11_NOTE1}[description]    ${FT11_NOTE1}[text]
    Note Should Be Displayed Literally    ${FT11_NOTE2}[description]    ${FT11_NOTE2}[text]

FT-11 W1 Zapytanie dębica                               dębica          ${FT11_NOTE1}[description]
FT-11 W2 Zapytanie DĘBICA                               DĘBICA          ${FT11_NOTE1}[description]
FT-11 W3 Zapytanie & wosk                               & wosk          ${FT11_NOTE2}[description]
FT-11 W4 Zapytanie description                          description
FT-11 W5 Zapytanie xyz-brak                             xyz-brak


*** Keywords ***
FT-11 Suite Setup
    Prepare Main Instance
    ${vehicle_id}=    Create Test Vehicle    ${FT11_PLATE}
    Set Suite Variable    ${VEHICLE_ID}    ${vehicle_id}
    Open Application Browser

FT-11 Suite Teardown
    Delete Vehicles With Plate    ${FT11_PLATE}
    Close Application Browser

Global Search Row
    [Arguments]    ${query}    @{expected_descriptions}
    Open Vehicle Page    ${VEHICLE_ID}    notes
    Open Global Search
    Search Dialog Should Be Open
    Disable Case Sensitive And Incremental Search
    Run Global Search    ${query}
    ${results}=    Get Search Result Texts
    Lists Should Be Equal    ${results}    ${expected_descriptions}
    ...    msg=Zapytanie '${query}': wyniki ${results}, oczekiwano ${expected_descriptions}.    values=False
