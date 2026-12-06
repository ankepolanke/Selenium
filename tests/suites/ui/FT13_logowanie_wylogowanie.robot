*** Settings ***
Documentation       FT-13: Logowanie (tablica decyzyjna) i wylogowanie (instancja lubelogger-auth).
...                 Technika: testowanie w oparciu o tablicę decyzyjną (login × hasło), testowanie przejść
...                 pomiędzy stanami (wylogowany ↔ zalogowany). Poziom: testowanie systemowe. Funkcja: F05.
Resource            ../../resources/pages/LoginPage.resource
Resource            ../../resources/pages/GaragePage.resource
Resource            ../../resources/pages/VehiclePage.resource
Suite Setup         FT-13 Suite Setup
Suite Teardown      Close Application Browser
Test Setup          Start Logged Out On Login Page
Test Template       Login Decision Rule
Test Tags           FT-13    F05    ui    priorytet-wysoki    auth


*** Test Cases ***                                                  USERNAME            PASSWORD            EXPECTED
FT-13 R1 Poprawny login i poprawne hasło                            ${ROOT_USER}        ${ROOT_PASSWORD}    logged_in
FT-13 R2 Niepoprawny login i poprawne hasło                         ${UNKNOWN_USER}     ${ROOT_PASSWORD}    rejected
FT-13 R3 Poprawny login i niepoprawne hasło                         ${ROOT_USER}        ${WRONG_PASSWORD}   rejected
FT-13 R4 Niepoprawny login i niepoprawne hasło                      ${UNKNOWN_USER}     ${WRONG_PASSWORD}   rejected

FT-13 Wylogowanie i ochrona widoku pojazdu
    [Template]    NONE
    Login Decision Rule    ${ROOT_USER}    ${ROOT_PASSWORD}    logged_in
    Log Out Via User Menu
    Wait Until Location Path Is    /Login
    Login Page Should Be Displayed
    Go To    ${AUTH_BASE_URL}/Vehicle/Index?vehicleId=1
    Wait Until Location Path Is    /Login/Index
    ${url}=    Get Location
    Should Contain    ${url}    redirectURLBase64=
    Login Page Should Be Displayed
    Page Should Not Contain Element    ${VEHICLE_HEADER}


*** Keywords ***
FT-13 Suite Setup
    # Nie zakłada kolejności suit: konto root tworzone niezależnie od FT-12.
    Auth Instance Should Be Healthy
    Ensure Authentication Enabled On Auth Instance
    Open Application Browser    ${AUTH_BASE_URL}/Login

Start Logged Out On Login Page
    Delete All Cookies
    Open Login Page    ${AUTH_BASE_URL}

Login Decision Rule
    [Arguments]    ${username}    ${password}    ${expected}
    Login Page Should Be Displayed
    Submit Login Form    ${username}    ${password}
    IF    $expected == 'logged_in'
        Wait Until Location Path Is    /Home
        Wait Until Element Is Visible    ${GARAGE_ADD_TILE}
    ELSE
        Toast Message Should Be    Invalid Login Credentials
        Location Path Should Be    /Login
        Login Page Should Be Displayed
    END
