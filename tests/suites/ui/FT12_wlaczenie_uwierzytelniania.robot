*** Settings ***
Documentation       FT-12: Włączenie uwierzytelniania i utworzenie konta root (instancja lubelogger-auth).
...                 Technika: podział na klasy równoważności (hasła niezgodne, brak nazwy użytkownika, dane poprawne).
...                 Poziom: testowanie systemowe. Funkcje: F05, F10.
Resource            ../../resources/pages/SettingsPage.resource
Resource            ../../resources/pages/LoginPage.resource
Suite Setup         FT-12 Suite Setup
Suite Teardown      FT-12 Suite Teardown
Test Tags           FT-12    F05    F10    ui    priorytet-wysoki    auth


*** Test Cases ***
FT-12 Włączenie uwierzytelniania i utworzenie konta root
    Open Settings Admin Section    ${AUTH_BASE_URL}
    Enable Authentication Switch Should Be Off
    Turn On Enable Authentication Switch
    Setup Credentials Dialog Should Be Open
    Fill Setup Credentials    ${ROOT_USER}    ${ROOT_PASSWORD}    ${WRONG_PASSWORD_CONFIRMATION}
    Click Setup
    Sweet Alert Validation Message Should Be    Passwords must match
    Setup Credentials Dialog Should Be Open
    Fill Setup Credentials    ${EMPTY}    ${ROOT_PASSWORD}    ${ROOT_PASSWORD}
    Click Setup
    Sweet Alert Validation Message Should Be    Please enter username and password
    Setup Credentials Dialog Should Be Open
    Fill Setup Credentials    ${ROOT_USER}    ${ROOT_PASSWORD}    ${ROOT_PASSWORD}
    Click Setup
    Wait Until Location Path Is    /Login
    Login Page Should Be Displayed
    Go To    ${AUTH_BASE_URL}/
    Wait Until Location Path Is    /Login/Index
    Login Page Should Be Displayed
    Authentication Should Be Enabled On Auth Instance


*** Keywords ***
FT-12 Suite Setup
    Auth Instance Should Be Healthy
    Ensure Authentication Disabled On Auth Instance
    Open Application Browser    ${AUTH_BASE_URL}

FT-12 Suite Teardown
    Ensure Authentication Disabled On Auth Instance
    Close Application Browser
