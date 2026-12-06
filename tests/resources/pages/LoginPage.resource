*** Settings ***
Documentation       Page Object: strona logowania (/Login) i menu użytkownika (wylogowanie).
Resource            ../common.resource


*** Variables ***
${LOGIN_USERNAME}           css:#inputUserName
${LOGIN_PASSWORD}           css:#inputUserPassword
${LOGIN_BUTTON}             xpath://button[normalize-space()='Login']
${USER_MENU_TOGGLE}         css:ul.lubelogger-tab a.dropdown-toggle[data-bs-toggle='dropdown']
${LOGOUT_BUTTON}            css:ul.lubelogger-tab button[onclick='performLogOut()']


*** Keywords ***
Open Login Page
    [Arguments]    ${base_url}=${AUTH_BASE_URL}
    Go To    ${base_url}/Login
    Login Page Should Be Displayed

Login Page Should Be Displayed
    Wait Until Element Is Visible    ${LOGIN_USERNAME}
    Element Should Be Visible    ${LOGIN_PASSWORD}
    Element Should Be Visible    ${LOGIN_BUTTON}

Submit Login Form
    [Arguments]    ${username}    ${password}
    Type Into Field    ${LOGIN_USERNAME}    ${username}
    Type Into Field    ${LOGIN_PASSWORD}    ${password}
    Click Button    ${LOGIN_BUTTON}

Log Out Via User Menu
    Click Element    ${USER_MENU_TOGGLE}
    Wait Until Element Is Visible    ${LOGOUT_BUTTON}
    Click Button    ${LOGOUT_BUTTON}
